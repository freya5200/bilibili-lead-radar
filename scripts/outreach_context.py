#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓取某天合格线索（A/B）的视频详情与评论，落盘为触达文案的素材。

用法：
    python3 scripts/outreach_context.py [--date 2026-12-15] [--min-tier B]

输出：data/outreach/<D>_context.json
每条：username / tier / score / industry / video_url / bvid / video_title / video_desc /
      owner / stat / comments[] / 线索证据（candidate 原文）
"""
import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"
COOKIE_FILE = Path("/home/octo/.octopus/bots/bot/data/leads/.bili_cookies.txt")
BJ = timezone(timedelta(hours=8))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def beijing_yesterday() -> str:
    return (datetime.now(timezone.utc).astimezone(BJ).date() - timedelta(days=1)).isoformat()


def api(url: str, cookie: str):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Referer": "https://www.bilibili.com/", "Cookie": cookie,
    })
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())


def bvid_of(url: str) -> str | None:
    m = re.search(r"(BV[0-9A-Za-z]{10})", url or "")
    return m.group(1) if m else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=None)
    ap.add_argument("--min-tier", default="B", choices=["A", "B", "C"])
    args = ap.parse_args()
    day = args.date or beijing_yesterday()

    snap_path = DATA / f"leads_merged_{day}.json"
    if not snap_path.exists():
        print(f"ERROR: 缺少快照 {snap_path}", file=sys.stderr)
        return 3
    snap = json.loads(snap_path.read_text(encoding="utf-8"))
    keep = {"A", "B"} if args.min_tier == "B" else {"A"}
    leads = [c for c in snap.get("candidates") or [] if c.get("tier") in keep]

    cookie = COOKIE_FILE.read_text(encoding="utf-8").strip() if COOKIE_FILE.exists() else ""
    out = []
    for i, c in enumerate(leads, 1):
        bvid = bvid_of(c.get("video_url", ""))
        row = {
            "username": c.get("username"), "tier": c.get("tier"), "score": c.get("weighted_score"),
            "industry": c.get("industry"), "role": c.get("role"), "contact_hint": c.get("contact_hint"),
            "video_url": c.get("video_url"), "bvid": bvid,
            "video_title": c.get("video_title"), "comment": c.get("comment"),
            "user_url": c.get("user_url"), "reasons": c.get("reasons"),
        }
        if bvid:
            try:
                v = api(f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}", cookie)
                if v.get("code") == 0:
                    d = v["data"]
                    row["video_title"] = d.get("title") or row["video_title"]
                    row["video_desc"] = d.get("desc")
                    row["owner"] = (d.get("owner") or {}).get("name")
                    row["stat"] = {k: (d.get("stat") or {}).get(k) for k in ("view", "reply", "like")}
                    row["pubdate"] = datetime.fromtimestamp(d.get("pubdate", 0), BJ).strftime("%Y-%m-%d")
                    rep = api(f"https://api.bilibili.com/x/v2/reply?type=1&oid={d['aid']}&sort=2&ps=10&pn=1", cookie)
                    row["comments"] = [
                        {"user": (r.get("member") or {}).get("uname"), "text": (r.get("content") or {}).get("message"),
                         "likes": r.get("like"), "ctime": datetime.fromtimestamp(r.get("ctime", 0), BJ).strftime("%Y-%m-%d")}
                        for r in ((rep.get("data") or {}).get("replies") or [])[:10]
                    ]
                else:
                    row["error"] = f"view code {v.get('code')} {v.get('message')}"
            except Exception as exc:  # noqa: BLE001
                row["error"] = f"{type(exc).__name__}: {exc}"
            time.sleep(0.6)
        out.append(row)
        print(f"[{i}/{len(leads)}] {row['username']} {row['tier']} {(row.get('video_title') or '')[:30]} "
              f"comments={len(row.get('comments') or [])} err={row.get('error','')}", file=sys.stderr)

    dest = DATA / "outreach"
    dest.mkdir(exist_ok=True)
    p = dest / f"{day}_context.json"
    p.write_text(json.dumps({"date": day, "source": snap_path.name, "generated_at": datetime.now(timezone.utc).isoformat(),
                             "count": len(out), "leads": out}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"date": day, "file": str(p.relative_to(REPO)), "leads": len(out)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
