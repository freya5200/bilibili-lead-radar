#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成某一天的线索日报纯文本（.txt），并维护 reports/index.txt。

用法：
    python3 scripts/daily_report.py              # 默认取「北京时间昨天」
    python3 scripts/daily_report.py --date 2026-12-15

只读 data/leads_merged_<D>.json；缺文件时 exit 3，不编造数据。
输出：reports/daily_<D>.txt（UTF-8 纯文本，等宽对齐，无 markdown 语法）
"""
import argparse
import collections
import json
import sys
import unicodedata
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


def w(text: str) -> int:
    """显示宽度：中日韩全角字符按 2 列计。"""
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


def pad(text, width: int) -> str:
    text = str(text)
    return text + " " * max(0, width - w(text))


def clean(text, limit=0) -> str:
    s = "" if text is None else str(text)
    s = s.replace("\r", " ").replace("\n", " ").replace("\t", " ").strip()
    if limit and w(s) > limit:
        out, acc = [], 0
        for ch in s:
            acc += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
            if acc > limit - 1:
                break
            out.append(ch)
        s = "".join(out) + "…"
    return s


def rule(title: str = "") -> list:
    bar = "=" * 78
    return [title, bar, ""] if title else ["-" * 78]


def build_report(day: str, snap: dict, prev: dict | None, src: Path) -> str:
    cands = snap.get("candidates") or []
    tiers = collections.Counter(c.get("tier") for c in cands)
    industries = collections.Counter(c.get("industry") for c in cands)
    new = [c for c in cands if str(c.get("first_seen_run", "")).startswith(day)]

    lines = [f"线索日报 {day}", "=" * 78, ""]
    lines += [
        f"数据生成时间：{snap.get('generated_at', '未知')}（UTC）",
        f"累计线索：{len(cands)} 条（按 candidates 实算）",
        f"分级分布：A {tiers.get('A', 0)} / B {tiers.get('B', 0)} / C {tiers.get('C', 0)} / D {tiers.get('D', 0)}",
        f"覆盖行业：{len(industries)} 个｜采集轮次：{snap.get('totals', {}).get('runs', len(snap.get('runs') or []))}",
        f"数据文件：{src.relative_to(REPO).as_posix()}",
        "",
        "行业分布",
        "-" * 78,
    ]
    name_w = max([w(n or "未知") for n in industries] + [8])
    for name, n in industries.most_common():
        lines.append(f"{pad(name or '未知', name_w + 2)}{n}")

    b_list = [c for c in cands if c.get("tier") == "B"]
    lines += ["", f"B 级线索（{len(b_list)} 条）", "-" * 78]
    if b_list:
        for i, c in enumerate(b_list, 1):
            basis = c.get("comment") or c.get("video_title") or ""
            lines.append(f"{i}. {clean(c.get('username'), 40)}（{clean(c.get('industry'), 30)}）")
            lines.append(f"   依据：{clean(basis, 120)}")
            if c.get("contact_hint"):
                lines.append(f"   联系：{clean(c.get('contact_hint'), 60)}")
            if c.get("user_url"):
                lines.append(f"   主页：{c.get('user_url')}")
            if i != len(b_list):
                lines.append("")
    else:
        lines.append("本日无 B 级及以上线索。")

    lines += ["", f"当日新增（{len(new)} 条）", "-" * 78]
    if new:
        for c in new:
            basis = clean(c.get("comment") or c.get("video_title"), 60)
            lines.append(f"- {c.get('tier')} ｜ {clean(c.get('username'), 30)} ｜ {clean(c.get('industry'), 24)} ｜ {basis}")
    else:
        lines.append("- 无新增（本日采集均为已见线索的新增证据）。")

    lines += ["", "与前一日对比", "-" * 78]
    if prev:
        pc = prev.get("candidates") or []
        pt = collections.Counter(c.get("tier") for c in pc)
        lines.append(
            f"条数 {len(cands)} vs {len(pc)}（{len(cands) - len(pc):+d}）｜"
            f"B {tiers.get('B', 0)} vs {pt.get('B', 0)}｜C {tiers.get('C', 0)} vs {pt.get('C', 0)}"
        )
    else:
        lines.append("无前日快照，无法对比。")

    lines += ["-" * 78, "数据来自 B 站公开视频与评论，仅用于商业研究与线索筛选；联系前请自行核实身份。", ""]
    return "\n".join(lines)


def rebuild_index() -> int:
    rows = []
    for p in sorted(REPORTS.glob("daily_*.txt"), reverse=True):
        day = p.stem.removeprefix("daily_")
        try:
            snap = json.loads((DATA / f"leads_merged_{day}.json").read_text(encoding="utf-8"))
            cands = snap.get("candidates") or []
            t = collections.Counter(c.get("tier") for c in cands)
            rows.append(
                f"{pad(day, 13)}{pad(len(cands), 6)}{pad(t.get('A', 0), 3)}{pad(t.get('B', 0), 4)}"
                f"{pad(t.get('C', 0), 4)}{pad(t.get('D', 0), 4)}daily_{day}.txt"
            )
        except (OSError, json.JSONDecodeError):
            rows.append(f"{pad(day, 13)}{pad('-', 6)}{pad('-', 3)}{pad('-', 4)}{pad('-', 4)}{pad('-', 4)}daily_{day}.txt")
    header = f"{pad('日期', 13)}{pad('条数', 6)}{pad('A', 3)}{pad('B', 4)}{pad('C', 4)}{pad('D', 4)}文件"
    body = ["线索日报索引", "=" * 78, "", header, "-" * 78, *rows, ""]
    (REPORTS / "index.txt").write_text("\n".join(body), encoding="utf-8")
    legacy = REPORTS / "index.md"
    if legacy.exists():
        legacy.unlink()
    return len(rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="目标日 YYYY-MM-DD，默认北京时间昨天")
    day = ap.parse_args().date or beijing_yesterday()
    datetime.strptime(day, "%Y-%m-%d")  # 校验格式

    src, snap = load_snapshot(day)
    prev_day = (datetime.strptime(day, "%Y-%m-%d").date() - timedelta(days=1)).isoformat()
    prev_path = DATA / f"leads_merged_{prev_day}.json"
    prev = json.loads(prev_path.read_text(encoding="utf-8")) if prev_path.exists() else None

    REPORTS.mkdir(exist_ok=True)
    out = REPORTS / f"daily_{day}.txt"
    out.write_text(build_report(day, snap, prev, src), encoding="utf-8")
    n = rebuild_index()

    cands = snap.get("candidates") or []
    t = collections.Counter(c.get("tier") for c in cands)
    print(json.dumps({
        "date": day, "file": str(out.relative_to(REPO)), "bytes": out.stat().st_size, "lines": out.read_text(encoding="utf-8").count("\n") + 1,
        "candidates": len(cands), "tiers": {k: t.get(k, 0) for k in ("A", "B", "C", "D")},
        "index_entries": n, "generated_at": snap.get("generated_at"),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
