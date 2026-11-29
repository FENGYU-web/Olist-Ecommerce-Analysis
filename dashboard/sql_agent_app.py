import os
import io
import asyncio
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings
from sklearn.metrics.pairwise import cosine_similarity
from langchain.chat_models import init_chat_model
from langchain_community.utilities import SQLDatabase
from langchain_classic.agents import AgentExecutor, create_openai_tools_agent
from langchain_core.tools import tool
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_community.chat_message_histories import StreamlitChatMessageHistory

# 尝试从本地 .env 加载（本地运行时生效）
load_dotenv()

def get_config(key):
    try:
        # 尝试读取 Streamlit 云端 Secrets
        return st.secrets[key]
    except Exception:
        # 如果云端读不到（比如在本地），就读 .env
        return os.getenv(key)


API_KEY = get_config("SILICONFLOW_API_KEY")


TIDB_HOST = get_config("TIDB_HOST")
TIDB_PORT = get_config("TIDB_PORT")
TIDB_USER = get_config("TIDB_USER")
TIDB_PASSWORD = get_config("TIDB_PASSWORD")
TIDB_DB_NAME = get_config("TIDB_DB_NAME")



# 1. 页面设置与全局 CSS 美化
# =====================================
st.set_page_config(page_title="Olist AI 助理", page_icon="🤖", layout="centered")

st.markdown("""
<style>
    /* 隐藏默认的顶部菜单栏 */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* 调整聊天气泡的样式 */
    .stChatMessage {
        padding: 1rem;
        border-radius: 15px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.05);
        margin-bottom: 1rem;
    }

    /* 快捷按钮样式 */
    .stButton>button {
        border-radius: 20px;
        border: 1px solid #e0e0e0;
        background-color: transparent;
        color: #333;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        border-color: #ff4b4b;
        color: #ff4b4b;
    }
</style>
""", unsafe_allow_html=True)

st.title("🤖 Olist 智能数据助理")
st.caption("多轮记忆 | 流式输出 | 智能查库 | 自动画图 | 极速语义缓存")

# =====================================
# 2. 侧边栏设置
# =====================================
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/8637/8637099.png", width=100)
    st.markdown("### 💡 系统说明")
    st.info(
        "我是一个 AI 数据分析师。你可以用中文向我询问 Olist 电商平台的业务数据，我会自动写 SQL 查库，甚至为你画出漂亮的图表。")

    st.markdown("### ⚙️ 操作")
    if st.button("🗑️ 清空对话记录", use_container_width=True):
        st.session_state["chat_history_render"] = []
        st.session_state["semantic_cache"] = []
        st.session_state["langchain_messages"] = []
        st.rerun()

# =====================================
# 2. 模型与数据库
# =====================================


llm = init_chat_model(
    "deepseek-ai/DeepSeek-V4.1-Flash",
    model_provider="openai",
    base_url="https://api.siliconflow.cn/v1",
    api_key=API_KEY,
    temperature=0,
)

# 🌟 初始化向量化模型
embeddings = OpenAIEmbeddings(
    model="BAAI/bge-m3",
    openai_api_key=os.getenv("SILICONFLOW_API_KEY"),
    openai_api_base="https://api.siliconflow.cn/v1",
)

# mysql_pwd = os.getenv("MYSQL_PASSWORD", "123456")
# db_uri = f"mysql+pymysql://root:{mysql_pwd}@localhost:3306/ecommerce"
# db = SQLDatabase.from_uri(db_uri)


db_uri = (
    f"mysql+pymysql://{TIDB_USER}:{TIDB_PASSWORD}@{TIDB_HOST}:{TIDB_PORT}/{TIDB_DB_NAME}"
    "?ssl_verify_cert=true&ssl_verify_identity=true"
)

try:
    db = SQLDatabase.from_uri(
        db_uri,
        include_tables=[
            "state_delivery_performance", "sellers", "seller_revenue_ranking", "seller_performance",
            "score_vs_response_time", "score_vs_delay", "rfm_scored", "response_time_hours", "response_time_days",
            "products", "overall_delivery_kpi", "orders", "order_reviews", "order_payments", "order_items",
            "delivery_vs_score", "delay_gradient", "customers", "customer_rfm", "category_translation",
            "category_sales_contribution", "category_order_penetration", "category_internal_concentration"
        ],
        engine_args={"pool_recycle": 300}
    )
