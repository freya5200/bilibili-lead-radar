#!/usr/bin/env python3
"""B站 13 行业决策者线索挖掘（每 25 分钟轮换行业与关键词）。

依赖：data/leads/config.json、data/leads/.bili_cookies.txt（浏览器导出的 B 站 cookie）。
输出：data/leads/<YYYY-MM-DD_HHMMSS>.json，并更新 data/leads/_state.json 与 index.json。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
import glob

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEADS = os.path.join(BASE, "data", "leads")
CONFIG = os.path.join(LEADS, "config.json")
STATE = os.path.join(LEADS, "_state.json")
INDEX = os.path.join(LEADS, "index.json")
COOKIE = os.path.join(LEADS, ".bili_cookies.txt")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

LEAD_RE = re.compile(
    r"微信|加我|微 ?信|vx|VX|V信|电话|手机号|联系|私信|开店|开业|选址|获客|拓客|引流|招生|"
    r"加盟|合作|咨询|请教|求教|怎么|如何|准备|打算|想开|正在|筹备|扩店|转店|缺客户|没有客户"
)
NEGATIVE_RE = re.compile(
    r"举报|被骗|诈骗|跳楼|纠纷|官司|律师|案件|判刑|探店|vlog|开箱|短剧|剧情|搞笑|段子|"
    r"烤全羊|聚餐|溃疡|口臭|牙龈|刷牙|牙膏|车祸|事故|探店|种牙 价格|"
    r"游戏|动森|换乘|综艺|动漫|动画|影视剪辑|吃播|二次元|崩坏|星穹|银狼|布洛妮娅|原神|手办|手游|实况|闪轨|"
    r"大众高尔夫|高尔夫R|高尔夫GTI|二手车|美巡|GTA|Minecraft|泰拉瑞亚"
)
TITLE_SIGNAL_RE = re.compile(
    r"开店|开业|开一|开家|如何开|创业|选址|获客|拓客|引流|经营|老板|主理人|校长|馆长|"
    r"加盟|成本|投资|运营|流量|招生|门店|筹备|扩店|转店|赚钱|盈利|亏损|避坑|起盘|0-1"
)
OWNER_RE = re.compile(r"我开|我的店|我们店|自己开|我是老板|作为老板|当老板|做老板|机构老板|店老板|馆老板|公司老板|创始人|合伙人|经营者")
CONTENT_RE = re.compile(r"如何|指南|攻略|揭秘|流程|方法论|干货|拆解|解读|教程|全攻略")
INTENT_OPEN_RE = re.compile(r"开店|开业|开一家|想开|准备开|打算开|计划开|选址|找店|筹备|扩店|转店|签了|已经租")
SELF_OWNER_RE = re.compile(r"我是.{0,8}(老板|店主|馆长|校长|主理人|合伙人|创始人)|我开|我的店|我们店|自己开|本人")
SERVICE_RE = re.compile(
    r"代运营|操盘|服务商|招商加盟|培训营|陪跑|咨询公司|营销策划|获客服务|系统服务商|软件|SaaS|课程|学院|学习社|"
    r"运营|获客|引流|营销|投流|私域|小红书|抖音|交流学习|线下交流|欢迎交流|官方加盟|加盟品牌|培训|商学院|总裁班|场馆系统|气膜|篷房|施工|工程|材料|设备"
)
MEDIA_RE = re.compile(r"APP|日报|新闻|电视台|官方|融媒体|资讯|财经|晚报|周刊|传媒|观察|发布")
BROKER_RE = re.compile(r"地产|商铺|中介|经纪人|招商|转让|出租|求租|选址顾问")
CONSUMER_RE = re.compile(
    r"缩毛孔|黑头|祛痘|护肤|面膜|艾灸|坐灸|拔罐|刮痧|痛经|减肥|瘦身|脱毛|纹眉|美甲|美睫|"
    r"烂脸|敏感肌|千万别|不能去|避雷|测评|种草|体验|探店|辞职|打工"
)


def now_local() -> datetime:
    return datetime.now().astimezone()


def fmt_date(ts) -> str | None:
    try:
        return datetime.fromtimestamp(int(ts), tz=timezone.utc).astimezone().strftime("%Y-%m-%d")
    except Exception:
        return None


def days_ago(date_str: str | None) -> int | None:
    if not date_str:
        return None
    try:
        d = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=now_local().tzinfo)
        return max(0, (now_local() - d).days)
    except Exception:
        return None


def load_json(path, default):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    return default


def save_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


class ApiError(RuntimeError):
    pass


def get_json(url: str) -> dict:
    cookie = ""
    if os.path.exists(COOKIE):
        cookie = open(COOKIE, encoding="utf-8").read().strip()
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Referer": "https://www.bilibili.com/",
        "Accept": "application/json, text/plain, */*",
        "Cookie": cookie,
    })
    last = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            code = data.get("code", 0)
            if code != 0:
                raise ApiError(f"bilibili code={code} msg={data.get('message')}")
            return data
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError, ApiError) as exc:
            last = exc
            time.sleep(1.2 * (attempt + 1))
    raise ApiError(str(last))


def search_videos(keyword: str, industry: dict, order: str = "totalrank", strict: bool = True) -> list[dict]:
    url = ("https://api.bilibili.com/x/web-interface/search/type?search_type=video"
           f"&keyword={urllib.parse.quote(keyword)}&page=1&order={order}")
    data = get_json(url)
    results = ((data.get("data") or {}).get("result")) or []
    inc = re.compile(industry["match"], re.I)
    exc = re.compile(industry["exclude"], re.I) if industry.get("exclude") else None
    out = []
    for x in results:
        title = re.sub(r"<[^>]+>", "", x.get("title") or "").replace("&amp;", "&").strip()
        title_core = re.sub(r"#\S+", "", title).strip()
        desc = re.sub(r"<[^>]+>", "", x.get("description") or "").strip()
        if not inc.search(title_core):
            continue
        if strict and exc and exc.search(title_core):
            continue
        if NEGATIVE_RE.search(title_core) or CONSUMER_RE.search(title_core):
            continue
        if strict and not TITLE_SIGNAL_RE.search(title_core):
            continue
        out.append({
            "bvid": x.get("bvid"),
            "aid": x.get("aid") or x.get("id"),
            "title": title,
            "author": x.get("author"),
            "mid": x.get("mid"),
            "pubdate": fmt_date(x.get("pubdate")),
            "play": x.get("play") or 0,
            "danmaku": x.get("video_review") or 0,
            "duration": re.sub(r"<[^>]+>", "", x.get("duration") or ""),
            "desc": desc[:200],
            "keyword": keyword,
        })
    return out


def fetch_comments(aid, limit=12) -> list[dict]:
    if not aid:
        return []
    url = (f"https://api.bilibili.com/x/v2/reply?type=1&oid={aid}"
           f"&sort=2&ps={limit}&pn=1")
    try:
        data = get_json(url)
    except ApiError:
        return []
    replies = (data.get("data") or {}).get("replies") or []
    out = []
    for c in replies[:limit]:
        member = c.get("member") or {}
        out.append({
            "user": member.get("uname") or "未知用户",
            "mid": member.get("mid"),
            "msg": (c.get("content") or {}).get("message", "").strip(),
            "like": c.get("like") or 0,
            "ctime": fmt_date(c.get("ctime")),
        })
    return out


def classify_author(author: str, title: str) -> tuple[str, int]:
    text = f"{author} {title}"
    if MEDIA_RE.search(author):
        return "media", 1
    if CONSUMER_RE.search(title):
        return "consumer", 1
    if BROKER_RE.search(text):
        return "broker", 1
    if OWNER_RE.search(title):
        return "owner_creator", 5
    if SERVICE_RE.search(text):
        return "service_provider", 1
    if CONTENT_RE.search(title):
        return "content_marketer", 2
    return "unknown_creator", 2


def score(role: str, text: str, industry: dict, video_date: str | None,
          comment_date: str | None, title: str, author: str) -> dict:
    reasons = {}
    a_kind, a_dp = classify_author(author, title)

    if role == "video_author":
        dp = a_dp
        reasons["decision_power"] = {
            "media": "媒体/机构账号，不是付费决策者",
            "consumer": "消费者/员工视角内容，不是付费决策者",
            "broker": "地产/商铺中介或招商方，是卖方而非付费方",
            "service_provider": "疑似运营/营销服务商，是卖方而非付费方",
            "owner_creator": "视频自述经营者身份，可能是老板",
            "content_marketer": "教学内容/营销号，多为服务方",
            "unknown_creator": "普通创作者，决策权待核实",
        }[a_kind]
    else:
        if a_kind == "service_provider" and re.search(r"加盟|招生|合作|团队", text):
            dp, reasons["decision_power"] = 2, "疑似招商/招生服务方"
        elif SELF_OWNER_RE.search(text):
            dp, reasons["decision_power"] = 5, "明示/强暗示为老板或创始人，可拍板"
        elif re.search(r"老板|店主|馆长|校长|主理人|创始人", text):
            dp, reasons["decision_power"] = 3, "提及经营者身份，但非本人自述"
        elif INTENT_OPEN_RE.search(text):
            dp, reasons["decision_power"] = 4, "明确正在筹备开店，属决策人"
        elif re.search(r"想开|打算|计划|考虑", text):
            dp, reasons["decision_power"] = 4, "有开店计划，倾向决策人"
        elif re.search(r"经营|成本|机构|门店", text):
            dp, reasons["decision_power"] = 3, "讨论经营话题，决策权不确定"
        else:
            dp, reasons["decision_power"] = 2, "未显示决策权"

    pc = 3
    pc_why = []
    if re.search(r"高端|旗舰|会所|俱乐部|马术|高尔夫|婚纱|奢|别墅|豪宅|高客单|高净值", text):
        pc += 1
        pc_why.append("高端/高客单信号")
    if re.search(r"连锁|多家|二店|三店|扩店|投资百万|千万|加盟", text):
        pc += 1
        pc_why.append("多店/投资规模信号")
    if re.search(r"县城|小镇|乡镇|摆摊|小店", text):
        pc -= 1
        pc_why.append("低预算/小体量")
    pc = max(1, min(5, pc))
    reasons["pay_capacity"] = "、".join(pc_why) or "无明确规模信息，按中性估计"

    if role == "video_author" and a_kind in ("media", "service_provider", "content_marketer", "broker", "consumer"):
        ur, reasons["urgency"] = 1, "内容为媒体/服务商选题，非自身需求"
    elif re.search(r"正在|筹备|马上|下个月|今年(要|开|租|扩|换)|明年(开|租)|已经租|签了|选址中|找店|转店|扩店|招不到|缺客户|没有客户|获客难|引流难|招生难|急需", text):
        ur, reasons["urgency"] = 5, "有明确、近期的开店/获客动作"
    elif re.search(r"想开|打算|准备|计划|考虑|咨询|求教|请教|怎么开|如何开|开店", text):
        ur, reasons["urgency"] = 4, "表达开店/经营意向，仍在了解阶段"
    elif re.search(r"经营|运营|成本|盈利|亏损|赚钱|流量", text):
        ur, reasons["urgency"] = 3, "关注经营与成本，需求存在但未到签约时点"
    else:
        ur, reasons["urgency"] = 2, "无明确需求信号"

    inc = re.compile(industry["match"], re.I)
    if inc.search(text):
        fit, reasons["industry_fit"] = 5, f"明确属于「{industry['name']}」"
    elif re.search(r"美业|教育|体育|健身|培训|门店|实体店|线下店", text):
        fit, reasons["industry_fit"] = 4, "邻近行业，可交叉销售"
    else:
        fit, reasons["industry_fit"] = 3, "行业归属不明确"

    if re.search(r"微信|加我|微 ?信|vx|VX|V信|电话|手机号|联系我|加一下|我的号|私信", text):
        reach, reasons["reachability"] = 5, "主动留联系方式/可立即触达"
    elif re.search(r"求教|请教|咨询|能加|怎么联系|方便的话", text):
        reach, reasons["reachability"] = 4, "主动求联系，接受沟通"
    elif role == "video_author":
        reach, reasons["reachability"] = 3, "UP 主可站内私信"
    else:
        reach, reasons["reachability"] = 2, "仅公开评论，触达需额外动作"

    d = days_ago(comment_date if role == "commenter" else video_date)
    if d is None:
        fresh, reasons["freshness"] = 2, "日期未知"
    elif d <= 30:
        fresh, reasons["freshness"] = 5, f"{d} 天内，信号新鲜"
    elif d <= 90:
        fresh, reasons["freshness"] = 4, f"{d} 天前"
    elif d <= 180:
        fresh, reasons["freshness"] = 3, f"{d} 天前"
    elif d <= 365:
        fresh, reasons["freshness"] = 2, f"{d} 天前，偏旧"
    else:
        fresh, reasons["freshness"] = 1, f"{d} 天前，过时"

    return {
        "scores": {
            "decision_power": dp,
            "pay_capacity": pc,
            "urgency": ur,
            "industry_fit": fit,
            "reachability": reach,
            "freshness": fresh,
        },
        "reasons": reasons,
        "author_kind": a_kind,
    }


def weighted(scores: dict, weights: dict) -> int:
    return round(sum(scores[k] * weights[k] for k in weights) / 5 * 100)


def tier_of(total: int, tiers: dict) -> str:
    if total >= tiers["A"]:
        return "A"
    if total >= tiers["B"]:
        return "B"
    if total >= tiers["C"]:
        return "C"
    return "D"


def final_tier(total: int, scores: dict, tiers: dict) -> str:
    tier = tier_of(total, tiers)
    # 一年以上的旧信号不评为 A：A 代表现在就可能付费
    if scores["freshness"] <= 1 and tier == "A":
        return "B"
    return tier


def contact_hint(text: str) -> str | None:
    m = re.search(r"(?<!\d)(1[3-9]\d{9})(?!\d)", text)
    if m:
        return m.group(1)
    if re.search(r"微信|微 ?信|vx|VX|v信|V信|QQ|qq|电话|手机号|加我|我的号", text):
        m = re.search(r"(?:微信|微 ?信|vx|VX|v信|V信|QQ|qq|电话|手机号|加我|我的号)[^\n]{0,20}?([A-Za-z0-9][A-Za-z0-9_\-]{4,19})", text)
        if m:
            return m.group(1)
    return None


def build_candidates(videos: list[dict], industry: dict, weights: dict, tiers: dict,
                     comments_limit: int) -> tuple[list[dict], int]:
    candidates = []
    comments_scanned = 0
    for v in videos:
        up_text = f"{v['title']} {v['desc']}"
        s = score("video_author", up_text, industry, v["pubdate"], None, v["title"], v["author"])
        total = weighted(s["scores"], weights)
        candidates.append({
            "username": v["author"],
            "user_url": f"https://space.bilibili.com/{v['mid']}" if v.get("mid") else None,
            "role": "video_author",
            "author_kind": s["author_kind"],
            "video_url": f"https://www.bilibili.com/video/{v['bvid']}",
            "video_title": v["title"],
            "video_published_at": v["pubdate"],
            "comment": None,
            "comment_published_at": None,
            "comment_likes": None,
            "contact_hint": contact_hint(up_text),
            "industry": industry["name"],
            "keyword": v["keyword"],
            "scores": s["scores"],
            "reasons": s["reasons"],
            "weighted_score": total,
            "tier": final_tier(total, s["scores"], tiers),
        })
        comments = fetch_comments(v.get("aid"), comments_limit)
        comments_scanned += len(comments)
        for c in comments:
            if not c["msg"]:
                continue
            if not LEAD_RE.search(c["msg"]) and c["like"] < 3:
                continue
            s = score("commenter", c["msg"], industry, v["pubdate"], c["ctime"], v["title"], v["author"])
            total = weighted(s["scores"], weights)
            candidates.append({
                "username": c["user"],
                "user_url": f"https://space.bilibili.com/{c['mid']}" if c.get("mid") else None,
                "role": "commenter",
                "author_kind": "commenter",
                "video_url": f"https://www.bilibili.com/video/{v['bvid']}",
                "video_title": v["title"],
                "video_published_at": v["pubdate"],
                "comment": c["msg"],
                "comment_published_at": c["ctime"],
                "comment_likes": c["like"],
                "contact_hint": contact_hint(c["msg"]),
                "industry": industry["name"],
                "keyword": v["keyword"],
                "scores": s["scores"],
                "reasons": s["reasons"],
                "weighted_score": total,
                "tier": final_tier(total, s["scores"], tiers),
            })
        time.sleep(0.35)
    best = {}
    for c in candidates:
        key = (c["role"], c["user_url"] or c["username"])
        if key not in best or c["weighted_score"] > best[key]["weighted_score"]:
            best[key] = c
    out = sorted(best.values(), key=lambda x: (-x["weighted_score"], x["role"] != "commenter"))
    return out, comments_scanned


def rank_videos(videos: list[dict]) -> list[dict]:
    def rel(v):
        t = re.sub(r"#\S+", "", v["title"])
        core = len(re.findall(r"开店|开业|开一家|开家|如何开|创业|选址|获客|拓客|成本|投资|起盘|招生", t))
        side = len(re.findall(r"经营|运营|老板|主理人|校长|馆长|加盟|门店", t))
        interaction = (v.get("danmaku") or 0) * 20 + (v.get("play") or 0)
        return (core * 3 + side, interaction)
    return sorted(videos, key=rel, reverse=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--industry", help="行业 code 或序号（1-13），默认按状态轮换")
    ap.add_argument("--keywords", help="自定义关键词，用 | 分隔（覆盖轮换）")
    ap.add_argument("--videos", type=int, default=8, help="保留的视频数上限")
    ap.add_argument("--comments", type=int, default=12, help="每个视频抓取的评论上限")
    ap.add_argument("--recent-days", type=int, default=0, help="只保留最近 N 天发布的视频（0=不限）")
    ap.add_argument("--fallback-days", type=int, default=0, help="近期视频不足 2 条时放宽到 N 天")
    ap.add_argument("--dry-run", action="store_true", help="只打印摘要，不写文件/不更新状态")
    ap.add_argument("--verbose", action="store_true", help="dry-run 时打印全部候选")
    args = ap.parse_args()

    cfg = load_json(CONFIG, None)
    if not cfg:
        print("缺少 config.json", file=sys.stderr)
        return 1
    state = load_json(STATE, {"next_industry_index": 0, "keyword_cursor": {}, "run_counter": 0})
    industries = cfg["industries"]

    if args.industry:
        found = None
        for i, ind in enumerate(industries):
            if args.industry == ind["code"] or args.industry == str(i + 1):
                found = i
                break
        if found is None:
            print(f"未知行业: {args.industry}", file=sys.stderr)
            return 1
        idx = found
    else:
        idx = state.get("next_industry_index", 0) % len(industries)

    industry = industries[idx]
    city = None
    if args.keywords:
        keywords = [k.strip() for k in args.keywords.split("|") if k.strip()]
    else:
        bank = industry["keywords"]
        cursor = state.get("keyword_cursor", {}).get(industry["code"], 0) % len(bank)
        keywords = [bank[(cursor + i) % len(bank)] for i in range(3)]
        cities = cfg.get("cities") or []
        if cities:
            city = cities[state.get("run_counter", 0) % len(cities)]
            keywords[1] = f"{keywords[1]} {city}"

    videos_all = []
    orders = ["pubdate", "pubdate", "pubdate"] if args.recent_days > 0 else ["totalrank", "pubdate", "click"]

    base = state.get("run_counter", 0)
    search_orders = []
    for i, kw in enumerate(keywords):
        order = orders[(base + i) % len(orders)]
        search_orders.append(order)
        try:
            videos_all.extend(search_videos(kw, industry, order))
        except ApiError as exc:
            msg = str(exc)
            hint = ""
            if any(code in msg for code in ("-352", "-412", "-401", "412")):
                hint = "（cookie 可能失效：用浏览器打开 bilibili.com 后重新导出 cookie 到 data/leads/.bili_cookies.txt）"
            print(f"搜索失败 {kw}: {msg}{hint}", file=sys.stderr)
        time.sleep(0.5)

    uniq = {}
    for v in videos_all:
        if v.get("bvid"):
            uniq.setdefault(v["bvid"], v)

    # 冷门行业兜底：严格过滤后不足 3 条时，放宽标题信号/行业排除再扫一遍
    if len(uniq) < 3:
        for kw in keywords:
            try:
                for v in search_videos(kw, industry, "totalrank", strict=False):
                    uniq.setdefault(v["bvid"], v)
            except ApiError:
                pass
            time.sleep(0.3)

    pool = rank_videos(list(uniq.values()))

    def within_days(items, days):
        cutoff = now_local() - timedelta(days=days)
        out = []
        for v in items:
            try:
                d = datetime.strptime(v.get("pubdate") or "", "%Y-%m-%d").replace(tzinfo=now_local().tzinfo)
                if d >= cutoff:
                    out.append(v)
            except Exception:
                pass
        return out

    days_used = args.recent_days
    videos = within_days(pool, args.recent_days) if args.recent_days > 0 else pool
    if args.recent_days > 0 and len(videos) < 2 and args.fallback_days > args.recent_days:
        videos = within_days(pool, args.fallback_days)
        days_used = args.fallback_days
    videos = videos[: args.videos]

    if not videos:
        print("没有找到符合条件的视频；检查关键词/行业过滤。", file=sys.stderr)
        return 2

    candidates, comments_scanned = build_candidates(videos, industry, cfg["scoring"]["weights"],
                                                    cfg["scoring"]["tiers"], args.comments)

    # 跨轮去重：同一用户名+视频+评论已在历史文件出现过的，不重复计入
    seen = set()
    for path in glob.glob(os.path.join(LEADS, "2026-*.json")):
        try:
            prev = json.load(open(path, encoding="utf-8"))
        except Exception:
            continue
        for c in prev.get("candidates", []):
            seen.add((c.get("username"), c.get("video_url"), c.get("comment") or ""))
    fresh = []
    dup = 0
    for c in candidates:
        key = (c.get("username"), c.get("video_url"), c.get("comment") or "")
        if key in seen:
            dup += 1
            continue
        fresh.append(c)
    candidates = fresh

    run_local = now_local()
    run_id = run_local.strftime("%Y-%m-%d_%H%M%S")

    payload = {
        "schema_version": "1.0",
        "run_id": run_id,
        "generated_at": run_local.isoformat(),
        "source": "bilibili.com（中国大陆）",
        "industry": {"code": industry["code"], "name": industry["name"],
                     "tier": industry.get("tier"), "license": industry.get("license")},
        "keywords_used": keywords,
        "city_variant": city,
        "recent_days": args.recent_days,
        "days_used": days_used,
        "search_orders": search_orders,
        "scoring": cfg["scoring"],
        "stats": {
            "videos_scanned": len(videos_all),
            "videos_kept": len(videos),
            "comments_scanned": comments_scanned,
            "candidates": len(candidates),
            "tier_a": sum(1 for c in candidates if c["tier"] == "A"),
            "tier_b": sum(1 for c in candidates if c["tier"] == "B"),
            "duplicates_removed": dup,
        },
        "candidates": candidates,
    }

    if args.dry_run:
        show = candidates if args.verbose else candidates[:10]
        print(json.dumps({
            "industry": industry["name"],
            "keywords": keywords,
            "videos": [{"bvid": v["bvid"], "title": v["title"][:50], "author": v["author"],
                        "play": v["play"]} for v in videos],
            "stats": payload["stats"],
            "candidates": [{"username": c["username"], "role": c["role"], "score": c["weighted_score"],
                            "tier": c["tier"], "comment": (c["comment"] or "")[:60],
                            "reasons": c["reasons"]} for c in show],
        }, ensure_ascii=False, indent=2))
        return 0

    out_path = os.path.join(LEADS, f"{run_id}.json")
    save_json(out_path, payload)

    index = load_json(INDEX, {"runs": []})
    index["runs"].append({
        "run_id": run_id,
        "file": os.path.basename(out_path),
        "industry": industry["name"],
        "keywords": keywords,
        "created_at": payload["generated_at"],
        "stats": payload["stats"],
        "top_score": max((c["weighted_score"] for c in candidates), default=0),
    })
    index["runs"] = index["runs"][-500:]
    save_json(INDEX, index)

    state["run_counter"] = state.get("run_counter", 0) + 1
    state["next_industry_index"] = (idx + 1) % len(industries)
    bank = industry["keywords"]
    cursor = state.setdefault("keyword_cursor", {}).get(industry["code"], 0)
    if not args.keywords:
        state["keyword_cursor"][industry["code"]] = (cursor + 3) % len(bank)
    state["last_run_at"] = payload["generated_at"]
    state["last_file"] = os.path.basename(out_path)
    save_json(STATE, state)

    print(json.dumps({
        "ok": True,
        "file": out_path,
        "industry": industry["name"],
        "keywords": keywords,
        "stats": payload["stats"],
        "top": [{"username": c["username"], "role": c["role"], "score": c["weighted_score"],
                 "tier": c["tier"]} for c in candidates[:5]],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
