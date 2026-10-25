"""银行从业备考通 —— 初级《法律法规》+《个人理财》本地刷题备考程序。"""
import streamlit as st

st.set_page_config(
    page_title="银行从业备考通",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

pg = st.navigation(
    [
        st.Page("app_pages/home.py", title="备考总览", icon=":material/dashboard:", default=True),
        st.Page("app_pages/points.py", title="考点速记", icon=":material/menu_book:"),
        st.Page("app_pages/practice.py", title="练习刷题", icon=":material/edit_note:"),
        st.Page("app_pages/mock.py", title="模拟考试", icon=":material/timer:"),
        st.Page("app_pages/wrong.py", title="错题本", icon=":material/fact_check:"),
        st.Page("app_pages/starred.py", title="收藏夹", icon=":material/star:"),
        st.Page("app_pages/plan.py", title="学习计划", icon=":material/event_available:"),
        st.Page("app_pages/tools.py", title="题库工具", icon=":material/construction:"),
    ]
)

with st.sidebar:
    st.markdown("### 🏦 银行从业备考通")
    st.caption("初级 · 法律法规 + 个人理财")
    st.divider()

pg.run()