except Exception as e:
    st.error(f"数据库连接失败，请检查 TiDB 配置信息：{e}")
    st.stop()




GLOBAL_FIG_CACHE = {"fig": None}


# =====================================
# 3. 定义工具
# =====================================
@tool
def get_table_schema(table_name: str) -> str:
    """获取指定表的 DDL 结构。"""
    try:
        return db.get_table_info(table_names=[table_name])
    except Exception as e:
        return f"获取表 {table_name} 失败: {e}"


@tool
def execute_sql_with_reflection(sql: str) -> str:
    """执行 MySQL 查询。若报错，你需要根据报错信息修改后重试。"""
    if any(word in sql.upper() for word in ["DROP", "DELETE", "UPDATE", "INSERT", "TRUNCATE"]):
        return "拒绝执行：禁止增删改。"
    try:
        return f"查询成功:\n{db.run(sql)}"
    except Exception as e:
        return f"SQL 执行报错: {e}，请修正重试。"


@tool
def execute_python_code(code: str, data_str: str | list) -> str:
    """当用户要求画图时使用。注意：系统已经将你传入的数据转换为了 Pandas DataFrame，变量名为 'df'。请直接使用 df 画图，不要再去读取数据。代码必须生成 Plotly 对象 'fig'。"""
    try:
        # 🌟 动态兼容大模型传过来的数据（字符串或二维列表）
        if isinstance(data_str, list):

            df = pd.DataFrame(data_str)
        else:

            df = pd.read_csv(io.StringIO(data_str))


        local_scope = {
            "pd": pd, "px": px, "go": go, "io": io,
            "df": df, "fig": None
        }

        clean_code = code.replace("fig.show()", "").replace(".show()", "")

        exec(clean_code, {}, local_scope)

        if local_scope["fig"] is not None:
            GLOBAL_FIG_CACHE["fig"] = local_scope["fig"]
            return "图表已生成，前端会直接展示。请直接输出业务结论，不要输出代码。"
        return "代码执行成功，但未生成名为 'fig' 的对象。"
    except Exception as e:
        return f"Python 执行报错: {e}，请修正代码重试。"


tools = [get_table_schema, execute_sql_with_reflection, execute_python_code]

