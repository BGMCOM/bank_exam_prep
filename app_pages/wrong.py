import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

import core

items, _ = core.load_questions()
prog = core.get_progress()

st.title("错题本")
st.caption("做错自动收进来；重做连对 2 次自动移出（判定为已掌握）。")

if not items:
    st.warning("题库为空。")
    st.stop()

by_id = {q["id"]: q for q in items}
wrong_ids = prog.wrong_ids(items)
mastered_ids = [qid for qid in by_id if prog.is_mastered(qid)]

with st.sidebar:
    st.subheader("筛选")
    subject = st.selectbox(
        "科目",
        options=["all", "law", "finance"],
        format_func=lambda s: "全部科目" if s == "all" else core.SUBJECTS[s]["name"],
        key="wrong_subject",
    )


def _master(qid: str) -> None:
    s = prog.qstat(qid)
    s["streak"] = 2
    prog.save()


filtered = []
for qid in wrong_ids:
    q = by_id[qid]
    if subject != "all" and q["subject"] != subject:
        continue
    filtered.append(q)

st.markdown(f"**待重做 {len(filtered)} 题**　·　已掌握 {len(mastered_ids)} 题")

if filtered:
    if st.button("▶ 重做这批错题", type="primary"):
        st.session_state["prac_queue"] = [q["id"] for q in filtered]
        st.session_state["prac_scope_override"] = True
        st.session_state["prac_idx"] = 0
        st.switch_page("app_pages/practice.py")

    for i, q in enumerate(filtered, 1):
        meta = core.SUBJECTS[q["subject"]]["chapters"][q["chapter"]]
        stat = prog.data["questions"].get(q["id"], {})
        with st.expander(
            f"{i}. {q['question'][:36]}…　:gray[第{q['chapter']}章 · 错{stat.get('wrong', 0)}次]"
        ):
            st.markdown(q["question"])
            if q["type"] != "judge":
                for L, o in zip(core.LETTERS, q["options"]):
                    st.markdown(f"- {L}. {o}" + (" ✅" if L in q["answer"] else ""))
            st.markdown(f"**答案**：{q['answer']}")
            st.markdown(f"**解析**：{q['explanation']}{core.source_note(q)}")
            if q.get("plain"):
                st.markdown(f":material/lightbulb: **人话**：{q['plain']}")
            st.button("标为已掌握，移出错题本", key=f"master_{q['id']}", on_click=_master, args=(q["id"],))
else:
    st.success("这个科目暂时没有待重做的错题，太棒了！保持刷题节奏。")

if mastered_ids:
    with st.expander(f"已掌握 {len(mastered_ids)} 题（连对2次，仅存档）"):
        st.caption("、".join(by_id[i]["question"][:20] + "…" for i in mastered_ids[:50]))
