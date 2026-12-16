#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成某一天的线索日报 markdown，并维护 reports/index.md。

用法：
    python3 scripts/daily_report.py              # 默认取「北京时间昨天」
    python3 scripts/daily_report.py --date 2026-12-15

只读 data/leads_merged_<D>.json；缺文件时 exit 3，不编造数据。
"""
import argparse
import collections
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"
REPORTS = REPO / "reports"
BJ = timezone(timedelta(hours=8))  # 容器无 tzdata，用固定偏移，避免 TZ= 失效


def beijing_yesterday() -> str:
    return (datetime.now(timezone.utc).astimezone(BJ).date() - timedelta(days=1)).isoformat()


def load_snapshot(day: str):
    p = DATA / f"leads_merged_{day}.json"
    if not p.exists():
        print(f"ERROR: 缺少快照 {p}（{day} 无数据或未推送）", file=sys.stderr)
        sys.exit(3)
    try:
        return p, json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"ERROR: {p} 解析失败：{exc}（{p.stat().st_size} 字节）", file=sys.stderr)
        sys.exit(4)


def cell(text, limit=60):
    s = (text or "").replace("|", "｜").replace("\n", " ").strip()
    return (s[:limit] + "…") if len(s) > limit else s


def build_report(day: str, snap: dict, prev: dict | None, src: Path) -> str:
    cands = snap.get("candidates") or []
    tiers = collections.Counter(c.get("tier") for c in cands)
    industries = collections.Counter(c.get("industry") for c in cands)
    new = [c for c in cands if str(c.get("first_seen_run", "")).startswith(day)]

    lines = [f"# 线索日报 {day}", ""]
    lines += [
        f"- 数据生成时间：`{snap.get('generated_at', '未知')}`（UTC）",
        f"- 累计线索：**{len(cands)} 条**（按 candidates 实算）｜A {tiers.get('A', 0)} / B {tiers.get('B', 0)} / C {tiers.get('C', 0)} / D {tiers.get('D', 0)}",
        f"- 覆盖行业：{len(industries)} 个｜采集轮次：{snap.get('totals', {}).get('runs', len(snap.get('runs') or []))}",
        f"- 数据文件：`{src.relative_to(REPO).as_posix()}`",
        "",
        "## 行业分布",
        "",
        "| 行业 | 条数 |",
        "|---|---|",
    ]
    for name, n in industries.most_common():
        lines.append(f"| {name or '未知'} | {n} |")

    b_list = [c for c in cands if c.get("tier") == "B"]
    lines += ["", f"## B 级线索（{len(b_list)} 条）", ""]
    if b_list:
        lines += ["| # | 用户名 | 行业 | 依据 | 联系线索 | 主页 |", "|---|---|---|---|---|---|"]
        for i, c in enumerate(b_list, 1):
            basis = c.get("comment") or c.get("video_title") or ""
            contact = c.get("contact_hint") or "-"
            lines.append(
                f"| {i} | {cell(c.get('username'), 24)} | {cell(c.get('industry'), 18)} | "
                f"{cell(basis, 60)} | {cell(contact, 24)} | {c.get('user_url') or '-'} |"
            )
    else:
        lines.append("本日无 B 级及以上线索。")

    lines += ["", f"## 当日新增（{len(new)} 条）", ""]
    if new:
        for c in new:
            lines.append(f"- {c.get('tier')}｜{c.get('username')}｜{c.get('industry')}｜{cell(c.get('comment') or c.get('video_title'), 50)}")
    else:
        lines.append("- 无新增（本日采集均为已见线索的新增证据）。")

    lines += ["", "## 与前一日对比", ""]
    if prev:
        pc = prev.get("candidates") or []
        pt = collections.Counter(c.get("tier") for c in pc)
        lines.append(
            f"- 条数 {len(cands)} vs {len(pc)}（{len(cands) - len(pc):+d}）｜"
            f"B {tiers.get('B', 0)} vs {pt.get('B', 0)}｜C {tiers.get('C', 0)} vs {pt.get('C', 0)}"
        )
    else:
        lines.append("- 无前日快照，无法对比。")

    lines += ["", "---", "", "数据来自 B 站公开视频与评论，仅用于商业研究与线索筛选；联系前请自行核实身份。", ""]
    return "\n".join(lines)


def rebuild_index() -> int:
    rows = []
    for p in sorted(REPORTS.glob("daily_*.md"), reverse=True):
        day = p.stem.removeprefix("daily_")
        try:
            snap = json.loads((DATA / f"leads_merged_{day}.json").read_text(encoding="utf-8"))
            cands = snap.get("candidates") or []
            t = collections.Counter(c.get("tier") for c in cands)
            rows.append(f"| {day} | {len(cands)} | {t.get('A', 0)} | {t.get('B', 0)} | {t.get('C', 0)} | {t.get('D', 0)} | [daily_{day}.md](daily_{day}.md) |")
        except (OSError, json.JSONDecodeError):
            rows.append(f"| {day} | - | - | - | - | - | [daily_{day}.md](daily_{day}.md) |")
    body = ["# 线索日报索引", "", "| 日期 | 条数 | A | B | C | D | 报告 |", "|---|---|---|---|---|---|---|", *rows, ""]
    (REPORTS / "index.md").write_text("\n".join(body), encoding="utf-8")
    return len(rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="目标日 YYYY-MM-DD，默认北京时间昨天")
    day = ap.parse_args().date or beijing_yesterday()
    datetime.strptime(day, "%Y-%m-%d")  # 校验格式

    src, snap = load_snapshot(day)
    prev_path = DATA / f"leads_merged_{(datetime.strptime(day, '%Y-%m-%d').date() - timedelta(days=1)).isoformat()}.json"
    prev = json.loads(prev_path.read_text(encoding="utf-8")) if prev_path.exists() else None

    REPORTS.mkdir(exist_ok=True)
    out = REPORTS / f"daily_{day}.md"
    out.write_text(build_report(day, snap, prev, src), encoding="utf-8")
    n = rebuild_index()

    cands = snap.get("candidates") or []
    t = collections.Counter(c.get("tier") for c in cands)
    print(json.dumps({
        "date": day, "file": str(out.relative_to(REPO)), "candidates": len(cands),
        "tiers": {k: t.get(k, 0) for k in ("A", "B", "C", "D")},
        "index_entries": n, "generated_at": snap.get("generated_at"),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