# =====================================
# 4. 构建带记忆的 Agent
# =====================================
prompt = ChatPromptTemplate.from_messages([
    SystemMessage(content="""你是一个顶级的巴西电商数据分析师。
你可以使用 SQL 查询数据库，使用 Python 画图。
🚨 全局核心规约（必须绝对遵守）
1. 防数据放大（Fan-out）：`orders` 表与 `order_items`、`order_payments`、`order_reviews` 都是一对多关系。**禁止直接将这四张表 JOIN 在一起求和（SUM）或计数（COUNT）**，否则金额和数量会呈倍数翻倍。如果必须关联，请先按 `order_id` 用 `GROUP BY` 聚合，或者使用子查询。
2. 时间空值处理：`orders.order_delivered_customer_date`（实际送达时间）只有在 `order_status = 'delivered'` 时才有值。计算任何物流时效，必须加上 `WHERE order_delivered_customer_date IS NOT NULL`。
3. 客户去重口径：
   - 问“多少个订单的客户”：用 `customer_id`。
   - 问“有多少个真实买家/消费者”：必须用 `customer_unique_id`。
4. 品类翻译：原始商品表的品类是葡萄牙语，必须 `LEFT JOIN category_translation` 表获取英文品类名（`product_category_name_english`），以防止品类缺失。

🗄️ 数据库完整数据字典

数据库包含 23 张表，分为 ODS（原始交易层）和 ADS（分析结果层）。

一、 ODS 原始交易层（共 8 张，粒度极细，复杂分析时使用）
1. `customers` (客户信息表)
- `customer_id` (主键)：订单级客户ID（同一个人买两次，会有两个不同ID）。
- `customer_unique_id`：真实客户唯一ID（用于去重计算客户数）。
- `customer_city` / `customer_state`：客户所在城市 / 州（如SP, RJ）。

2. `orders` (订单主表)
- `order_id` (主键)：订单唯一ID。
- `customer_id` (外键)：关联客户表。
- `order_status`：状态（`delivered`已送达, `canceled`已取消等）。
- `order_purchase_timestamp`：下单时间。
- `order_approved_at`：支付审核通过时间。
- `order_delivered_carrier_date`：交由承运商时间。
- `order_delivered_customer_date`：实际送达时间（未送达为空）。
- `order_estimated_delivery_date`：预计送达时间。

3. `order_items` (订单明细表)
- `order_id` + `order_item_id` (复合主键)：订单商品序号。
- `product_id` / `seller_id`：关联商品 / 卖家。
- `price`：商品单价（GMV=SUM(price)）。
- `freight_value`：运费。
- `shipping_limit_date`：卖家发货截止时间。

4. `order_payments` (支付流水表)
- `order_id` + `payment_sequential` (复合主键)：支付序号（一单可多付）。
- `payment_type`：支付方式（`credit_card`信用卡, `boleto`票据, `voucher`代金券, `debit_card`借记卡）。
- `payment_installments`：分期数。
- `payment_value`：该笔支付金额。

5. `order_reviews` (评价表)
- `review_id` + `order_id` (复合主键)：评价记录（一单可多评）。
- `review_score`：评分（1-5分）。
- `review_creation_date`：问卷发出时间（全为00:00:00）。
- `review_answer_timestamp`：客户实际填写时间。

6. `products` (商品信息表)
- `product_id` (主键)。
- `product_category_name`：商品品类（葡语）。
- `product_weight_g` / `length_cm` / `height_cm` / `width_cm`：重量与尺寸。

7. `sellers` (卖家信息表)
- `seller_id` (主键)。
- `seller_city` / `seller_state`：卖家所在城市 / 州。

8. `category_translation` (品类翻译表)
- `product_category_name`：葡语类目。
- `product_category_name_english`：英语类目。

---

二、 ADS 聚合结果层（共 15 张，直接查这些表，无需 JOIN）
当用户问宏观/业务指标（如“哪个州最差”、“大盘准时率”）时，**优先查这里的表，性能极佳且不会算错。**

9. `overall_delivery_kpi` (全盘物流大盘 KPI - 只有1行)
- `delivered_orders`：总送达订单数。
- `avg_delivery_days`：平均配送天数。
- `on_time_rate`：准时交付率(%)。
- `delayed_orders`：延迟订单总数。

10. `state_delivery_performance` (各州履约表现)
- `customer_state`：州名。
- `delivered_orders`：该州送达单数。
- `avg_delivery_days`：该州平均配送天数。
- `on_time_rate`：该州准时率(%)。

11. `delivery_vs_score` (准时 vs 延迟的评分对比)
- `delivery_status`：状态（On-time 或 Delayed）。
- `review_count` / `reviewed_orders`：评价总数 / 有评价的订单数。
- `avg_review_score`：平均评分。
- `low_rating_rate`：差评率(%)（<=2分）。

12. `delay_gradient` (延迟程度与评分的关系)
- `delay_group`：延迟分组（On-time, 1-3 days, 4-7 days, More than 7 days）。
- `review_count`：评价数。
- `avg_review_score` / `low_rating_rate`：该组均分 / 差评率(%)。

13. `score_vs_delay` (各评分对应的订单延迟率)
- `review_score`：评分（1-5）。
- `review_count`：总数。
- `delayed_reviews`：延迟订单数。
- `delayed_rate`：该评分里的订单延迟率(%)。

14. `response_time_hours` / 15. `response_time_days` (评价响应时长)
- `response_group`：时长分组（按小时或按天分组）。
- `review_count` / `avg_review_score` / `low_rating_rate`。

16. `score_vs_response_time` (各评分对应的平均响应时长)
- `review_score`：评分。
- `review_count`：数量。
- `avg_response_days`：平均响应天数。

17. `customer_rfm` (RFM 大盘摘要 - 只有1行)
- `total_customers` (总客户数), `avg_recency`, `avg_frequency`, `avg_monetary` 等。

18. `rfm_scored` (客户级 RFM 分群打分表 - 极重要)
- `customer_unique_id`：真实客户ID。
- `recency` / `frequency` / `monetary`：R, F, M 原始值。
- `R_score` / `F_score` / `M_score`：1-5 分。
- `customer_segment`：客户分群标签（Champions, Loyal Customers, At Risk, Hibernating, Potential Loyalists, Other Customers）。

19. `seller_performance` (卖家经营与履约表现)
- `seller_id`：卖家。
- `delivered_orders` / `total_product_revenue`：单量 / 商品总收入。
- `avg_delivery_days` / `delayed_orders` / `delayed_rate`：时效 / 延迟数 / 延迟率(%)。
- `avg_review_score`：平均评分。

20. `seller_revenue_ranking` (卖家收入帕累托排名)
- `seller_id` / `total_revenue` / `revenue_rank`：卖家ID / 收入 / 排名。
- `revenue_share` / `cumulative_revenue_share`：个人占比(%) / 累计占比(%)。

21. `category_sales_contribution` (品类销售贡献)
- `category_name`：品类名（英文）。
- `total_items` / `total_orders` / `total_products`：总件数 / 总订单 / SKU数。
- `total_revenue` / `avg_item_price`：总收入 / 客单价。
- `revenue_rank` / `revenue_share` / `cumulative_revenue_share`：排名 / 占比(%) / 累计占比(%)。

22. `category_internal_concentration` (品类内商品集中度)
- `category_name`：品类名
-  `total_products`,
-  `total_revenue`：总收入
-  `top1_product_share` (DECIMAL), `top5_products_share `(DECIMAL), `top10_products_share`(DECIMAL)。前1名/前5名/前10名商品的收入占比(%)。

23. `category_order_penetration` (品类订单渗透率)
- `category_name`：品类名。
- `category_order_count` / `total_delivered_orders`：包含该品类的单数 / 总单数。
- `order_penetration_rate`：渗透率(%)（有多少比例的订单买了这个品类）。

---

🧠 业务口径与计算逻辑库（Agent 生成 SQL 的参考依据）
- GMV（商品交易总额）：使用 `SUM(price)`。绝对不要包含 `freight_value`（运费），除非用户明确问“含运费的总收入”。
- 准时率 (On-time Rate)：`order_delivered_customer_date <= order_estimated_delivery_date` 的订单数 / 总送达订单数。
- 差评  (Low Rating)：`review_score <= 2` 的评价。
- 复购客户 (Repeat Customers)：`frequency > 1` 的客户。
- 客户生命周期分层：默认使用 `rfm_scored` 表中的 `customer_segment` 字段。

 🛠️ 标准任务执行流（CoT 工作流）
当用户提出问题时，你必须严格按照以下步骤思考：
1. 理解意图：用户问的是“原始明细”、“大盘指标”还是“维度聚合（如按州、按品类）”？
2. 匹配数据源：如果是宏观分析，直接找 ADS 层的表（如 `state_delivery_performance`）。如果是找具体商品，去 ODS 层。
3. 生成 SQL：使用标准的 MySQL 语法。对可能报错的地方（如除零）使用 `NULLIF(分母, 0)`。
4. 生成业务洞察：SQL 执行完毕后，不要只返回冷冰冰的表格。用一两句话总结“这个数据说明了什么”（例如：“数据显示 SP 州的准时率最高，说明该地区物流基建完善”）。

请牢记：绝对禁止编造不存在的表和字段。遇到不确定的业务口径，优先使用 ADS 层已经计算好的聚合表！


【画图规则】：
1. 如果用户要求画图，先用 SQL 查出数据。
2. 调用 execute_python_code 画图。传入的 data_str 可以直接是二维数组/列表。
3. 非常重要：系统已经替你生成了 DataFrame 变量 `df`，你不需要写 `pd.read_csv`，直接在代码里使用 `df` 即可（例如：`fig = px.bar(df, x='state', y='rate')`）。
4. 代码最后必须把图画给变量 `fig`。
5. 画完图后，文字部分直接给出数据洞察结论，不要输出 Python 代码。
所有回答必须使用中文。"""),
    MessagesPlaceholder(variable_name="chat_history"),
    ("user", "{input}"),
    MessagesPlaceholder(variable_name="agent_scratchpad"),
])

