# 🚀 Olist 巴西电商数据分析与 AI 智能数据助理

![MySQL](https://img.shields.io/badge/MySQL-Advanced_SQL-blue)
![Python](https://img.shields.io/badge/Python-3.9+-green)
![Pandas](https://img.shields.io/badge/Pandas-Data_Processing-yellow)
![TiDB Cloud](https://img.shields.io/badge/TiDB_Cloud‑MySQL‑blue)
![LangChain](https://img.shields.io/badge/LangChain‑Agent‑orange)
![DeepSeek](https://img.shields.io/badge/DeepSeek-V4.1-Flash-blue)
![SciPy](https://img.shields.io/badge/SciPy-Statistical_Testing-orange)
![Streamlit](https://img.shields.io/badge/Streamlit-Interactive_Dashboard-red)
![Plotly](https://img.shields.io/badge/Plotly-Advanced_Charts-purple)

## 📖 项目简介 (Project Overview)
本项目基于真实的 **Olist 巴西电商数据集**，构建了一套从底层数仓建模、Python 统计分析，到前端交互式 BI 大屏的端到端数据解决方案。

为了打破传统 BI 大屏“只能看、不能问”的局限，本项目**最新接入了基于大语言模型（DeepSeek-V4.1）与 LangChain 框架的 AI 智能数据副驾驶（Agent）**。用户现在可以通过自然语言直接向数据库提问，Agent 将自主完成“意图理解 -> SQL 编写 -> TiDB Cloud 查库 -> 智能总结”的全链路闭环。

## 🌐 在线演示 (Live Demo)
本项目分为两个独立的 Web 应用，你可以分别点击体验：

*   📊 **交互式数据大屏 (BI Dashboard)**
    👉 **[点击进入：全盘业务数据大屏](https://olist-ecommerce-dashboard666.streamlit.app)**

*   🤖 **AI 数据副驾驶 (AI Agent)**
    👉 **[点击进入：AI 智能数据助理 (Text-to-SQL)](https://olist-ai-agent.streamlit.app)** 

<p align="center">
  <img src="Dashboard_Screenshots/Home.png" alt="Home" width="49%">
  <img src="Dashboard_Screenshots/Agent.png" alt="AI Agent" width="49%">
</p>
---

## 🤖 核心亮点：AI 智能数据助理

在网页的左侧导航栏，你可以找到全新上线的 **“✨ AI 数据助理”**。它具备以下硬核能力：
1. **Text‑to‑SQL 工具Agent引擎**：结合 LangChain 的 Tools‑Agent 机制与 deepseek‑ai/DeepSeek‑V4.1‑Flash 的代码生成能力，自定义「查表结构、执行SQL、执行绘图代码」三类工具，自动将用户中文提问转换为MySQL查询，支持查询后自动生成Plotly可视化图表。
2. **业务口径注入 (Prompt Engineering)**：在系统提示词中完整嵌入数据表字典、ODS/ADS分层设计、项目核心业务定义（如延迟率、RFM分群、GMV统计口径），同时写明表关联易错约束，防止大模型生成SQL出现口径偏差与幻觉。
3. **云端数据直连与SQL安全防护**：Agent不依赖本地数据库，通过SSL加密通道直连部署在 **TiDB Cloud** 的数仓；SQL执行工具增加写语句黑名单，仅开放只读查询，避免误操作破坏数据。
4. **多轮会话记忆**：基于StreamlitChatMessageHistory保存对话上下文，支持用户连续追问，Agent理解历史对话信息。
5. **语义缓存优化**：利用BGE‑M3 Embeddings对用户查询向量化，通过余弦相似度匹配相似问题，命中缓存直接返回回答与图表，大幅降低API Token成本，加快响应速度。

![AI Agent](Dashboard_Screenshots/Agent.png)
![AI Agent](Dashboard_Screenshots/Agent1.png)

---

## 📊 基础底盘：全量业务洞察 (Business Insights)

除了 AI 助手，大屏本身包含了 5 个深度分析的 BI 模块，以下是核心结论：

### 1. 🌍 全盘履约：物流网络的“地域折叠”
平台有效送达订单共 96,470 笔。平均配送时长为 **12.50 天**，整体准时交付率 **91.89%**。通过物流履约矩阵发现，东南部（如 SP 州）呈现高订单量、高准时率、短配送时长的“优质区”特征；而东北部（如 AL、MA）则陷入低准时率且长配送时长的“重灾区”。
> **💡 建议**：对东北部重灾区需立刻排查是干线物流太慢还是末端爆仓，针对性增加区域仓储。

![Overview Matrix](Dashboard_Screenshots/Overview.png)

<details>
<summary>👉 展开查看：各州准时率 Top 10 与 Bottom 10</summary>
<br>

![Overview Rank](Dashboard_Screenshots/Overview_rank.png)
</details>

---

### 2. 🚚 物流时效：配送延迟是客户体验的“绝对杀手”
*   **评分断崖**：准时送达订单的平均分高达 **4.29 分**，而延迟送达骤降至 **2.57 分**。
*   **差评危机**：延迟订单的低评分率（1-2星）高达 **54.03%**，是准时订单（9.23%）的 **5.8 倍**。
*   **情绪响应**：客户在极短时间（<1天）内提交的差评率异常偏高（情绪驱动），而延迟程度越深（>7天），评分跌得越惨。从评分反查，1 星评价的订单延迟率高达 37.79%。

![Delivery Dashboard](Dashboard_Screenshots/Delivery.png)

<details>
<summary>👉 展开查看：延迟阶梯惩罚与响应行为分析</summary>
<br>

![Delivery Gradient](Dashboard_Screenshots/Delivery_Gradient.png)
</details>

---

### 3. 💎 客户价值：极度依赖“一次性买家”
*   **留存危机**：平台高达 **97.00%** 的用户为“一次性买家”（仅购买一次），复购率极低。
*   **高净值流失**：RFM 雷达图显示，**At Risk** 群体近期购买得分极低，但历史消费金额极高。这 14.55% 的流失客群，曾贡献了全盘 **28.59%** 的营收，急需紧急召回。

![RFM Radar](Dashboard_Screenshots/RFM_Radar.png)

<details>
<summary>👉 展开查看：客户群体气泡图与占比</summary>
<br>

![RFM Bubble](Dashboard_Screenshots/RFM_Bubble.png)
</details>

---

### 4. 📦 卖家表现：极端的“二八定律”
*   **头部聚集**：帕累托图揭示，仅仅 **1%** 的头部卖家贡献了 **25.93%** 的营收；前 **20%** 的卖家贡献了高达 **82.29%** 的总收入。
*   **规模与质量脱钩**：通过统计学检验验证（Spearman 秩相关 ρ=0.0825；Kruskal-Wallis 检验 p=0.25），发现**卖家订单规模与配送延迟率之间并无显著关联**。大卖家的物流表现并不比小卖家具备压倒性优势。

![Seller Pareto](Dashboard_Screenshots/Seller_Pareto.png)

<details>
<summary>👉 展开查看：卖家规模分布与统计学检验结论</summary>
<br>

![Seller Stats](Dashboard_Screenshots/Seller_Stats.png)
</details>

---

### 5. 🛍️ 商品品类：流量基本盘与利润款双轮驱动
*   **头部集中**：健康美容（Health & Beauty）、手表礼品（Watches & Gifts）和床品卫浴（Bed Bath Table）构成了平台的营收基本盘。
*   **战略定位**：通过渗透率与客单价四象限矩阵分析，床品/美妆属于高渗透、低价格的“引流款”；而电脑/乐器属于低渗透、高价格的“利润款”。

![Category Treemap](Dashboard_Screenshots/Category_Treemap.png)

<details>
<summary>👉 展开查看：品类市场覆盖与价格定位四象限矩阵</summary>
<br>

![Category Matrix](Dashboard_Screenshots/Category_Matrix.png)
</details>

---

## 📂 项目结构 (Repository Structure)

```text
📦 Olist-Ecommerce-Analysis
 ┣ 📂 dashboard             # Streamlit 交互式大屏代码
 ┃ ┣ 📜 app.py              # 主入口与路由
 ┃ ┣ 📜 Home.py             # 封面首页
 ┃ ┣ 📜 sql_agent_app.py    # 🔥 AI 智能数据助理 (LangChain Text-to-SQL)
 ┃ ┗ 📜 [各业务模块].py         # 五大分析模块页面代码
 ┣ 📂 data
 ┃ ┣ 📂 raw                 # 原始 CSV 数据 (未上传，需自行下载)
 ┃ ┗ 📂 processed           # SQL 导出的分析级 CSV 宽表
 ┣ 📂 notebooks             # Jupyter EDA 探索与分析代码
 ┣ 📂 sql                   # 核心 SQL 脚本
 ┃ ┣ 📜 00_prepare.sql      # 建表与数据导入
 ┃ ┗ 📜 01~05_build.sql     # 各模块指标构建脚本
 ┣ 📂 Dashboard_Screenshots # README 引用的大屏截图
 ┣ 📜 .env.example          # 环境变量配置模板 (需自行创建 .env)
 ┣ 📜 requirements.txt      # 依赖清单
 ┗ 📜 README.md
```

## ⚠️ 数据口径与假设 (Data Assumptions)
为了保证分析的严谨性，本项目在数据清洗和聚合阶段遵循以下业务口径：
1. **有效订单**：仅统计状态为 `delivered`（已送达），且实际送达时间与预计送达时间均不为空的订单。
2. **收入口径**：项目中提及的“收入/金额”均指商品交易总额 (GMV)，**不含运费**，且由于原始数据缺失，不代表平台净利润。
3. **延迟定义**：实际送达时间 `order_delivered_customer_date` > 预计送达时间 `order_estimated_delivery_date`。
4. **RFM 打分**：基于分位数（NTILE 5）将客户 R、F、M 值转化为 1-5 分，R 值越小得分越高。

---

## 🚀 如何本地运行复现 (How to Run)

### 1. 环境准备
克隆代码并安装所需的 Python 依赖：
```bash
git clone https://github.com/你的用户名/Olist-Ecommerce-Analysis.git
cd Olist-Ecommerce-Analysis
pip install -r requirements.txt
```

### 2. 数据准备与入库
*   **运行大屏图表**：项目已将清洗好的分析级宽表保存在 `data/processed/` 目录中，直接运行即可。
*   **运行 AI Agent**：由于 Agent 需要连接真实数据库，你需要在本地建立 MySQL 数据库，运行 `sql/` 目录下的脚本建表，并将数据导入。*（如果在云端运行，请参考下文第 4 步将数据导入 TiDB Cloud）*。

### 3. 配置环境变量 (Environment Variables)
为了确保 API Key 与数据库密码的安全（防止泄露到 GitHub），本项目通过 `.env` 文件或云端 Secrets 管理私密配置。

在项目根目录下新建一个名为 **`.env`** 的文件，填入以下内容：
```env
# 大模型 API 密钥 (本项目使用 SiliconFlow 提供的 DeepSeek-V3)
SILICONFLOW_API_KEY=sk-你的真实API_KEY

# 云端数据库连接信息 (TiDB Cloud)
TIDB_HOST=gateway01.ap-southeast-1.prod.alicloud.tidbcloud.com
TIDB_PORT=4000
TIDB_USER=你的TiDB用户名
TIDB_PASSWORD=你的TiDB密码
TIDB_DB_NAME=ecommerce
```

### 4. 部署到云端 (可选，针对 AI Agent)
如果你希望将本项目部署到 Streamlit Cloud，请去云端后台的 **Settings -> Secrets** 中，填入上述 `.env` 相同的 6 个变量。
同时，你需要去 **TiDB Cloud** 控制台创建免费的 Serverless 集群，并将本地 `mysqldump` 导出的 `.sql` 文件导入到云端，AI Agent 才能通过公网成功查询数据。

### 5. 启动应用
一切就绪后，在终端输入以下命令启动主控台：
```bash
streamlit run dashboard/app.py
```
此时浏览器会自动弹出一个网页，你可以通过左侧边栏在不同业务模块和 AI 智能助理之间无缝切换。
```

## ⚠️ 局限与展望 (Limitations & Future Work)
- **相关不等于因果**：物流延迟与差评高度相关，但无法排除商品质量、客服态度等其他因素。
- **数据缺失**：原始数据集未包含商品采购成本、平台运营成本等财务数据，因此无法进行真正的利润率和 ROI 分析。
- **未来展望**：后续可引入机器学习模型（如 XGBoost、K-Means 聚类）进行更精细的客户生命周期价值（CLV）预测及流失预警。

## 👤 联系方式 (Contact)
- **Author**: [fengyu]
- **Email**: [fengyu6662022@163.cm]
```
