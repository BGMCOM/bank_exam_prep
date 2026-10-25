# -*- coding: utf-8 -*-
"""跨文件查重：题干归一化后完全一致/高度相似的题。"""
from __future__ import annotations

import json
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
Q_DIR = ROOT / "data" / "questions"


def norm(s: str) -> str:
    return re.sub(r"[\s（）()　,.，。、;；:：?？!！'\"]", "", s)


def main() -> None:
    items = []
    for fp in sorted(Q_DIR.glob("*.json")):
        try:
            raw = json.loads(fp.read_text("utf-8-sig"))
        except Exception:
            continue
        for q in raw if isinstance(raw, list) else []:
            if isinstance(q, dict):
                items.append((fp.name, q.get("id", "?"), norm(str(q.get("question", "")))))

    exact = {}
    near = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i][2], items[j][2]
            if not a or not b:
                continue
            if a == b:
                exact.setdefault((a,), []).append((items[i][0], items[i][1], items[j][0], items[j][1]))
            elif len(a) > 20 and len(b) > 20 and abs(len(a) - len(b)) <= 12:
                r = SequenceMatcher(None, a, b).ratio()
                if r >= 0.92:
                    near.append((items[i][0], items[i][1], items[j][0], items[j][1], round(r, 3)))

    print("=== 完全重复 ===")
    for group in exact.values():
        for pair in group:
            print(pair)
    if not exact:
        print("(无)")
    print("=== 高度相似(>=0.92) ===")
    for n in near[:80]:
        print(n)
    print(f"共 {len(near)} 组")


if __name__ == "__main__":
    main()
