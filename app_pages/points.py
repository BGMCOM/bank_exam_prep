import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

import core

points = core.load_points()

st.title("考点速记")
st.caption("按 2024 版教材章节整理的高频考点，考前直接背这一套。")

if not points:
    st.warning("考点文件还没生成，稍等片刻后刷新本页。")
    st.stop()

labels = {s: core.SUBJECTS[s]["name"] for s in points}
subject = st.segmented_control(
    "科目", options=list(points.keys()), format_func=lambda s: labels[s], default=next(iter(points))
)
if subject is None:
    st.stop()

data = points[subject]
c1, c2 = st.columns([3, 1])
kw = c1.text_input("搜索考点关键词", "", placeholder="如：存款保险、资本充足率、复利……")
only_hot = c2.toggle("只看高频考点", value=False)

total = sum(len(ch["points"]) for ch in data.get("chapters", []))
hot_n = sum(1 for ch in data.get("chapters", []) for p in ch["points"] if p.get("hot"))
st.caption(f"共 {len(data.get('chapters', []))} 章 · {total} 条考点 · 其中高频 {hot_n} 条")

kw_s = kw.strip()
for ch in data.get("chapters", []):
    pts = ch.get("points", [])
    if only_hot:
        pts = [p for p in pts if p.get("hot")]
    if kw_s:
        pts = [
            p for p in pts
            if kw_s in p.get("t", "") or kw_s in p.get("d", "") or kw_s in p.get("plain", "")
        ]
    title = f"第{ch['no']}章 {ch.get('title', '')}"
    n_hot = sum(1 for p in pts if p.get("hot"))
    if n_hot:
        title += f"　:red[🔥{n_hot}]"
    with st.expander(title, expanded=bool(kw_s or only_hot)):
        if not pts:
            st.caption("没有匹配的考点。")
            continue
        for i, p in enumerate(pts, 1):
            head = f"**{i}. {p.get('t', '')}**"
            if p.get("hot"):
                head += "　:red[高频]"
            st.markdown(head)
            if p.get("d"):
                st.markdown(p["d"])
            if p.get("plain"):
                st.markdown(f":material/lightbulb: **人话**：{p['plain']}")
            if p.get("mn"):
                st.success(f"口诀：{p['mn']}")
            st.divider()
