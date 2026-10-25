import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

import core

cfg = core.load_config()
items, errors = core.load_questions()
prog = core.get_progress()

st.title("备考总览")

exam = dt.date.fromisoformat(str(cfg["exam_date"]))
days = (exam - dt.date.today()).days
today = prog.today()
seen_total, wrong_total = prog.totals(items) if items else (0, 0)

c1, c2, c3, c4 = st.columns(4)
c1.metric(
    "距 2026 下半年考试",
    f"{days} 天" if days >= 0 else "已开考",
    exam.strftime("%m月%d日"),
)
c2.metric("今日刷题", f"{today['answered']} 题", f"目标 {cfg['daily_goal']} 题")
c3.metric("累计刷题", f"{seen_total} 题", f"连续学习 {prog.streak_days()} 天")
acc = (1 - wrong_total / seen_total) if seen_total else 0
c4.metric("总正确率", f"{acc:.0%}", f"答错 {wrong_total} 次")

if not items:
    st.warning("题库还没有加载到题目。题库文件正在生成中，稍后刷新本页；或到「题库工具」导入你自己的题库。")
if errors:
    with st.expander(f"题库中有 {len(errors)} 条问题数据被跳过（不影响其余题目使用）"):
        for name, err in errors[:50]:
            st.caption(f"{name}：{err}")

# ---- 两科分科情况 ----
cols = st.columns(len(core.SUBJECTS))
for col, (subj, meta) in zip(cols, core.SUBJECTS.items()):
    s_items = [q for q in items if q["subject"] == subj]
    s_seen, s_wrong = prog.totals(s_items)
    covered = sum(
        1 for q in s_items if prog.data["questions"].get(q["id"], {}).get("seen", 0) > 0
    )
    with col.container(border=True):
        st.subheader(meta["name"])
        spec = core.MOCK_SPEC[subj]
        n_all = sum(spec[t][0] for t in spec)
        st.caption(
            f"考试结构：单选{spec['single'][0]}题×{spec['single'][1]}分 + "
            f"多选{spec['multiple'][0]}题×{spec['multiple'][1]}分 + "
            f"判断{spec['judge'][0]}题×{spec['judge'][1]}分，共{n_all}题100分，120分钟"
        )
        p1, p2 = st.columns(2)
        p1.metric("题库题量", len(s_items))
        p2.metric("已刷", covered)
        if s_items:
            st.progress(min(covered / len(s_items), 1.0), text=f"题库覆盖率 {covered}/{len(s_items)}")
        st.metric(
            "正确率",
            f"{(1 - s_wrong / s_seen):.0%}" if s_seen else "—",
            f"已答 {s_seen} 次",
        )
        st.page_link("app_pages/practice.py", label="去刷题", icon=":material/edit_note:")
        st.page_link("app_pages/mock.py", label="考一次模拟", icon=":material/timer:")

# ---- 近7天 ----
st.subheader("近 7 天刷题量")
chart_data = {"日期": [d for d, _ in prog.last_days()], "答题数": [v for _, v in prog.last_days()]}
st.bar_chart(chart_data, x="日期", y="答题数", color="#1D6FE0")

# ---- 模拟考记录 ----
st.subheader("模拟考成绩")
if prog.data["mocks"]:
    rows = [
        {"时间": m["date"], "科目": core.SUBJECTS[m["subject"]]["name"], "得分": m["score"],
         "是否及格": "✅ 及格" if m["passed"] else "❌ 未及格"}
        for m in reversed(prog.data["mocks"][-10:])
    ]
    st.dataframe(rows, hide_index=True)
else:
    st.caption("还没考过模拟，建议刷完一轮章节题后每周考 1~2 次。")

# ---- 考试须知 ----
with st.expander("📌 2026 年考试须知（点击展开）"):
    st.markdown(
        """
**重要时间（2026 下半年）**

| 事项 | 时间 |
| --- | --- |
| 报名 | 8月31日 12:00 — **10月10日 17:00（还没报名抓紧！）** |
| 考试 | **10月24日—25日**（场次以准考证为准） |
| 准考证打印 | 考前一周左右 |

**考试形式**：机考闭卷，全部客观题，满分100分，**60分及格**，时长120分钟。

- 《银行业法律法规与综合能力》：单选90×0.5 + 多选40×1 + 判断15×1
- 《个人理财》：单选90×0.5 + 多选30×1.5 + 判断10×1

**成绩管理**：实行 2 次考试为一个周期的滚动管理——连续两次考试内两科都过 60 分即可申请证书，一次考不完下次还能接着算。

**报名官网**：中国银行业协会“银行业专业人员职业资格考试”报名系统（ccbp.org.cn）。

**大纲教材**：2026 年沿用 2024 年版考试大纲和教材，未改版。

> 信息整理自 233网校、希赛网等公开渠道，具体以中国银行业协会官方公告为准。
"""
    )
