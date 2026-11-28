# 银行从业备考通（初级）

Python + Streamlit 本地备考工具，覆盖《银行业法律法规与综合能力》和《个人理财》，提供章节练习、模拟考试、错题本、收藏、考点速记和学习计划。

[项目详情与使用说明](https://xianyu-corner.pages.dev/project-bank-exam-prep) · [个人网站](https://xianyu-corner.pages.dev) · [下载源码 ZIP](https://github.com/BGMCOM/bank_exam_prep/archive/refs/heads/main.zip)

## 环境与启动

需要 **Python 3.11 或更新版本**；本次在 Python 3.13、Streamlit 1.62.0 下验证。当前没有独立安装包，下载的是源码。

```powershell
git clone https://github.com/BGMCOM/bank_exam_prep.git
cd bank_exam_prep
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m streamlit run app.py
```

打开 <http://localhost:8770>。Windows 也可双击 `start_ccbp.bat`：优先使用项目 `.venv`，否则使用 PATH 中的 Python。脚本通过自身位置定位项目，不依赖原电脑路径。

macOS/Linux：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

## 实际界面

![实际运行界面](docs/images/bank-overview.webp)
![实际运行界面](docs/images/bank-practice.webp)

截图使用清空学习记录的隔离副本。仓库原有 `data/progress.json` 是已有学习记录；开始前可在“题库工具 → 数据管理”中备份或重置，不会自动清除。

## 功能

- 备考总览：累计练习、正确率、章节覆盖与模拟考试记录。
- 章节练习：按科目、章节、题型筛选，提交后显示答案与解析。
- 错题与收藏：重练、保存题目、按掌握情况移出错题。
- 模拟考试：按配置的题型结构组卷，计时、判分并输出报告。
- 学习计划与考点：章节计划、考点速记、关键词查找。
- 题库工具：导入 JSON/CSV/XLSX，导出题库、学习记录和 Anki 卡片。

## 数据与维护

| 文件 | 用途 |
| --- | --- |
| `data/questions/*.json` | 题库 |
| `data/points/*.json` | 考点速记 |
| `data/progress.json` | 本地学习记录，可备份或通过应用重置 |
| `config.json` | 考试日期、及格线、每日目标 |

验证题库：`python scripts/validate_bank.py`。也可以通过“题库工具”导入新题。题目格式与来源信息见 JSON 中的字段。

## 内容版本

当前题库、配置与考试须知保留原项目 **2026 年版**，并非自动更新的考试公告。默认考试日期可能已经过去，请按自己的安排修改 `config.json`。题库含教材整理题和来源字段标注的回忆题，仅供辅助练习，以当次官方材料与通知为准。

## 更新记录

- 2026-11-28：补充依赖清单、相对路径启动脚本、真实界面与可复现运行说明。
- 2026-10-25：初始题库、练习、模拟考试、错题本与学习计划。
