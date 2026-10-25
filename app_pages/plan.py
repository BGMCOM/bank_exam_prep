import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

import core

cfg = core.load_config()
items, _ = core.load_questions()
prog = core.get_progress()

st.title("学习计划")
st.caption("按剩余天数自动排三段冲刺计划；考试日期可在下面改（比如你要考明年上半年）。")


def _save_date() -> None:
    cfg = core.load_config()
    v = st.session_state.get("cfg_exam_date")
    if v:
        cfg["exam_date"] = v.isoformat()
        core.save_config(cfg)


def _save_goal() -> None:
    cfg = core.load_config()
    v = st.session_state.get("cfg_daily_goal")
    if v:
        cfg["daily_goal"] = int(v)
        core.save_config(cfg)


c1, c2 = st.columns(2)
c1.date_input(
    "考试日期",
    value=dt.date.fromisoformat(str(cfg["exam_date"])),
    key="cfg_exam_date",
    on_change=_save_date,
)
c2.number_input(
    "每日刷题目标（题）",
    min_value=10,
    max_value=300,
    value=int(cfg["daily_goal"]),
    step=10,
    key="cfg_daily_goal",
    on_change=_save_goal,
)

exam = dt.date.fromisoformat(str(core.load_config()["exam_date"]))
days = (exam - dt.date.today()).days
if days < 0:
    st.error("考试日期已过：如果是考明年上半年，把上面的日期改成 2027-06 即可，计划会自动重排。")
    days = abs(days)
    st.info(f"已按“距考试 {days} 天”生成计划。")

st.metric("剩余天数", f"{days} 天", exam.strftime("%Y-%m-%d"))

# ---- 三阶段计划 ----
if days <= 35:
    phases = [
        ("第一阶段 · 考点过一遍 + 章节刷题", max(days * 5 // 10, 1), [
            "每天先看 2~3 章「考点速记」，看完立刻刷对应章节题",
            "每天刷题量 ≥ 每日目标；做错的题当天看懂解析",
            "法规重点章：4银行体系、5存款、6贷款、13资本、14风险、16民事、22消保",
            "理财重点章：2法律法规、4金融产品、6计算（公式每天默写一遍）",
        ]),
        ("第二阶段 · 模拟考 + 错题清零", max(days * 3 // 10, 1), [
            "每 2 天一套模拟考（两科轮流），严格计时120分钟",
            "考完当天把错题全部重做一遍，错题本清零再考下一套",
            "正确率低于60%的章节回「考点速记」重看",
        ]),
        ("考前冲刺", min(max(days - days * 8 // 10, 2), 5), [
            "只看「只看高频」的考点 + 收藏夹 + 错题本",
            "第6章理财公式表每天默写：复利终值现值、年金、72法则",
            "考前一天不做新题，早睡",
        ]),
    ]
else:
    phases = [
        ("第一阶段 · 基础（约50%时间）", days * 5 // 10, [
            "按章顺序：考点速记 → 章节刷题，稳扎稳打过完两科",
            "每周抽一天复盘本周错题",
        ]),
        ("第二阶段 · 强化（约30%时间）", days * 3 // 10, [
            "每周 2~3 套模拟考，重点补正确率低于60%的章节",
        ]),
        ("第三阶段 · 冲刺（考前）", days - days * 8 // 10, [
            "高频考点 + 错题本 + 收藏夹滚动过，保持手感",
        ]),
    ]

left = days
for i, (name, span, tasks) in enumerate(phases, 1):
    span = min(span, left)
    left -= span
    with st.container(border=True):
        end = dt.date.today() + dt.timedelta(days=max(sum(p[1] for p in phases[:i]), 1) - 1)
        st.markdown(f"**{name}**　:gray[约 {span} 天]")
        for t in tasks:
            st.markdown(f"- {t}")

# ---- 今日建议 ----
st.subheader("今天的建议")
if items:
    weak = []
    for subj, meta in core.SUBJECTS.items():
        s_items = [q for q in items if q["subject"] == subj]
        stats = []
        for ch_no in meta["chapters"]:
            pool = [q for q in s_items if q["chapter"] == ch_no]
            if not pool:
                continue
            seen = sum(1 for q in pool if prog.data["questions"].get(q["id"], {}).get("seen", 0) > 0)
            stats.append((seen / len(pool), ch_no, len(pool), seen))
        stats.sort()
        for cov, ch_no, n, s in stats[:2]:
            weak.append(f"{meta['name']}第{ch_no}章（{core.SUBJECTS[subj]['chapters'][ch_no]}，已刷 {s}/{n}）")
    wrong_n = len(prog.wrong_ids(items))
    today = prog.today()
    remain_today = max(core.load_config()["daily_goal"] - today["answered"], 0)
    st.markdown(
        f"""
1. 今日还差 **{remain_today} 题** 到每日目标
2. 优先主攻薄弱章节：{'；'.join(weak)}
3. 错题本待重做 **{wrong_n} 题**，有空就清一清
4. 看考点速记时开着「只看高频」，省时间
"""
    )

# ---- 章节覆盖表 ----
with st.expander("章节覆盖明细（刷了多少、正确率如何）"):
    subject = st.selectbox(
        "科目",
        options=["law", "finance"],
        format_func=lambda s: core.SUBJECTS[s]["name"],
        key="plan_subject",
    )
    rows = []
    for ch_no, ch_name in core.SUBJECTS[subject]["chapters"].items():
        pool = [q for q in items if q["subject"] == subject and q["chapter"] == ch_no]
        seen_ids = [q["id"] for q in pool if prog.data["questions"].get(q["id"], {}).get("seen", 0) > 0]
        wrong = sum(
            prog.data["questions"].get(qid, {}).get("wrong", 0) for qid in seen_ids
        )
        seen_n = len(seen_ids)
        tried = sum(prog.data["questions"].get(qid, {}).get("seen", 0) for qid in seen_ids)
        rows.append({
            "章节": f"第{ch_no}章 {ch_name}",
            "题库题量": len(pool),
            "已刷人数次": tried,
            "覆盖": seen_n / len(pool) if pool else 0,
            "累计答错": wrong,
        })
    st.dataframe(
        rows,
        hide_index=True,
        column_config={"覆盖": st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=1)},
    )
