"""银行从业备考通 —— 数据加载、题库校验、学习记录、模拟考抽题与判分。"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import random
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
Q_DIR = DATA_DIR / "questions"
P_DIR = DATA_DIR / "points"
PROGRESS_PATH = DATA_DIR / "progress.json"
CONFIG_PATH = ROOT / "config.json"

SUBJECTS = {
    "law": {
        "name": "银行业法律法规与综合能力",
        "chapters": {
            1: "经济基础知识", 2: "金融基础知识", 3: "金融市场", 4: "银行体系",
            5: "存款业务", 6: "贷款业务", 7: "结算、代理及托管业务", 8: "银行卡业务",
            9: "理财与同业业务", 10: "银行管理基础", 11: "公司治理、内部控制与合规管理",
            12: "商业银行资产负债管理", 13: "资本管理", 14: "风险管理",
            15: "银行基本法律法规", 16: "民事法律制度", 17: "商事法律制度",
            18: "刑事法律制度", 19: "银行监管体制", 20: "银行自律与市场约束",
            21: "清廉金融", 22: "银行业消费者权益保护",
        },
    },
    "finance": {
        "name": "个人理财",
        "chapters": {
            1: "个人理财概述", 2: "个人理财业务相关法律法规", 3: "理财投资市场概述",
            4: "金融投资产品概述", 5: "客户分类与需求分析", 6: "理财规划计算工具与方法",
            7: "理财师的工作流程和方法",
        },
    },
}

# 真实考试题型结构：题型 -> (题量, 每题分值)。题量不足时模拟考按实有题量抽题。
MOCK_SPEC = {
    "law": {"single": (90, 0.5), "multiple": (40, 1.0), "judge": (15, 1.0)},
    "finance": {"single": (90, 0.5), "multiple": (30, 1.5), "judge": (10, 1.0)},
}
TYPE_LABEL = {"single": "单选题", "multiple": "多选题", "judge": "判断题"}
LETTERS = "ABCDEFGH"
EXAM_MINUTES = 120

# ---------------------------------------------------------------------------
# 配置
# ---------------------------------------------------------------------------

DEFAULT_CONFIG = {
    "exam_date": "2026-10-24",   # 2026下半年考试日
    "pass_line": 60,
    "daily_goal": 60,
}


def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    try:
        raw = json.loads(CONFIG_PATH.read_text("utf-8"))
        if isinstance(raw, dict):
            cfg.update({k: raw[k] for k in DEFAULT_CONFIG if k in raw})
    except Exception:
        pass
    return cfg


def save_config(cfg: dict) -> None:
    CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), "utf-8")


# ---------------------------------------------------------------------------
# 题目校验与加载
# ---------------------------------------------------------------------------

def normalize_item(q: dict) -> dict:
    q = dict(q)
    q["question"] = str(q.get("question", "")).strip()
    q["options"] = [str(o).strip() for o in q.get("options", [])]
    q["explanation"] = str(q.get("explanation", "")).strip()
    if q.get("plain") is not None:
        q["plain"] = str(q["plain"]).strip() or None
    if q.get("type") in ("single", "multiple"):
        ans = str(q.get("answer", "")).upper().replace(" ", "").replace("，", "")
        if q["type"] == "multiple":
            ans = "".join(sorted(set(c for c in ans if c in "ABCDE")))
        q["answer"] = ans
    return q


def check_item(q: dict) -> str | None:
    """返回错误原因；None 表示通过。"""
    for field in ("id", "subject", "type", "question", "options", "answer", "explanation"):
        if field not in q or q[field] in (None, "", []):
            return f"缺少字段 {field}"
    if q["subject"] not in SUBJECTS:
        return "subject 不合法"
    ch = q.get("chapter")
    if not isinstance(ch, int) or ch not in SUBJECTS[q["subject"]]["chapters"]:
        return "chapter 不合法"
    if q["type"] not in ("single", "multiple", "judge"):
        return "type 不合法"
    opts = q["options"]
    if not isinstance(opts, list):
        return "options 不是数组"
    if q["type"] == "judge":
        if opts != ["正确", "错误"]:
            return "判断题 options 应为 [正确, 错误]"
        if q["answer"] not in ("正确", "错误"):
            return "判断题 answer 应为 正确/错误"
    else:
        n_opts = 4 if q["type"] == "single" else 5  # 多选题真题常为5选项(A-E)
        if not (4 <= len(opts) <= n_opts) or any(not o for o in opts):
            return f"选项应为4~{n_opts}个非空文本"
        if len(set(opts)) != len(opts):
            return "选项内容重复"
        ans = q["answer"]
        max_letter = chr(ord("A") + len(opts) - 1)
        if not ans or not ("A" <= max(ans) <= max_letter):
            return f"answer 字母应落在 A~{max_letter}"
        if q["type"] == "single" and len(ans) != 1:
            return "单选题 answer 应为单个字母"
        if q["type"] == "multiple" and (len(set(ans)) != len(ans) or len(ans) < 2):
            return "多选题 answer 应为2~4个不同字母"
    return None


def load_questions() -> tuple[list[dict], list[tuple[str, str]]]:
    """读取 data/questions/*.json，返回 (合法题目列表, [(文件名, 错误), ...])。"""
    items: list[dict] = []
    errors: list[tuple[str, str]] = []
    seen_ids: set[str] = set()
    if not Q_DIR.exists():
        return items, errors
    for fp in sorted(Q_DIR.glob("*.json")):
        try:
            raw = json.loads(fp.read_text("utf-8-sig"))
        except Exception as e:  # noqa: BLE001
            errors.append((fp.name, f"JSON 解析失败：{e}"))
            continue
        if isinstance(raw, dict):
            raw = raw.get("questions", [])
        if not isinstance(raw, list):
            errors.append((fp.name, "顶层不是数组"))
            continue
        for i, q in enumerate(raw):
            if not isinstance(q, dict):
                errors.append((fp.name, f"第{i + 1}条不是对象"))
                continue
            q = normalize_item(q)
            err = check_item(q)
            if err:
                errors.append((fp.name, f"{q.get('id', i + 1)}：{err}"))
                continue
            if q["id"] in seen_ids:
                errors.append((fp.name, f"{q['id']}：id 重复，已跳过"))
                continue
            seen_ids.add(q["id"])
            items.append(q)
    return items, errors


def load_points() -> dict:
    """读取考点速记，返回 {subject: data}，读取失败的主题不存在。"""
    out: dict = {}
    if not P_DIR.exists():
        return out
    for fp in sorted(P_DIR.glob("*.json")):
        try:
            data = json.loads(fp.read_text("utf-8-sig"))
            if isinstance(data, dict) and data.get("subject"):
                out[data["subject"]] = data
        except Exception:  # noqa: BLE001
            continue
    return out


# ---------------------------------------------------------------------------
# 学习记录
# ---------------------------------------------------------------------------

class Progress:
    """progress.json 的读写封装：按题统计 + 每日打卡 + 模拟考成绩。"""

    def __init__(self) -> None:
        self.path = PROGRESS_PATH
        self.data = self._load()

    def _load(self) -> dict:
        try:
            d = json.loads(self.path.read_text("utf-8"))
            if isinstance(d, dict):
                d.setdefault("questions", {})
                d.setdefault("daily", {})
                d.setdefault("mocks", [])
                return d
        except Exception:  # noqa: BLE001
            pass
        return {"questions": {}, "daily": {}, "mocks": []}

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False), "utf-8")
        tmp.replace(self.path)

    # ---- 单题 ----
    def qstat(self, qid: str) -> dict:
        return self.data["questions"].setdefault(
            qid, {"seen": 0, "wrong": 0, "streak": 0, "star": False}
        )

    def record(self, qid: str, correct: bool) -> None:
        s = self.qstat(qid)
        s["seen"] += 1
        if correct:
            s["streak"] = s.get("streak", 0) + 1
        else:
            s["streak"] = 0
            s["wrong"] = s.get("wrong", 0) + 1
        day = self.data["daily"].setdefault(
            dt.date.today().isoformat(), {"answered": 0, "correct": 0}
        )
        day["answered"] += 1
        if correct:
            day["correct"] += 1
        self.save()

    def toggle_star(self, qid: str) -> bool:
        s = self.qstat(qid)
        s["star"] = not s.get("star", False)
        self.save()
        return s["star"]

    def is_wrong(self, qid: str) -> bool:
        s = self.data["questions"].get(qid, {})
        return s.get("wrong", 0) > 0 and s.get("streak", 0) < 2

    def is_mastered(self, qid: str) -> bool:
        s = self.data["questions"].get(qid, {})
        return s.get("wrong", 0) > 0 and s.get("streak", 0) >= 2

    def wrong_ids(self, items: list[dict]) -> list[str]:
        return [q["id"] for q in items if self.is_wrong(q["id"])]

    def starred_ids(self, items: list[dict]) -> list[str]:
        return [q["id"] for q in items if self.data["questions"].get(q["id"], {}).get("star")]

    # ---- 汇总 ----
    def totals(self, items: list[dict]) -> tuple[int, int]:
        """(累计答题次数, 累计答错次数)"""
        seen = sum(self.data["questions"].get(q["id"], {}).get("seen", 0) for q in items)
        wrong = sum(self.data["questions"].get(q["id"], {}).get("wrong", 0) for q in items)
        return seen, wrong

    def streak_days(self) -> int:
        days = sorted(self.data["daily"].keys(), reverse=True)
        streak = 0
        cur = dt.date.today()
        if not days or days[0] not in (cur.isoformat(), (cur - dt.timedelta(days=1)).isoformat()):
            return 0
        for day in days:
            if self.data["daily"][day].get("answered", 0) <= 0:
                break
            streak += 1
        return streak

    def today(self) -> dict:
        return self.data["daily"].get(
            dt.date.today().isoformat(), {"answered": 0, "correct": 0}
        )

    def last_days(self, n: int = 7) -> list[tuple[str, int]]:
        out = []
        for i in range(n - 1, -1, -1):
            day = (dt.date.today() - dt.timedelta(days=i)).isoformat()
            out.append((day[5:], self.data["daily"].get(day, {}).get("answered", 0)))
        return out

    def add_mock(self, subject: str, score: float, pass_line: float, detail: dict) -> None:
        self.data["mocks"].append(
            {
                "date": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
                "subject": subject,
                "score": round(score, 1),
                "passed": score >= pass_line,
                "per_type": detail.get("per_type", {}),
            }
        )
        self.save()

    def reset(self) -> None:
        self.data = {"questions": {}, "daily": {}, "mocks": []}
        self.save()


def get_progress() -> Progress:
    return Progress()


# ---------------------------------------------------------------------------
# 模拟考抽题与判分
# ---------------------------------------------------------------------------

def sample_mock(subject: str, items: list[dict], seed: int | None = None) -> list[dict]:
    """按真实考试结构抽题：单选 -> 多选 -> 判断。题量不足的题型抽实有量。"""
    spec = MOCK_SPEC[subject]
    rng = random.Random(seed)
    paper: list[dict] = []
    for t in ("single", "multiple", "judge"):
        n, _ = spec[t]
        pool = [q for q in items if q["subject"] == subject and q["type"] == t]
        paper.extend(rng.sample(pool, min(n, len(pool))))
    return paper


def _letters_match(user: str, right: str, qtype: str) -> bool:
    if qtype == "multiple":
        return sorted(set(user)) == sorted(set(right))
    return user == right


def grade_mock(paper: list[dict], answers: dict[str, str]) -> dict:
    """判分。answers: {qid: 用户答案字母串/正确|错误}。"""
    spec = MOCK_SPEC[paper[0]["subject"]]
    score = 0.0
    total = 0.0
    per_type: dict[str, list[int]] = {}
    per_chapter: dict[int, list[int]] = {}
    wrong: list[dict] = []
    for q in paper:
        pts = spec[q["type"]][1]
        total += pts
        user = answers.get(q["id"], "")
        ok = bool(user) and _letters_match(user, q["answer"], q["type"])
        if ok:
            score += pts
        else:
            wrong.append(q)
        pt = per_type.setdefault(q["type"], [0, 0])
        pt[1] += 1
        pt[0] += 1 if ok else 0
        pc = per_chapter.setdefault(q["chapter"], [0, 0])
        pc[1] += 1
        pc[0] += 1 if ok else 0
    cfg = load_config()
    return {
        "score": round(score, 1),
        "total": total,
        "passed": score >= cfg["pass_line"],
        "per_type": per_type,
        "per_chapter": per_chapter,
        "wrong": wrong,
        "blank": sum(1 for q in paper if not answers.get(q["id"])),
    }


# ---------------------------------------------------------------------------
# 导入 / 导出
# ---------------------------------------------------------------------------

_SUBJECT_ALIAS = {"law": "law", "finance": "finance", "法律法规": "law", "法规": "law",
                  "个人理财": "finance", "理财": "finance"}
_TYPE_ALIAS = {"single": "single", "multiple": "multiple", "judge": "judge",
               "单选": "single", "单选题": "single", "多选": "multiple", "多选题": "multiple",
               "判断": "judge", "判断题": "judge"}


def parse_import_rows(rows: list[dict]) -> tuple[list[dict], list[str]]:
    """把导入的原始行转成标准题目。返回 (合法题目, 错误列表)。"""
    good, errors = [], []
    for i, row in enumerate(rows):
        row = {str(k).strip().lower(): v for k, v in row.items() if k is not None}
        g = lambda *names: next((row[n] for n in names if row.get(n) not in (None, "")), None)  # noqa: E731
        subj = g("subject", "科目")
        subj = _SUBJECT_ALIAS.get(str(subj).strip() if subj else "", None)
        typ = g("type", "题型")
        typ = _TYPE_ALIAS.get(str(typ).strip() if typ else "", None)
        opts = g("options", "选项")
        if isinstance(opts, str):
            try:
                opts = json.loads(opts)
            except Exception:  # noqa: BLE001
                opts = None
        if not isinstance(opts, list):
            oa, ob, oc, od = g("optiona", "选项a"), g("optionb", "选项b"), g("optionc", "选项c"), g("optiond", "选项d")
            opts = [oa, ob, oc, od]
        q = {
            "id": str(g("id") or f"IMP-{i + 1:04d}"),
            "subject": subj,
            "chapter": g("chapter", "章节"),
            "type": typ,
            "question": str(g("question", "题干", "题目") or "").strip(),
            "options": opts,
            "answer": str(g("answer", "答案") or "").strip(),
            "explanation": str(g("explanation", "解析") or "").strip(),
            "plain": g("plain", "人话解释"),
            "hot": str(g("hot", "高频")).strip().lower() in ("1", "true", "是", "y", "yes"),
        }
        try:
            q["chapter"] = int(q["chapter"])
        except (TypeError, ValueError):
            pass
        q = normalize_item(q)
        err = check_item(q)
        if err:
            errors.append(f"第{i + 1}行：{err}")
        else:
            good.append(q)
    return good, errors


def read_import_file(name: str, blob: bytes) -> list[dict]:
    suffix = Path(name).suffix.lower()
    text = blob.decode("utf-8-sig", errors="replace")
    if suffix == ".json":
        data = json.loads(text)
        if isinstance(data, dict):
            data = data.get("questions", [])
        if not isinstance(data, list):
            raise ValueError("JSON 顶层应为题目数组")
        return data
    if suffix == ".csv":
        return list(csv.DictReader(io.StringIO(text)))
    if suffix in (".xlsx", ".xls"):
        from openpyxl import load_workbook  # 延迟导入

        wb = load_workbook(io.BytesIO(blob), read_only=True, data_only=True)
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return []
        header = [str(h).strip() if h is not None else "" for h in rows[0]]
        return [dict(zip(header, r)) for r in rows[1:] if any(v is not None for v in r)]
    raise ValueError("仅支持 .json / .csv / .xlsx")


def save_imported(new_items: list[dict]) -> int:
    """追加到 imported.json，按题干去重。返回实际新增数。"""
    path = Q_DIR / "imported.json"
    exist: list[dict] = []
    if path.exists():
        try:
            exist = json.loads(path.read_text("utf-8-sig"))
        except Exception:  # noqa: BLE001
            exist = []
    known = {str(q.get("question", "")).strip() for q in exist}
    added = 0
    for q in new_items:
        if q["question"] in known:
            continue
        q = dict(q)
        q["id"] = f"IMP-{len(exist) + 1:04d}"
        exist.append(q)
        known.add(q["question"])
        added += 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(exist, ensure_ascii=False, indent=1), "utf-8")
    return added


def source_note(q: dict) -> str:
    """真题来源标注（如果有）。"""
    return f"　:gray[📎 {q['src']}]" if q.get("src") else ""


def anki_tsv(items: list[dict]) -> str:
    """导出 Anki 可直接导入的 TSV（字段分隔 Tab，HTML 换行）。"""
    def clean(s: str) -> str:
        return s.replace("\t", " ").replace("\n", "<br>")

    rows = []
    for q in items:
        if q["type"] == "judge":
            front = q["question"] + "<br>（判断题）"
        else:
            opts = "<br>".join(f"{LETTERS[i]}. {o}" for i, o in enumerate(q["options"]))
            front = q["question"] + "<br><br>" + opts
        back = f"<b>答案：{q['answer']}</b><br>{q['explanation']}"
        if q.get("plain"):
            back += f"<br><br>人话：{q['plain']}"
        tags = f"{q['subject']} ch{q['chapter']} {q['type']}" + (" hot" if q.get("hot") else "")
        rows.append(f"{clean(front)}\t{clean(back)}\t{tags}")
    return "\n".join(rows)
