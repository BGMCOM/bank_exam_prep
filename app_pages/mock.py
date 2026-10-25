import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

import core

items, _ = core.load_questions()
prog = core.get_progress()

st.title("模拟考试")
st.caption("按真实考试的题型、题量、分值出卷，120分钟倒计时，多选题全对才得分（和考试一致）。")

if not items:
    st.warning("题库为空，等题库文件生成后刷新本页。")
    st.stop()

by_id = {q["id"]: q for q in items}
mock = st.session_state.get("mock")


def _start_exam(subject: str) -> None:
    paper = core.sample_mock(subject, items)
    st.session_state["mock"] = {
        "subject": subject,
        "ids": [q["id"] for q in paper],
        "start": dt.datetime.now().isoformat(),
        "done": False,
    }


# ================= 进行中或已交卷 =================
if mock:
    paper = [by_id[i] for i in mock["ids"] if i in by_id]
    subject = mock["subject"]
    spec = core.MOCK_SPEC[subject]
    start = dt.datetime.fromisoformat(mock["start"])
    elapsed_min = (dt.datetime.now() - start).total_seconds() / 60
    remain = core.EXAM_MINUTES - elapsed_min

    if not mock["done"]:
        with st.sidebar:
            st.subheader("考试进行中")
            if remain >= 0:
                st.metric("剩余时间", f"{int(remain)} 分 {int((remain % 1) * 60):02d} 秒")
            else:
                st.metric("已超时", f"{int(-remain)} 分钟", "交卷仅作练习参考")
            answered = sum(1 for q in paper if st.session_state.get(f"mk_{q['id']}"))
            st.progress(answered / len(paper) if paper else 0, text=f"已作答 {answered}/{len(paper)}")
            st.caption("倒计时随翻页刷新，以交卷时间计算实际用时。")

        if remain < 0:
            st.error("考试时间已到（120分钟），请尽快交卷，成绩仅作练习参考。")

        with st.form("mock_form", border=False):
            seq = 0
            for t in ("single", "multiple", "judge"):
                group = [q for q in paper if q["type"] == t]
                if not group:
                    continue
                st.subheader(
                    f"{core.TYPE_LABEL[t]}（共{len(group)}题，每题{spec[t][1]}分）"
                )
                for q in group:
                    seq += 1
                    meta = core.SUBJECTS[subject]["chapters"][q["chapter"]]
                    st.markdown(
                        f"**{seq}.** {q['question']}　:gray[第{q['chapter']}章]"
                        + ("　:red[高频]" if q.get("hot") else "")
                    )
                    if t == "multiple":
                        st.multiselect(
                            "选择所有正确选项",
                            options=[f"{L}. {o}" for L, o in zip(core.LETTERS, q["options"])],
                            key=f"mk_{q['id']}",
                            label_visibility="collapsed",
                        )
                    else:
                        opts = ["正确", "错误"] if t == "judge" else list("ABCD")
                        labels = ["正确", "错误"] if t == "judge" else q["options"]
                        st.radio(
                            "选择答案",
                            options=opts,
                            format_func=lambda L, labels=labels: (
                                L if L in ("正确", "错误") else f"{L}. {labels[ord(L) - 65]}"
                            ),
                            key=f"mk_{q['id']}",
                            index=None,
                            label_visibility="collapsed",
                        )
            submitted = st.form_submit_button("交卷", type="primary")

        if submitted:
            answers = {}
            for q in paper:
                k = f"mk_{q['id']}"
                if q["type"] == "multiple":
                    picked = st.session_state.get(k) or []
                    answers[q["id"]] = "".join(sorted(p[0] for p in picked))
                else:
                    v = st.session_state.get(k)
                    answers[q["id"]] = v if isinstance(v, str) else ""
            report = core.grade_mock(paper, answers)
            for q in paper:
                ok = answers.get(q["id"]) and (
                    answers[q["id"]] == q["answer"]
                    if q["type"] != "multiple"
                    else sorted(set(answers[q["id"]])) == sorted(set(q["answer"]))
                )
                prog.record(q["id"], bool(ok))
            prog.add_mock(subject, report["score"], core.load_config()["pass_line"], report)
            mock["done"] = True
            mock["report"] = {k: v for k, v in report.items() if k != "wrong"}
            mock["wrong_ids"] = [q["id"] for q in report["wrong"]]
            mock["answers"] = answers
            st.rerun()
    else:
        # ---------------- 成绩报告 ----------------
        report = mock["report"]
        answers = mock.get("answers", {})
        pass_line = core.load_config()["pass_line"]
        score = report["score"]
        ok = report["passed"]
        st.markdown("## 成绩报告")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("得分", f"{score:g} / 100")
        c2.metric("及格线", f"{pass_line} 分")
        c3.metric("结果", "🎉 及格" if ok else "继续加油")
        c4.metric("未作答", f"{report['blank']} 题")
        st.caption(
            f"{'达到及格线' if ok else '未达及格线'}。用时 {elapsed_min:.0f} 分钟 / 120 分钟。"
        )

        st.subheader("分题型得分")
        rows = []
        for t in ("single", "multiple", "judge"):
            if t in report["per_type"]:
                got, tot = report["per_type"][t]
                n, pts = spec[t]
                rows.append({
                    "题型": core.TYPE_LABEL[t],
                    "答对": f"{got}/{tot}",
                    "得分率": f"{got * pts:g} / {tot * pts:g} 分",
                })
        st.dataframe(rows, hide_index=True)

        st.subheader("分章节正确率（薄弱章节优先回考点）")
        ch_rows = []
        for ch_no, (got, tot) in sorted(report["per_chapter"].items()):
            ch_rows.append({
                "章节": f"第{ch_no}章 {core.SUBJECTS[subject]['chapters'][ch_no]}",
                "正确率": got / tot if tot else 0,
                "明细": f"{got}/{tot}",
            })
        st.dataframe(
            ch_rows,
            hide_index=True,
            column_config={"正确率": st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=1)},
        )

        wrong_qs = [by_id[i] for i in mock.get("wrong_ids", []) if i in by_id]
        st.subheader(f"错题回顾（{len(wrong_qs)} 题，已自动记入错题本）")
        for i, q in enumerate(wrong_qs, 1):
            u = answers.get(q["id"], "")
            with st.expander(f"{i}. {q['question'][:40]}…"):
                st.markdown(f"**题目**：{q['question']}")
                if q["type"] != "judge":
                    for L, o in zip(core.LETTERS, q["options"]):
                        mark = " ✅" if L in q["answer"] else (" ❌ 你的选择" if L in u else "")
                        st.markdown(f"- {L}. {o}{mark}")
                else:
                    st.markdown(f"- 正确答案：**{q['answer']}**（你答：{u or '未答'}）")
                st.markdown(f"**答案**：{q['answer']}")
                st.markdown(f"**解析**：{q['explanation']}{core.source_note(q)}")
                if q.get("plain"):
                    st.markdown(f":material/lightbulb: **人话**：{q['plain']}")

        c1, c2 = st.columns(2)
        if c1.button("🔄 再来一套新卷", type="primary"):
            del st.session_state["mock"]
            st.rerun()
        if c2.button("📖 去错题本重练"):
            st.session_state["prac_queue"] = mock.get("wrong_ids", [])
            st.session_state["prac_scope_override"] = True
            st.session_state["prac_idx"] = 0
            st.switch_page("app_pages/practice.py")

