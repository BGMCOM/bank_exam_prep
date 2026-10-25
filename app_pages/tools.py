import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

import core

items, errors = core.load_questions()
prog = core.get_progress()
cfg = core.load_config()

st.title("题库工具")
st.caption("导入外部题库、导出 Anki 卡片、管理学习记录。")

tab_import, tab_export, tab_data, tab_info = st.tabs(
    ["📥 导入题库", "📤 导出", "🗂 数据管理", "📌 考试须知"]
)

with tab_import:
    st.markdown(
        """
上传 **.json / .csv / .xlsx** 题库文件，自动校验后合并进本地题库（按题干去重）。

支持两种列格式：
1. 标准格式：`id, subject, chapter, type, question, options(列表或JSON串), answer, explanation, plain, hot`
2. 展开格式：`subject, chapter, type, question, optionA, optionB, optionC, optionD, answer, explanation`

`subject` 填 `law`（法律法规）或 `finance`（个人理财），也接受中文“法律法规/个人理财”；`type` 填
`single/multiple/judge` 或中文“单选/多选/判断”；判断题 `options` 留空自动按 [正确,错误] 处理。
"""
    )
    up = st.file_uploader("选择文件", type=["json", "csv", "xlsx"])
    if up is not None:
        try:
            raw_rows = core.read_import_file(up.name, up.getvalue())
            good, bad = core.parse_import_rows(raw_rows)
            st.success(f"解析出 {len(good)} 道合法题目" + (f"，{len(bad)} 条不合格被跳过" if bad else ""))
            if bad:
                with st.expander("不合格明细"):
                    for b in bad[:100]:
                        st.caption(b)
            if good and st.button(f"合并入库（新增 {len(good)} 题到 imported.json）", type="primary"):
                added = core.save_imported(good)
                st.toast(f"已入库 {added} 题", icon="✅")
                st.rerun()
        except Exception as e:  # noqa: BLE001
            st.error(f"解析失败：{e}")
    st.divider()
    st.download_button(
        "下载导入模板（CSV）",
        data="\ufeff" + "subject,chapter,type,question,optionA,optionB,optionC,optionD,answer,explanation,plain,hot\n"
        "law,5,single,根据《存款保险条例》，存款保险最高偿付限额为（　）。,50万元,100万元,30万元,80万元,A,"
        "存款保险限额为50万元,同一存款人在同一家银行的本息合计50万以内全额偿付,true\n",
        file_name="题库导入模板.csv",
        mime="text/csv",
    )

with tab_export:
    if not items:
        st.info("题库为空，先导入或等题库生成。")
    else:
        st.markdown("**Anki 记忆卡片**：下载后用 [Anki](https://apps.ankiweb.net)（开源免费）导入——"
                    "文件 → 导入，字段分隔符选 Tab，勾选“允许字段中包含HTML”。")
        st.download_button(
            f"导出全部 {len(items)} 题为 Anki 卡片（TSV）",
            data=core.anki_tsv(items),
            file_name="anki_银行从业题库.txt",
            mime="text/tab-separated-values",
        )
        st.download_button(
            "导出全部题库（JSON）",
            data=json.dumps(items, ensure_ascii=False, indent=1),
            file_name="题库全量.json",
            mime="application/json",
        )
        st.download_button(
            "导出学习记录（JSON）",
            data=json.dumps(prog.data, ensure_ascii=False, indent=1),
            file_name="学习记录备份.json",
            mime="application/json",
        )

with tab_data:
    c1, c2, c3 = st.columns(3)
    c1.metric("题库总题量", len(items))
    c2.metric("已刷人次", sum(s.get("seen", 0) for s in prog.data["questions"].values()))
    c3.metric("模拟考次数", len(prog.data["mocks"]))
    if errors:
        with st.expander(f"题库中 {len(errors)} 条问题数据（加载时自动跳过）"):
            for name, err in errors[:100]:
                st.caption(f"{name}：{err}")
    st.divider()
    st.markdown("**危险操作**")
    if st.checkbox("我确认要清空全部学习记录（刷题、错题、模拟考成绩）"):
        if st.button("🗑 清空学习记录", type="primary"):
            prog.reset()
            st.toast("已清空", icon="🗑")
            st.rerun()

with tab_info:
    st.markdown(
        f"""
### 2026 年银行从业资格考试（初级）

| 事项 | 内容 |
| --- | --- |
| 下半年考试 | **2026年10月24日—25日** |
| 下半年报名 | 2026年8月31日12:00 — 10月10日17:00 |
| 准考证 | 考前一周左右打印 |
| 考试形式 | 机考闭卷，120分钟，满分100分，**60分及格** |
| 法规题型 | 单选90×0.5 + 多选40×1 + 判断15×1 |
| 理财题型 | 单选90×0.5 + 多选30×1.5 + 判断10×1 |
| 成绩管理 | 2次考试为一个周期滚动管理，两科可分次通过 |
| 大纲教材 | 2026年沿用2024年版（无改版） |
| 报名官网 | 中国银行业协会 银行业专业人员职业资格考试报名系统（ccbp.org.cn） |

### 关于真题

中国银行业协会**不公布真题及答案**，网络流传的均为“考生回忆版”，由各培训机构整理。
本程序题库为依据官方教材与现行监管规定整理的仿真题 + 少量回忆版真题，数字类考点已交叉核对；
但**个别题目与官方标准可能存在出入，以官方教材和当次考试为准**。

参考来源：[233网校考试时间](https://m.233.com/ccbp/bkzn/kaoshishijian.html) ·
[233网校个人理财题型](https://www.233.com/ccbp/zhinan/202310/25085045110590.html) ·
[希赛网题型汇总](https://www.educity.cn/ccbp/5343208.html)
"""
    )