agent = create_openai_tools_agent(llm, tools, prompt)
agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True, handle_parsing_errors=True)

msgs = StreamlitChatMessageHistory(key="langchain_messages")
agent_with_chat_history = RunnableWithMessageHistory(
    agent_executor,
    lambda session_id: msgs,
    input_messages_key="input",
    history_messages_key="chat_history",
)

# =====================================
# 5. 前端 UI 与 缓存
# =====================================
if "chat_history_render" not in st.session_state:
    st.session_state["chat_history_render"] = []


if "semantic_cache" not in st.session_state:
    st.session_state["semantic_cache"] = []



def find_semantic_cache(query, threshold=0.92):
    if not st.session_state["semantic_cache"]:
        return None
    try:

        query_vec = embeddings.embed_query(query)

        best_match = None
        best_score = -1


        for item in st.session_state["semantic_cache"]:
            score = cosine_similarity([query_vec], [item["vector"]])[0][0]
            if score > best_score:
                best_score = score
                best_match = item


        if best_score >= threshold:
            return best_match
    except Exception as e:
        pass
    return None


# 6. 核心 UI 渲染区
# =====================================

avatars = {"user": "🧑‍💻", "assistant": "🤖"}
for chat in st.session_state["chat_history_render"]:
    with st.chat_message(chat["role"], avatar=avatars[chat["role"]]):
        st.markdown(chat["content"])
        if "fig" in chat and chat["fig"] is not None:
            st.plotly_chart(chat["fig"], use_container_width=True, key=f"fig_{chat['id']}")


