import streamlit as st
from pathlib import Path

st.set_page_config(page_title="Olist 数据中枢", page_icon="🚀", layout="wide")

st.sidebar.markdown("""
# 🚀 **Olist 数据中枢**
*巴西电商全链路分析*
---
""")

# 🔥 重点：直接写纯文件名，删掉绝对路径
pages = {
    "📊 核心概览": [
        st.Page("Home.py", title="项目首页", icon="🏠"),
        st.Page("overview_app.py", title="全盘履约概览", icon="🌍"),
    ],
    "🕵️‍♂️ 深度洞察": [
        st.Page("delivery_app.py", title="物流与评价追踪", icon="🚚"),
        st.Page("rfm_app.py", title="客户价值分析", icon="👥"),
        st.Page("seller_app.py", title="卖家经营表现", icon="📦"),
        st.Page("category_app.py", title="商品品类战略", icon="🛍️"),
    ]
}

pg = st.navigation(pages)
pg.run()