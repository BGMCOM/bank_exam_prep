"""题库体检脚本（独立运行，不依赖 streamlit）。

用法：python scripts/validate_bank.py
输出：每个文件的解析情况、每科每章每题型题量、重复id、无法支撑模拟考的缺口。
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import MOCK_SPEC, SUBJECTS, check_item, normalize_item  # noqa: E402

Q_DIR = ROOT / "data" / "questions"
P_DIR = ROOT / "data" / "points"


def main() -> None:
    items: list[dict] = []
    dup = Counter()
    print("=" * 60)
    for fp in sorted(Q_DIR.glob("*.json")):
        try:
            raw = json.loads(fp.read_text("utf-8-sig"))
        except Exception as e:  # noqa: BLE001
            print(f"[X] {fp.name}: JSON 解析失败 - {e}")
            continue
        if isinstance(raw, dict):
            raw = raw.get("questions", [])
        ok = bad = 0
        for i, q in enumerate(raw):
            if not isinstance(q, dict):
                bad += 1
                continue
            q = normalize_item(q)
            err = check_item(q)
            if err:
                bad += 1
                print(f"  [!] {fp.name} 第{i + 1}条 {q.get('id', '?')}: {err}")
                continue
            dup[q["id"]] += 1
            items.append(q)
            ok += 1
        print(f"[√] {fp.name}: 合法 {ok} 条, 问题 {bad} 条")
    print("=" * 60)

    for qid, n in dup.items():
        if n > 1:
            print(f"[!] 重复 id: {qid} x{n}")

    for subj, meta in SUBJECTS.items():
        print(f"\n◆ {meta['name']}")
        type_count: Counter = Counter()
        for ch_no, ch_name in meta["chapters"].items():
            pool = [q for q in items if q["subject"] == subj and q["chapter"] == ch_no]
            tc = Counter(q["type"] for q in pool)
            type_count.update(tc)
            flag = "" if pool else "  ← 无题!"
            print(f"  第{ch_no:>2}章 {ch_name}: 共{len(pool):>3} (单{tc['single']}/多{tc['multiple']}/判{tc['judge']}){flag}")
        spec = MOCK_SPEC[subj]
        need_total = sum(spec[t][0] for t in spec)
        have = sum(1 for q in items if q["subject"] == subj)
        print(f"  合计 {have} 题（模拟考需要约 {need_total} 题）")
        for t in ("single", "multiple", "judge"):
            need = spec[t][0]
            have_t = type_count[t]
            mark = "√" if have_t >= need else f"缺 {need - have_t}"
            print(f"    {t}: {have_t} / 需 {need} → {mark}")

    # 考点速记
    print("\n" + "=" * 60)
    for fp in sorted(P_DIR.glob("*.json")):
        try:
            data = json.loads(fp.read_text("utf-8-sig"))
            chapters = data.get("chapters", [])
            n = sum(len(c.get("points", [])) for c in chapters)
            hot = sum(1 for c in chapters for p in c.get("points", []) if p.get("hot"))
            print(f"[√] {fp.name}: subject={data.get('subject')} {len(chapters)}章 {n}条考点 高频{hot}")
            for c in chapters:
                if not c.get("points"):
                    print(f"  [!] 第{c.get('no')}章无考点")
        except Exception as e:  # noqa: BLE001
            print(f"[X] {fp.name}: {e}")


if __name__ == "__main__":
    main()