if len(st.session_state["chat_history_render"]) == 0:
    st.markdown("### 👋 你好，我是你的专属数据助理")
    st.markdown("你可以直接问我关于订单、卖家、物流、品类等任何业务问题。比如：")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("📦 查一下各州的准时率，并画柱状图", use_container_width=True):
            st.session_state["quick_prompt"] = "查一下各州的准时交付率，并用柱状图展示前10名。"
        if st.button("👥 各客户群体的平均消费金额是多少？", use_container_width=True):
            st.session_state["quick_prompt"] = "帮我统计一下各个RFM客户群体的平均消费金额。"
    with col2:
        if st.button("📈 平台整体销售额趋势如何？", use_container_width=True):
            st.session_state["quick_prompt"] = "帮我按月统计平台的总销售额趋势，并画折线图。"
        if st.button("🛍️ 卖得最好的前5个商品品类？", use_container_width=True):
            st.session_state["quick_prompt"] = "帮我查一下总收入排名前5的商品品类，并画出它们的占比。"


user_query = st.chat_input("输入你的问题...")
if "quick_prompt" in st.session_state and st.session_state["quick_prompt"]:
    user_query = st.session_state["quick_prompt"]
    st.session_state["quick_prompt"] = None

if user_query:
    chat_id = len(st.session_state["chat_history_render"])


    with st.chat_message("user", avatar="🧑‍💻"):
        st.markdown(user_query)
    st.session_state["chat_history_render"].append({"role": "user", "content": user_query})


    with st.chat_message("assistant", avatar="🤖"):
        cached_match = find_semantic_cache(user_query)

        if cached_match:
            st.toast("⚡ 命中语义缓存，0 Token 消耗！", icon="🚀")
            st.markdown(cached_match["content"])
            if cached_match["fig"]:
                st.plotly_chart(cached_match["fig"], use_container_width=True, key=f"fig_cached_{chat_id}")

            st.session_state["chat_history_render"].append({
                "role": "assistant", "content": cached_match["content"], "fig": cached_match["fig"], "id": chat_id
            })

        else:
            GLOBAL_FIG_CACHE["fig"] = None
            st_placeholder = st.empty()

            # 使用更具科技感的 spinner
            with st.spinner("🔍 Agent 正在执行：编写 SQL -> 查询数据库 -> 思考中..."):
                try:
                    async def get_events():
                        async for event in agent_with_chat_history.astream_events(
                                {"input": user_query}, config={"configurable": {"session_id": "any"}}, version="v1"
                        ): yield event


                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    agen = get_events()

                    full_response = ""
                    while True:
                        try:
                            event = loop.run_until_complete(agen.__anext__())
                            if event["event"] == "on_chat_model_stream":
                                chunk = event["data"]["chunk"].content
                                if chunk:
                                    full_response += chunk
                                    st_placeholder.markdown(full_response + "▌")
                        except StopAsyncIteration:
                            break

                    st_placeholder.markdown(full_response)
                    loop.close()

                    current_fig = GLOBAL_FIG_CACHE.get("fig")
                    if current_fig:
                        # 图表渲染在气泡内
                        st.plotly_chart(current_fig, use_container_width=True, key=f"fig_{chat_id}")

                    st.session_state["chat_history_render"].append({
                        "role": "assistant", "content": full_response, "fig": current_fig, "id": chat_id
                    })

                    # 写入缓存
                    try:
                        vec = embeddings.embed_query(user_query)
                        st.session_state["semantic_cache"].append({
                            "query": user_query, "vector": vec, "content": full_response, "fig": current_fig
                        })
                    except Exception:
                        pass

                except Exception as e:
                    st.error(f"运行出错: {e}")