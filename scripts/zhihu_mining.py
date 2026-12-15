#!/usr/bin/env python3
"""知乎 13 行业决策者线索挖掘（官方 zhihu-cli search zhihu）。

只保留最近 N 天（默认 14 天）发布的知乎回答/文章，六维打分后输出带原文链接的 JSON。

输出结构（与 B 站同源，便于合并）：
  data/zhihu/<YYYYMMDD>/<YYYYMMDD>_<HHMMSS>.json   单次运行（文件名=时间戳）
  data/zhihu/latest.json                            近 N 天合并去重快照（含全部链接）
  data/zhihu/summary.md                             按行业统计 + Top 线索
  data/zhihu/index.json                             运行索引

用法：
  python3 scripts/zhihu_mining.py                                  # 13 行业全跑
  python3 scripts/zhihu_mining.py --industries pulati,yujia        # 只跑两批品类
  python3 scripts/zhihu_mining.py --recent-days 14 --count 10
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from typing import Any

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_ROOT = os.path.join(BASE, "data", "zhihu")
CITIES = ["北京", "上海", "深圳", "广州", "杭州", "成都", "南京", "武汉", "苏州", "重庆", "西安", "长沙"]

CST = timezone(timedelta(hours=8))

# ---------------------------------------------------------------- 行业配置

INDUSTRIES: list[dict[str, Any]] = [
    {"code": "yimei", "name": "医美（轻医美）", "tier": "一档 300",
     "match": r"医美|轻医美|皮肤科|光电|热玛吉|超声炮|注射|玻尿酸|水光|抗衰|医疗美容|诊所",
     "keywords": ["医美 诊所 开店", "轻医美 创业 选址", "医美 门店 获客", "医美 加盟 避坑",
                  "医美 诊所 招合伙人",
                  "医美 机构 装修 设备采购",
                  "医美 诊所 资质 办理",
                  "轻医美 门店 转让 接手"]},
    {"code": "kouqiang", "name": "口腔（牙科）", "tier": "二档 600",
     "match": r"口腔|牙科|种牙|种植牙|正畸|牙齿|齿科",
     "keywords": ["牙科 诊所 开店", "口腔 诊所 选址", "口腔 获客", "口腔 加盟",
                  "牙科 诊所 招医生 合伙人",
                  "口腔 门诊 装修 设备",
                  "口腔 诊所 医疗机构许可证",
                  "牙科 诊所 转让 接手"]},
    {"code": "meirong", "name": "美容院（皮肤管理）", "tier": "二档 600",
     "match": r"美容院|皮肤管理|美业|美肤|生活美容",
     "keywords": ["美容院 开店", "皮肤管理 工作室 创业", "美业 获客", "美容院 转让 经营",
                  "美容院 招店长 美容师",
                  "皮肤管理 店 装修 预算",
                  "美容院 卫生许可 办证",
                  "美业 门店 转让 接手"]},
    {"code": "pulati", "name": "普拉提", "tier": "二档 600",
     "match": r"普拉提|pilates|核心床",
     "keywords": ["普拉提 工作室 开店", "普拉提 馆 选址", "普拉提 获客", "普拉提 扩店",
                  "普拉提 馆 招教练",
                  "普拉提 工作室 装修 设备",
                  "普拉提 教练 自己开店",
                  "普拉提 馆 转让 接手"]},
    {"code": "yujia", "name": "高端瑜伽", "tier": "三档 1000",
     "match": r"瑜伽|艾扬格|阿汤|瑜伽馆",
     "keywords": ["高端瑜伽 馆 开店", "瑜伽馆 选址", "瑜伽馆 获客", "瑜伽馆 经营 亏损",
                  "瑜伽馆 招老师 店长",
                  "瑜伽馆 装修 预算",
                  "瑜伽 老师 自己开馆",
                  "瑜伽馆 转让 接手"]},
    {"code": "wangqiu", "name": "网球", "tier": "一档 300",
     "match": r"网球|网球场|青少年网球|网球培训",
     "keywords": ["网球场 投资 开店", "网球 俱乐部 选址", "网球 培训 招生", "网球 场地 经营",
                  "网球 俱乐部 招教练",
                  "网球场 建设 造价",
                  "网球 培训 机构 办证",
                  "网球 场馆 转让"]},
    {"code": "gaoerfu", "name": "高尔夫", "tier": "三档 1000",
     "match": r"高尔夫|练习场|室内高尔夫|高球",
     "keywords": ["高尔夫 练习场 投资", "室内高尔夫 开店", "高尔夫 学院 招生", "高尔夫 俱乐部 选址",
                  "高尔夫 学院 招教练",
                  "室内高尔夫 设备 投资",
                  "高尔夫 练习场 转让",
                  "高尔夫 会籍 经营"]},
    {"code": "mashu", "name": "马术俱乐部", "tier": "四档 2000",
     "match": r"马术|马场|俱乐部骑马|骑马",
     "keywords": ["马术 俱乐部 投资", "马场 选址 土地", "马术 招生", "马术 俱乐部 经营",
                  "马术 俱乐部 招教练 马工",
                  "马场 建设 成本",
                  "马术 俱乐部 转让",
                  "马术 培训 土地 办证"]},
    {"code": "shaoer_yishu", "name": "少儿艺术·音乐", "tier": "二档 600",
     "match": r"少儿艺术|美术培训|音乐培训|钢琴|舞蹈培训|艺培|办学许可",
     "keywords": ["少儿艺术 培训 开店", "艺培 机构 选址", "艺培 招生", "艺术培训 办学许可",
                  "艺术培训 招老师 校长",
                  "艺培 机构 装修 预算",
                  "艺术培训 办学许可 办理",
                  "艺培 机构 转让 接手"]},
    {"code": "shaoer_stem", "name": "少儿 STEM·英语", "tier": "二档 600",
     "match": r"少儿编程|STEM|机器人编程|少儿英语|科学教育",
     "keywords": ["少儿编程 机构 开店", "少儿英语 机构 选址", "STEM 招生", "教培 机构 经营",
                  "少儿编程 招老师 校长",
                  "教培 机构 装修 预算",
                  "少儿英语 办学许可",
                  "编程 机构 转让 接手"]},
    {"code": "jianshen", "name": "健身私教", "tier": "一档 300",
     "match": r"健身私教|私教工作室|健身工作室|健身教练",
     "keywords": ["健身 工作室 开店", "私教 工作室 选址", "健身 获客", "健身 教练 创业",
                  "健身房 招教练 店长",
                  "健身工作室 器械 采购",
                  "私教 工作室 转让",
                  "健身 教练 合伙 开店"]},
    {"code": "sheying", "name": "摄影·婚纱", "tier": "三档 1000",
     "match": r"摄影|婚纱|写真|影楼|摄影工作室",
     "keywords": ["摄影工作室 开店", "婚纱 影楼 选址", "婚纱 摄影 获客", "影楼 经营",
                  "摄影工作室 招摄影师",
                  "婚纱 影楼 装修 预算",
                  "摄影工作室 转让",
                  "影楼 设备 采购"]},
    {"code": "chongwu", "name": "高端宠物", "tier": "—",
     "match": r"宠物|猫舍|犬舍|宠物店|宠物医院|宠物美容",
     "keywords": ["高端宠物 店 开店", "宠物医院 选址", "宠物 店 获客", "宠物 门店 经营",
                  "宠物店 招美容师",
                  "宠物医院 装修 设备",
                  "宠物店 转让 接手",
                  "宠物 门店 办证"]},
]

BY_CODE = {i["code"]: i for i in INDUSTRIES}

WEIGHTS = {"decision_power": 0.30, "urgency": 0.25, "pay_capacity": 0.15,
           "industry_fit": 0.10, "reachability": 0.10, "freshness": 0.10}
TIERS = {"A": 80, "B": 65, "C": 50}

# ---------------------------------------------------------------- 文本判据

LEAD_RE = re.compile(
    r"微信|加我|微 ?信|vx|VX|V信|电话|手机号|联系|私信|开店|开业|选址|获客|拓客|引流|招生|"
    r"加盟|合作|咨询|请教|求教|怎么|如何|准备|打算|想开|正在|筹备|扩店|转店|缺客户|没有客户"
)
SELF_OWNER_RE = re.compile(
    r"我是.{0,10}(老板|店主|馆长|校长|主理人|合伙人|创始人)|我开|我的店|我们店|自己开|本人经营|我经营"
)
OWNER_RE = re.compile(r"老板|店主|馆长|校长|主理人|创始人|经营者|合伙人")
INTENT_OPEN_RE = re.compile(r"开店|开业|开一家|想开|准备开|打算开|计划开|选址|找店|筹备|扩店|转店|已经租|签了")
URGENT_RE = re.compile(
    r"正在|筹备|马上|下个月|今年(要|开|租|扩|换)|明年(开|租)|已经租|签了|选址中|找店|转店|扩店|"
    r"招不到|缺客户|没有客户|获客难|引流难|招生难|急需|亏损|转让"
)
SERVICE_RE = re.compile(
    r"代运营|操盘|服务商|招商加盟|培训营|陪跑|咨询公司|营销策划|获客服务|系统服务商|SaaS|"
    r"课程|学院|学习社|商学院|总裁班|投流|私域|小红书|抖音|欢迎交流|私信交流"
)
MEDIA_RE = re.compile(r"日报|新闻|电视台|官方|融媒体|资讯|财经|晚报|周刊|传媒|观察|研究|发布|知乎日报")
BROKER_RE = re.compile(r"地产|商铺|中介|经纪人|招商|转让|出租|求租|选址顾问")
# 内容营销/服务商/招商噪音：标题命中直接判非线索
NOISE_RE = re.compile(
    r"运营商|代运营|广告投放|投流|招商加盟|加盟招商|推荐榜|预约系统|订场系统|收银系统|"
    r"装修公司|装饰工程|装修报价|招商率|打卡地|网红|干货|攻略|指南|全拆解|"
    r"培训营|陪跑|课程|商学院|测评|探店|哪个好|怎么选|值得去"
)
CONSUMER_RE = re.compile(
    r"避雷|踩坑|测评|种草|体验|探店|消费者|顾客|求推荐|哪家好|多少钱|被骗|投诉|烂脸|后悔|值不值"
)


def resolve_cli() -> str:
    env = os.environ.get("ZHIHU_CLI")
    if env and os.path.exists(env):
        return env
    home = os.path.expanduser("~")
    for p in (os.path.join(home, ".local/share/zhihu-cli/current/zhihu-cli"),
              os.path.join(home, ".config/zhihu-cli/zhihu-cli")):
        if os.path.exists(p):
            return p
    found = shutil.which("zhihu-cli")
    if found:
        return found
    raise SystemExit("找不到 zhihu-cli：先按 zhihu Skill 的 scripts/setup.sh 安装并登录")


def search(cli: str, query: str, count: int, timeout: str = "120s", retries: int = 4) -> dict:
    """调知乎搜索；遇到限流（Code 30001 等）按退避重试。"""
    cmd = [cli, "search", "zhihu", "--query", query, "--count", str(count), "--timeout", timeout]
    last: dict = {}
    for attempt in range(retries):
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=180).stdout
            resp = json.loads(out)
        except Exception as exc:  # noqa: BLE001
            resp = {"Code": -1, "Message": str(exc), "Data": None}
        if resp.get("Code") == 0:
            return resp
        last = resp
        time.sleep(1.5 * (attempt + 1))  # 1.5s / 3s / 4.5s 退避
    return last


def clean_url(url: str) -> str:
    if not url:
        return ""
    p = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, "", ""))


def ts_to_day(ts) -> str | None:
    try:
        return datetime.fromtimestamp(int(ts), tz=CST).strftime("%Y-%m-%d")
    except Exception:  # noqa: BLE001
        return None


def days_between(day: str | None, now: datetime) -> int | None:
    if not day:
        return None
    try:
        d = datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=CST)
    except Exception:  # noqa: BLE001
        return None
    return max(0, (now - d).days)


def contact_hint(text: str) -> str | None:
    m = re.search(r"(?<!\d)(1[3-9]\d{9})(?!\d)", text)
    if m:
        return m.group(1)
    if re.search(r"微信|微 ?信|vx|VX|v信|V信|QQ|qq|电话|手机号|加我|我的号", text):
        m = re.search(r"(?:微信|微 ?信|vx|VX|v信|V信|QQ|qq|电话|手机号|加我|我的号)"
                      r"[^\n]{0,20}?([A-Za-z0-9][A-Za-z0-9_\-]{4,19})", text)
        if m:
            return m.group(1)
    return None


def classify_author(author: str, headline: str, title: str) -> tuple[str, int]:
    sig = f"{author} {headline} {title}"
    if MEDIA_RE.search(sig):
        return "media", 1
    if BROKER_RE.search(sig):
        return "broker", 1
    if SERVICE_RE.search(sig):
        return "service_provider", 2
    if CONSUMER_RE.search(sig):
        return "consumer", 2
    if OWNER_RE.search(sig) or INTENT_OPEN_RE.search(sig):
        return "owner_creator", 4
    return "unknown_creator", 3


def score(text: str, title: str, author: str, headline: str,
          industry: dict, age_days: int | None) -> dict:
    reasons: dict[str, str] = {}
    a_kind, a_dp = classify_author(author, headline, title)

    if NOISE_RE.search(title):
        a_kind = "service_provider"
        dp, reasons["decision_power"] = 1, "标题是内容营销/服务商/招商类，不是开店决策者"
    elif a_kind == "media":
        dp, reasons["decision_power"] = 1, "媒体/资讯号，不是付费决策者"
    elif a_kind == "broker":
        dp, reasons["decision_power"] = 1, "地产/商铺中介或招商方，是卖方"
    elif a_kind == "service_provider":
        dp, reasons["decision_power"] = 2, "疑似代运营/营销服务商，是卖方"
    elif SELF_OWNER_RE.search(text):
        dp, reasons["decision_power"] = 5, "明示/强暗示为老板或创始人，可拍板"
    elif OWNER_RE.search(text):
        dp, reasons["decision_power"] = 3, "提及经营者身份，但非本人自述"
    elif INTENT_OPEN_RE.search(text):
        dp, reasons["decision_power"] = 4, "明确正在筹备开店，属决策人"
    elif re.search(r"想开|打算|计划|考虑", text):
        dp, reasons["decision_power"] = 4, "有开店计划，倾向决策人"
    elif re.search(r"经营|成本|机构|门店|生意", text):
        dp, reasons["decision_power"] = 3, "讨论经营话题，决策权不确定"
    else:
        dp, reasons["decision_power"] = a_dp, "未显示决策权"

    pc, why = 3, []
    if re.search(r"高端|旗舰|会所|俱乐部|马术|高尔夫|婚纱|奢|别墅|豪宅|高客单|高净值", text):
        pc += 1
        why.append("高端/高客单信号")
    if re.search(r"连锁|多家|二店|三店|扩店|投资百万|千万|加盟", text):
        pc += 1
        why.append("多店/投资规模信号")
    if re.search(r"县城|小镇|乡镇|摆摊|小店|几万块", text):
        pc -= 1
        why.append("低预算/小体量")
    pc = max(1, min(5, pc))
    reasons["pay_capacity"] = "、".join(why) or "无明确规模信息，按中性估计"

    if a_kind in ("media", "service_provider", "broker"):
        ur, reasons["urgency"] = 1, "内容为媒体/服务商选题，非自身需求"
        if NOISE_RE.search(title):
            reasons["urgency"] = "运营/招商/营销内容，无真实开店需求"
    elif URGENT_RE.search(text):
        ur, reasons["urgency"] = 5, "有明确、近期的开店/获客动作"
    elif re.search(r"想开|打算|准备|计划|考虑|咨询|求教|请教|怎么开|如何开|开店", text):
        ur, reasons["urgency"] = 4, "表达开店/经营意向，仍在了解阶段"
    elif re.search(r"经营|运营|成本|盈利|亏损|赚钱|流量", text):
        ur, reasons["urgency"] = 3, "关注经营与成本，需求存在但未到签约时点"
    else:
        ur, reasons["urgency"] = 2, "无明确需求信号"

    if re.search(industry["match"], text, re.I):
        fit, reasons["industry_fit"] = 5, f"明确属于「{industry['name']}」"
    elif re.search(r"美业|教育|体育|健身|培训|门店|实体店|线下店", text):
        fit, reasons["industry_fit"] = 4, "邻近行业，可交叉销售"
    else:
        fit, reasons["industry_fit"] = 3, "行业归属不明确"

    if re.search(r"微信|加我|微 ?信|vx|VX|V信|电话|手机号|联系我|加一下|我的号|私信", text):
        reach, reasons["reachability"] = 5, "主动留联系方式/可立即触达"
    elif re.search(r"求教|请教|咨询|能加|怎么联系|方便的话", text):
        reach, reasons["reachability"] = 4, "主动求联系，接受沟通"
    else:
        reach, reasons["reachability"] = 3, "可在知乎站内私信/评论触达"

    if age_days is None:
        fresh, reasons["freshness"] = 2, "日期未知"
    elif age_days <= 14:
        fresh, reasons["freshness"] = 5, f"{age_days} 天内，信号新鲜"
    elif age_days <= 30:
        fresh, reasons["freshness"] = 4, f"{age_days} 天前"
    elif age_days <= 60:
        fresh, reasons["freshness"] = 3, f"{age_days} 天前"
    elif age_days <= 90:
        fresh, reasons["freshness"] = 2, f"{age_days} 天前，偏旧"
    else:
        fresh, reasons["freshness"] = 1, f"{age_days} 天前，过时"

    return {
        "scores": {"decision_power": dp, "pay_capacity": pc, "urgency": ur,
                   "industry_fit": fit, "reachability": reach, "freshness": fresh},
        "reasons": reasons,
        "author_kind": a_kind,
    }


def weighted(scores: dict) -> int:
    return round(sum(scores[k] * WEIGHTS[k] for k in WEIGHTS) / 5 * 100)


def tier_of(total: int, scores: dict) -> str:
    tier = "A" if total >= TIERS["A"] else "B" if total >= TIERS["B"] else "C" if total >= TIERS["C"] else "D"
    if scores["freshness"] <= 2 and tier == "A":
        return "B"
    return tier


def build_candidate(item: dict, industry: dict, keyword: str, now: datetime,
                    run_id: str) -> dict | None:
    title = (item.get("Title") or "").strip()
    body = (item.get("ContentText") or "").strip()
    text = f"{title} {body}"
    if not title and not body:
        return None
    published = ts_to_day(item.get("CreateTime"))
    updated = ts_to_day(item.get("EditTime"))
    age = days_between(updated or published, now)
    s = score(text, title, item.get("AuthorName") or "", item.get("Headline") or "", industry, age)
    total = weighted(s["scores"])
    sig = item.get("AuthorSignature") or ""
    excerpt = re.sub(r"\s+", " ", body)[:180]
    return {
        "username": item.get("AuthorName") or "",
        "user_url": f"https://www.zhihu.com/people/{sig}" if sig else None,
        "author_headline": item.get("Headline") or "",
        "author_badge": item.get("AuthorBadgeText") or "",
        "role": "content_author",
        "author_kind": s["author_kind"],
        "content_type": item.get("ContentType") or "",
        "content_id": str(item.get("ContentID") or ""),
        "content_title": title,
        "content_url": clean_url(item.get("Url") or ""),
        "content_excerpt": excerpt,
        "content_published_at": published,
        "content_updated_at": updated,
        "age_days": age,
        "votes": item.get("VoteUpCount"),
        "comments": item.get("CommentCount"),
        "authority_level": item.get("AuthorityLevel") or "",
        "contact_hint": contact_hint(text),
        "industry": industry["name"],
        "industry_code": industry["code"],
        "keyword": keyword,
        "scores": s["scores"],
        "reasons": s["reasons"],
        "weighted_score": total,
        "tier": tier_of(total, s["scores"]),
        "first_seen_run": run_id,
        "last_seen_run": run_id,
    }


def build_queries(keywords: list[str], with_cities: bool, seed: int) -> list[str]:
    """基础关键词 + 轮换城市变体，让每天的搜索面不重复。"""
    queries = list(keywords)
    if with_cities:
        for i, kw in enumerate(keywords):
            for offset in (0, 5):
                city = CITIES[(seed + i + offset) % len(CITIES)]
                queries.append(f"{city} {kw}")
    return queries


def run_queries(cli: str, industry: dict, keywords: list[str], count: int,
                concurrency: int) -> tuple[list[dict], list[dict]]:
    def one(kw: str):
        return kw, search(cli, kw, count)

    scanned = kept = 0
    cands: list[dict] = []
    query_stats = []
    now = datetime.now(CST)
    run_id = now.strftime("%Y%m%d_%H%M%S")
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        for kw, resp in pool.map(one, keywords):
            items = ((resp or {}).get("Data") or {}).get("Items") or []
            scanned += len(items)
            before = len(cands)
            for it in items:
                c = build_candidate(it, industry, kw, now, run_id)
                if c:
                    cands.append(c)
            kept += len(cands) - before
            query_stats.append({
                "query": kw,
                "code": (resp or {}).get("Code"),
                "items": len(items),
                "kept_after_pipeline": len(cands) - before,
            })
    return cands, query_stats


def within_days(cands: list[dict], recent_days: int) -> list[dict]:
    out = []
    for c in cands:
        if c.get("age_days") is None:
            continue
        if c["age_days"] <= recent_days:
            out.append(c)
    return out


def dedupe(cands: list[dict]) -> list[dict]:
    best: dict[str, dict] = {}
    for c in cands:
        key = c["content_url"] or f'{c["username"]}|{c["content_title"]}'
        cur = best.get(key)
        if cur is None or c["weighted_score"] > cur["weighted_score"]:
            if cur is not None:
                c["seen_in_keywords"] = sorted(set(cur.get("seen_in_keywords", [cur["keyword"]]) + [c["keyword"]]))
            best[key] = c
        else:
            cur["seen_in_keywords"] = sorted(set(cur.get("seen_in_keywords", [cur["keyword"]]) + [c["keyword"]]))
    return sorted(best.values(), key=lambda x: (-x["weighted_score"], x["age_days"]))


def write_run(payload: dict, out_root: str) -> str:
    day = payload["generated_at"][:10].replace("-", "")
    folder = os.path.join(out_root, day)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f'{payload["run_id"]}.json')
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return path


def build_latest(out_root: str, recent_days: int) -> dict:
    now = datetime.now(CST)
    cutoff = now - timedelta(days=recent_days)
    pool: list[dict] = []
    runs = []
    for path in sorted(glob.glob(os.path.join(out_root, "*", "*.json"))):
        if os.path.basename(path) in ("latest.json", "index.json"):
            continue
        try:
            d = json.load(open(path, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        try:
            gen = datetime.fromisoformat(d["generated_at"])
        except Exception:  # noqa: BLE001
            continue
        if gen < cutoff:
            continue
        runs.append({"run_id": d.get("run_id"), "file": os.path.relpath(path, out_root),
                     "generated_at": d.get("generated_at"),
                     "industries": d.get("industries"), "totals": d.get("totals")})
        for c in d.get("candidates", []):
            c = dict(c)
            c["last_seen_run"] = d.get("run_id")
            pool.append(c)
    cands = dedupe(pool)
    by_industry: dict[str, int] = {}
    for c in cands:
        by_industry[c["industry"]] = by_industry.get(c["industry"], 0) + 1
    return {
        "schema_version": "1.0",
        "generated_at": datetime.now(CST).isoformat(),
        "source": "zhihu.com（知乎开放平台 search zhihu）",
        "description": f"最近 {recent_days} 天知乎线索合并集；六维评分 0-100，A≥80 / B 65-79 / C 50-64 / D <50。",
        "recent_days": recent_days,
        "cutoff": cutoff.strftime("%Y-%m-%d"),
        "totals": {
            "runs": len(runs),
            "candidates": len(cands),
            "tier_a": sum(1 for c in cands if c["tier"] == "A"),
            "tier_b": sum(1 for c in cands if c["tier"] == "B"),
            "tier_c": sum(1 for c in cands if c["tier"] == "C"),
            "tier_d": sum(1 for c in cands if c["tier"] == "D"),
        },
        "by_industry": dict(sorted(by_industry.items(), key=lambda kv: -kv[1])),
        "runs": runs,
        "candidates": cands,
    }


def write_summary(latest: dict, out_root: str) -> None:
    lines = ["# 知乎线索（近 %s 天）" % latest["recent_days"], ""]
    t = latest["totals"]
    lines += [f'生成时间：{latest["generated_at"]}　截止：{latest["cutoff"]}', "",
              f'轮次 {t["runs"]}　线索 {t["candidates"]}　A {t["tier_a"]}／B {t["tier_b"]}／C {t["tier_c"]}／D {t["tier_d"]}', "",
              "## 按行业", "", "| 行业 | 线索数 |", "|---|---|"]
    for name, n in latest["by_industry"].items():
        lines.append(f"| {name} | {n} |")
    lines += ["", "## 得分前 15", "", "| 分数 | 等级 | 行业 | 标题 | 链接 |", "|---|---|---|---|---|"]
    for c in latest["candidates"][:15]:
        title = (c["content_title"] or "").replace("|", "／")[:40]
        lines.append(f'| {c["weighted_score"]} | {c["tier"]} | {c["industry"]} | {title} | [原文]({c["content_url"]}) |')
    lines.append("")
    with open(os.path.join(out_root, "summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def update_index(out_root: str, path: str, payload: dict) -> None:
    ipath = os.path.join(out_root, "index.json")
    try:
        idx = json.load(open(ipath, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        idx = {"schema_version": "1.0", "runs": []}
    idx["updated_at"] = payload["generated_at"]
    idx["runs"].append({"run_id": payload["run_id"], "file": os.path.relpath(path, out_root),
                        "generated_at": payload["generated_at"],
                        "industries": payload["industries"], "totals": payload["totals"]})
    idx["runs"] = idx["runs"][-500:]
    with open(ipath, "w", encoding="utf-8") as f:
        json.dump(idx, f, ensure_ascii=False, indent=2)
        f.write("\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--industries", help="行业 code，逗号分隔（默认全部 13 个）")
    ap.add_argument("--keywords", help="自定义关键词，用 | 分隔（覆盖行业关键词）")
    ap.add_argument("--count", type=int, default=10, help="单次搜索条数 1-10（默认 10）")
    ap.add_argument("--recent-days", type=int, default=14, help="只保留最近 N 天发布的内容（默认 14）")
    ap.add_argument("--max-queries", type=int, default=8, help="每个行业最多跑几个关键词（默认 8）")
    ap.add_argument("--concurrency", type=int, default=2)
    ap.add_argument("--with-cities", dest="with_cities", action="store_true", default=True,
                    help="在关键词上叠加轮换城市（默认开启）")
    ap.add_argument("--no-cities", dest="with_cities", action="store_false")
    ap.add_argument("--out-root", default=OUT_ROOT)
    ap.add_argument("--dry-run", action="store_true", help="只打印摘要，不写文件")
    args = ap.parse_args()

    cli = resolve_cli()
    if args.industries:
        codes = [c.strip() for c in args.industries.split(",") if c.strip()]
        unknown = [c for c in codes if c not in BY_CODE]
        if unknown:
            print(f"未知行业: {unknown}", file=sys.stderr)
            return 1
        picked = [BY_CODE[c] for c in codes]
    else:
        picked = INDUSTRIES

    now = datetime.now(CST)
    run_id = now.strftime("%Y%m%d_%H%M%S")
    cutoff = (now - timedelta(days=args.recent_days)).strftime("%Y-%m-%d")

    all_cands: list[dict] = []
    query_stats: list[dict] = []
    for ind in picked:
        base = ([k.strip() for k in args.keywords.split("|") if k.strip()]
                if args.keywords else ind["keywords"][: args.max_queries])
        seed = now.timetuple().tm_yday + now.hour
        kws = build_queries(base, args.with_cities, seed)
        cands, stats = run_queries(cli, ind, kws, args.count, args.concurrency)
        kept = within_days(cands, args.recent_days)
        print(f'{ind["name"]}: 抓到 {len(cands)} 条，{args.recent_days} 天内 {len(kept)} 条', file=sys.stderr)
        all_cands.extend(kept)
        query_stats.extend([dict(s, industry=ind["name"]) for s in stats])

    cands = dedupe(all_cands)
    by_industry: dict[str, int] = {}
    for c in cands:
        by_industry[c["industry"]] = by_industry.get(c["industry"], 0) + 1

    payload = {
        "schema_version": "1.0",
        "run_id": run_id,
        "generated_at": now.isoformat(),
        "source": "zhihu.com（知乎开放平台 search zhihu）",
        "recent_days": args.recent_days,
        "cutoff": cutoff,
        "industries": [{"code": i["code"], "name": i["name"], "tier": i["tier"]} for i in picked],
        "scoring": {"weights": WEIGHTS, "tiers": TIERS},
        "totals": {
            "queries": len(query_stats),
            "items_scanned": sum(s["items"] for s in query_stats),
            "candidates": len(cands),
            "tier_a": sum(1 for c in cands if c["tier"] == "A"),
            "tier_b": sum(1 for c in cands if c["tier"] == "B"),
            "tier_c": sum(1 for c in cands if c["tier"] == "C"),
            "tier_d": sum(1 for c in cands if c["tier"] == "D"),
        },
        "by_industry": dict(sorted(by_industry.items(), key=lambda kv: -kv[1])),
        "queries": query_stats,
        "candidates": cands,
    }

    if args.dry_run:
        print(json.dumps(payload["totals"], ensure_ascii=False))
        for c in cands[:10]:
            print(c["weighted_score"], c["tier"], c["industry"], c["content_title"][:40], c["content_url"])
        return 0

    path = write_run(payload, args.out_root)
    update_index(args.out_root, path, payload)
    latest = build_latest(args.out_root, args.recent_days)
    with open(os.path.join(args.out_root, "latest.json"), "w", encoding="utf-8") as f:
        json.dump(latest, f, ensure_ascii=False, indent=2)
        f.write("\n")
    write_summary(latest, args.out_root)
    print(f"写入 {path}")
    print(json.dumps(payload["totals"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
