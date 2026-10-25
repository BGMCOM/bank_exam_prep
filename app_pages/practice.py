import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

import core

items, errors = core.load_questions()
prog = core.get_progress()

st.title("练习刷题")
st.caption("答题后立即判分并给解析；做错的题自动进错题本，连对 2 次自动移出。")

if not items:
    st.warning("题库为空：等题库文件生成后刷新，或到「题库工具」导入题库。")
    st.stop()

by_id = {q["id"]: q for q in items}

# ---------------- 设置（全部 widget 放在最前） ----------------
with st.sidebar:
    st.subheader("练习设置")
    subject = st.selectbox(
        "科目",
        options=["law", "finance"],
        format_func=lambda s: core.SUBJECTS[s]["name"],
        key="prac_subject",
    )
    chapters = core.SUBJECTS[subject]["chapters"]
    ch_choice = st.selectbox(
        "章节",
        options=["全部"] + [f"{k}章 {v}" for k, v in chapters.items()],
        key="prac_chapter",
    )
    types = st.multiselect(
        "题型",
        options=["single", "multiple", "judge"],
        default=["single", "multiple", "judge"],
        format_func=core.TYPE_LABEL.get,
        key="prac_types",
    )
    only_hot = st.toggle("只刷高频考点", key="prac_hot")
    recite = st.toggle("背题模式（直接看答案）", key="prac_recite")

scope = f"{subject}|{ch_choice}|{','.join(types)}|{only_hot}"

# 来自错题本/收藏夹的定向队列优先；进入“定向队列”模式后保持不变，直到改设置才重建
if st.session_state.get("prac_scope_override"):
    st.session_state["prac_scope_override"] = False
    st.session_state["prac_scope"] = "定向队列"
    queue = st.session_state["prac_queue"]
elif st.session_state.get("prac_scope") in (scope, "定向队列") and "prac_queue" in st.session_state:
    queue = st.session_state["prac_queue"]
else:
    pool = [q for q in items if q["subject"] == subject and q["type"] in types]
    if ch_choice != "全部":
        ch_no = int(ch_choice.split("章")[0])
        pool = [q for q in pool if q["chapter"] == ch_no]
    if only_hot:
        pool = [q for q in pool if q.get("hot")]
    queue = [q["id"] for q in pool]
    st.session_state["prac_queue"] = queue
    st.session_state["prac_scope"] = scope
    st.session_state["prac_idx"] = 0

if not queue:
    st.warning("这个范围内没有题目，请放宽筛选条件（题型选全、章节选“全部”、关掉只刷高频）。")
    st.stop()

if "prac_idx" not in st.session_state:
    st.session_state["prac_idx"] = 0

done_n = sum(1 for qid in queue if f"ans_{qid}" in st.session_state)
st.progress(done_n / len(queue), text=f"本范围已完成 {done_n}/{len(queue)} 题")

idx = st.session_state["prac_idx"]
idx = max(0, min(idx, len(queue) - 1))
qid = queue[idx]
q = by_id[qid]
meta = core.SUBJECTS[q["subject"]]["chapters"][q["chapter"]]
ans_key = f"ans_{qid}"

# ---------------- 题目 ----------------
st.markdown(
    f"### 第 {idx + 1} / {len(queue)} 题　"
    f":gray[第{q['chapter']}章 · {meta} · {core.TYPE_LABEL[q['type']]}]"
    + ("　:red[高频]" if q.get("hot") else "")
)
st.markdown(q["question"])

LETTERS = core.LETTERS


def _go(delta: int) -> None:
    st.session_state["prac_idx"] = max(0, min(st.session_state["prac_idx"] + delta, len(st.session_state["prac_queue"]) - 1))


def _jump() -> None:
    # 输入的是 1 基题号，prac_idx 是 0 基下标
    st.session_state["prac_idx"] = max(0, int(st.session_state["prac_jump"]) - 1) - 1


def _star(qid: str) -> None:
    prog.toggle_star(qid)


def _collect() -> str:
    if q["type"] == "multiple":
        return "".join(L for L in "ABCDE" if st.session_state.get(f"sel_{qid}_{L}"))
    sel = st.session_state.get(f"sel_{qid}")
    return sel if isinstance(sel, str) else ""


submitted = False
if not recite:
    # 作答控件
    if q["type"] == "multiple":
        st.markdown("选择所有正确选项：")
        for L, opt in zip(LETTERS, q["options"]):
            st.checkbox(f"**{L}.** {opt}", key=f"sel_{qid}_{L}", disabled=ans_key in st.session_state)
    else:
        opts = ["正确", "错误"] if q["type"] == "judge" else q["options"]
        letters = ["正确", "错误"] if q["type"] == "judge" else list("ABCD")
        st.radio(
            "选择答案",
            options=letters,
            format_func=lambda L, opts=opts: opts[letters.index(L)] if L in ("正确", "错误") else f"{L}. {opts[ord(L) - 65]}",
            key=f"sel_{qid}",
            index=None,
            label_visibility="collapsed",
            disabled=ans_key in st.session_state,
        )

    if ans_key not in st.session_state:
        col_a, col_b = st.columns([1, 3])
        submitted = col_a.button("提交答案", type="primary", key=f"sub_{qid}")
        if submitted:
            user = _collect()
            if not user:
                st.warning("先选择答案再提交。")
            else:
                ok = user == q["answer"] if q["type"] != "multiple" else sorted(set(user)) == sorted(set(q["answer"]))
                st.session_state[ans_key] = user
                prog.record(qid, ok)
                st.rerun()

if recite and ans_key not in st.session_state:
    st.session_state[ans_key] = "recite"

# ---------------- 反馈 ----------------
if ans_key in st.session_state:
    user = st.session_state[ans_key]
    if user == "recite":
        st.info(f"答案：**{q['answer']}**（背题模式，不计入对错统计）")
    else:
        ok = user == q["answer"] if q["type"] != "multiple" else sorted(set(user)) == sorted(set(q["answer"]))
        if ok:
            st.success(f"✅ 回答正确（{user}）")
        else:
            st.error(f"❌ 回答错误。你的答案：{user or '（未答）'}，正确答案：**{q['answer']}**")
    st.markdown(f"**解析**：{q['explanation']}{core.source_note(q)}")
    if q.get("plain"):
        st.markdown(f":material/lightbulb: **人话**：{q['plain']}")

star_on = prog.data["questions"].get(qid, {}).get("star", False)
st.button(
    ("★ 已收藏" if star_on else "☆ 收藏本题"),
    key=f"star_{qid}_{star_on}",
    on_click=_star,
    args=(qid,),
)

# ---------------- 导航 ----------------
st.divider()
if "prac_jump" not in st.session_state:
    st.session_state["prac_jump"] = 1
c1, c2, c3 = st.columns([1, 1, 2])
c1.button("← 上一题", on_click=_go, args=(-1,))
c2.button("下一题 →", on_click=_go, args=(1,), type="primary")
c3.number_input(
    "跳转到题号",
    min_value=1,
    max_value=len(queue),
    key="prac_jump",
    on_change=_jump,
)
