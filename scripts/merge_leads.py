#!/usr/bin/env python3
"""把 data/leads/ 下所有轮次 JSON 合并成一份可交付数据集。"""
from __future__ import annotations

import glob
import json
import os
from collections import defaultdict
from datetime import datetime, timezone

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEADS = os.path.join(BASE, "data", "leads")
OUT_DIR = os.path.join(BASE, "data", "merged")


def main() -> int:
    files = sorted(glob.glob(os.path.join(LEADS, "2026-*.json")))
    merged = {}
    runs = []
    skipped = 0
    for path in files:
        try:
            d = json.load(open(path, encoding="utf-8"))
        except Exception:
            skipped += 1
            continue
        runs.append({
            "run_id": d.get("run_id"),
            "file": os.path.basename(path),
            "industry": (d.get("industry") or {}).get("name"),
            "keywords": d.get("keywords_used"),
            "city_variant": d.get("city_variant"),
            "generated_at": d.get("generated_at"),
            "stats": d.get("stats"),
        })
        for c in d.get("candidates", []):
            key = (c.get("username"), c.get("video_url"), c.get("comment") or "")
            item = merged.get(key)
            if item is None:
                item = dict(c)
                item["first_seen_run"] = d.get("run_id")
                item["last_seen_run"] = d.get("run_id")
                item["seen_runs"] = 1
                merged[key] = item
            else:
                item["seen_runs"] += 1
                if c.get("weighted_score", 0) > item.get("weighted_score", 0):
                    keep = {k: item[k] for k in ("first_seen_run", "seen_runs")}
                    item.update(c)
                    item.update(keep)
                item["last_seen_run"] = d.get("run_id")

    candidates = sorted(merged.values(), key=lambda x: (-x.get("weighted_score", 0), x.get("username") or ""))
    by_industry = defaultdict(int)
    by_tier = defaultdict(int)
    for c in candidates:
        by_industry[c.get("industry") or "未知"] += 1
        by_tier[c.get("tier") or "?"] += 1

    payload = {
        "schema_version": "1.0",
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(),
        "source": "bilibili.com（中国大陆）",
        "description": "13 个高端线下服务行业的 B 站决策者线索合并集；六维评分 0-100，A≥80 / B 65-79 / C 50-64 / D <50。",
        "totals": {
            "runs": len(runs),
            "candidates": len(candidates),
            "tier_a": by_tier.get("A", 0),
            "tier_b": by_tier.get("B", 0),
            "tier_c": by_tier.get("C", 0),
            "tier_d": by_tier.get("D", 0),
        },
        "by_industry": dict(sorted(by_industry.items(), key=lambda kv: -kv[1])),
        "by_tier": dict(sorted(by_tier.items())),
        "runs": runs,
        "candidates": candidates,
    }

    os.makedirs(OUT_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d")
    dated = os.path.join(OUT_DIR, f"leads_merged_{stamp}.json")
    latest = os.path.join(OUT_DIR, "leads_merged_latest.json")
    for out in (dated, latest):
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)

    # 摘要
    lines = [
        "# B站 13 行业决策者线索合并集",
        "",
        f"- 生成时间：{payload['generated_at']}",
        f"- 轮次：{len(runs)}，去重后线索：{len(candidates)}",
        f"- 分级：A {by_tier.get('A',0)} / B {by_tier.get('B',0)} / C {by_tier.get('C',0)} / D {by_tier.get('D',0)}",
        "",
        "| 行业 | 线索数 |",
        "|---|---|",
    ]
    for name, n in payload["by_industry"].items():
        lines.append(f"| {name} | {n} |")
    lines += ["", "## 得分前 10", "", "| 分数 | 级别 | 用户名 | 行业 | 视频/评论 |", "|---|---|---|---|---|"]
    for c in candidates[:10]:
        text = (c.get("comment") or c.get("video_title") or "").replace("\n", " ").replace("|", "/")[:60]
        lines.append(f"| {c.get('weighted_score')} | {c.get('tier')} | {c.get('username')} | {c.get('industry')} | {text} |")
    with open(os.path.join(OUT_DIR, "summary.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    print(json.dumps({"ok": True, "files": len(files), "skipped": skipped,
                      "candidates": len(candidates), "totals": payload["totals"],
                      "out": [dated, latest, os.path.join(OUT_DIR, "summary.md")]},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
