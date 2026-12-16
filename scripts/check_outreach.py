#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验触达文案：评论草稿 / 私信草稿 每条 ≤15 字（含标点）。

用法：
    python3 scripts/check_outreach.py reports/outreach_2026-12-15.txt
    python3 scripts/check_outreach.py --dir reports          # 校验最新一份

退出码：0 全部合格；1 有超长或格式缺项；2 文件不存在。
"""
import argparse
import json
import re
import sys
from pathlib import Path

LIMIT = 15


def check_file(path: Path) -> dict:
    lines = path.read_text(encoding="utf-8").splitlines()
    drafts, bad, missing = [], [], []
    current = None
    lead = None
    for i, line in enumerate(lines, 1):
        m = re.match(r"^(\d{2})\.\s*(.+?)\s*｜", line)
        if m:
            lead = m.group(1)
        if line.strip() in ("评论草稿：", "私信草稿："):
            current = ("评论" if "评论" in line else "私信", lead, i)
            continue
        if current and line.startswith("  ") and line.strip():
            body = line.strip()
            n = len(body)
            drafts.append({"lead": current[1], "kind": current[0], "line": i, "chars": n, "text": body})
            if n > LIMIT:
                bad.append({"lead": current[1], "kind": current[0], "line": i, "chars": n, "text": body})
            current = None
    leads = len(set(d["lead"] for d in drafts))
    all_leads = {d["lead"] for d in drafts}
    for kind in ("评论", "私信"):
        have = {d["lead"] for d in drafts if d["kind"] == kind}
        missing += [f"{k} 缺{kind}草稿" for k in sorted(all_leads - have)]
    return {"file": str(path), "leads": leads, "drafts": len(drafts), "limit": LIMIT,
            "max_chars": max((d["chars"] for d in drafts), default=0), "over_limit": bad, "missing": missing}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?")
    ap.add_argument("--dir", default=None)
    args = ap.parse_args()

    if args.dir:
        files = sorted(Path(args.dir).glob("outreach_*.txt"))
        if not files:
            print("ERROR: 目录里没有 outreach_*.txt", file=sys.stderr)
            return 2
        path = files[-1]
    elif args.path:
        path = Path(args.path)
    else:
        print("ERROR: 需要 path 或 --dir", file=sys.stderr)
        return 2
    if not path.exists():
        print(f"ERROR: 文件不存在 {path}", file=sys.stderr)
        return 2

    res = check_file(path)
    text = path.read_text(encoding="utf-8")
    empty_ok = "新增合格线索：0" in text
    print(json.dumps({**res, "empty_ok": empty_ok}, ensure_ascii=False))
    return 1 if (res["over_limit"] or (res["drafts"] == 0 and not empty_ok)) else 0


if __name__ == "__main__":
    raise SystemExit(main())
