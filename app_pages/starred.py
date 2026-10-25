import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

import core

items, _ = core.load_questions()
prog = core.get_progress()

st.title("收藏夹")
st.caption("刷题时点“☆ 收藏本题”存进这里，适合考前过一遍易混考点。")

if not items:
    st.warning("题库为空。")
    st.stop()

by_id = {q["id"]: q for q in items}
starred = prog.starred_ids(items)

with st.sidebar:
    subject = st.selectbox(
        "科目",
        options=["all", "law", "finance"],
        format_func=lambda s: "全部科目" if s == "all" else core.SUBJECTS[s]["name"],
        key="star_subject",
    )

filtered = [
    by_id[qid]
    for qid in starred
    if qid in by_id and (subject == "all" or by_id[qid]["subject"] == subject)
]
st.markdown(f"**已收藏 {len(filtered)} 题**")

if not filtered:
    st.info("还没有收藏题目。去「练习刷题」点 ☆ 收藏易错、易混的题。")
    st.stop()

if st.button("▶ 练这批收藏题", type="primary"):
    st.session_state["prac_queue"] = [q["id"] for q in filtered]
    st.session_state["prac_scope_override"] = True
    st.session_state["prac_idx"] = 0
    st.switch_page("app_pages/practice.py")

for i, q in enumerate(filtered, 1):
    meta = core.SUBJECTS[q["subject"]]["chapters"][q["chapter"]]
    with st.expander(f"{i}. {q['question'][:36]}…　:gray[第{q['chapter']}章 · {core.TYPE_LABEL[q['type']]}]"):
        st.markdown(q["question"])
        if q["type"] != "judge":
            for L, o in zip(core.LETTERS, q["options"]):
                st.markdown(f"- {L}. {o}" + (" ✅" if L in q["answer"] else ""))
        st.markdown(f"**答案**：{q['answer']}")
        st.markdown(f"**解析**：{q['explanation']}{core.source_note(q)}")
        if q.get("plain"):
            st.markdown(f":material/lightbulb: **人话**：{q['plain']}")
        st.button("取消收藏", key=f"unstar_{q['id']}", on_click=prog.toggle_star, args=(q["id"],))