else:
    # ================= 开考前 =================
    with st.sidebar:
        st.subheader("选择科目")
        subject = st.selectbox(
            "科目",
            options=["law", "finance"],
            format_func=lambda s: core.SUBJECTS[s]["name"],
            key="mock_subject",
        )
    spec = core.MOCK_SPEC[subject]
    st.subheader(core.SUBJECTS[subject]["name"])
    st.markdown(
        f"""
| 题型 | 题量 | 每题分值 | 小计 |
| --- | --- | --- | --- |
| 单选题 | {spec['single'][0]} | {spec['single'][1]} | {spec['single'][0] * spec['single'][1]:g} 分 |
| 多选题 | {spec['multiple'][0]} | {spec['multiple'][1]} | {spec['multiple'][0] * spec['multiple'][1]:g} 分 |
| 判断题 | {spec['judge'][0]} | {spec['judge'][1]} | {spec['judge'][0] * spec['judge'][1]:g} 分 |
| **合计** | **{sum(spec[t][0] for t in spec)}** | — | **100 分** |
"""
    )
    # 题库充足度提示
    short = []
    for t in ("single", "multiple", "judge"):
        need = spec[t][0]
        have = sum(1 for q in items if q["subject"] == subject and q["type"] == t)
        if have < need:
            short.append(f"{core.TYPE_LABEL[t]}缺 {need - have} 题（用现有{have}题出卷）")
    if short:
        st.warning("题库还在扩充中：" + "；".join(short) + "。")
    st.info("计时 120 分钟；多选题必须全部选对才得分；交卷后自动出分并生成错题清单。")
    if st.button("开始考试", type="primary"):
        _start_exam(subject)
        st.rerun()
