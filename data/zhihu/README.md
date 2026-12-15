# 知乎线索数据（data/zhihu）

知乎侧与 B 站侧并行采集的 13 行业决策者线索。**只保留最近 14 天发布/更新的内容**（`--recent-days 14`），每条线索都带原文链接。

## 目录结构

```text
data/zhihu/
├── <YYYYMMDD>/                     # 每日文件夹（北京时间）
│   └── <YYYYMMDD>_<HHMMSS>.json    # 单次运行结果，文件名即时间戳
├── latest.json                     # 近 14 天合并去重快照（含全部链接）
├── summary.md                      # 按行业统计 + 得分前 15
└── index.json                      # 运行索引（run_id / 文件 / 统计）
```

示例：`data/zhihu/20261215/20261215_152055.json` 是 2026-12-15 15:20:55（UTC+8）那一轮的输出。

## 单次运行 JSON

| 字段 | 说明 |
|---|---|
| schema_version | 数据结构版本 |
| run_id | 运行 ID，等于文件名的时间戳 `YYYYMMDD_HHMMSS` |
| generated_at | 生成时间（ISO 8601，UTC+8） |
| source | `zhihu.com（知乎开放平台 search zhihu）` |
| recent_days / cutoff | 新鲜度窗口（14 天）与截止日期 |
| industries | 本轮覆盖的行业（code/name/tier） |
| scoring | 六维权重与 A/B/C/D 阈值 |
| totals | queries / items_scanned / candidates / tier_a-d |
| by_industry | 各行业线索数 |
| queries | 每个搜索词的结果数与耗时统计 |
| candidates | 线索数组 |

## candidate（带链接）

| 字段 | 说明 |
|---|---|
| username / user_url | 作者昵称与主页链接 |
| author_headline / author_badge | 作者简介、认证信息 |
| role | 固定 `content_author` |
| author_kind | owner_creator / service_provider / media / broker / consumer / unknown_creator |
| content_type | Answer / Article（知乎内容类型） |
| content_title / **content_url** | 标题与**原文链接**（已去掉 utm 追踪参数） |
| content_excerpt | 正文摘要（180 字） |
| content_published_at / content_updated_at | 发布/更新日期 |
| age_days | 距今天数（≤14 才保留） |
| votes / comments / authority_level | 点赞、评论、权威等级 |
| contact_hint | 正文里抽到的手机号/微信号（可能为空） |
| industry / industry_code / keyword | 命中行业与搜索词 |
| scores / reasons | 六维分数（1-5）与中文判断理由 |
| weighted_score / tier | 加权总分 0-100，A≥80 / B 65-79 / C 50-64 / D <50 |

## 生成方式

```bash
# 全量 13 行业（约 156 次搜索，十几秒）
python3 scripts/zhihu_mining.py --recent-days 14

# 只跑当日批次的 2 个行业
python3 scripts/zhihu_mining.py --industries pulati,yujia --recent-days 14

# 预览不落盘
python3 scripts/zhihu_mining.py --industries yimei --dry-run
```

依赖知乎官方 CLI（`zhihu` Skill 的 `scripts/setup.sh` 安装 + 网页登录）。额度查询：`zhihu-cli quota`。

## 注意

- 知乎搜索接口没有「按时间排序」参数，结果是相关度排序；因此**先抓取再按 14 天过滤**，冷门行业某一天可能为 0 条，属正常。
- 同一篇文章可能在多条搜索结果里出现，输出前按 `content_url` 去重并保留高分。
- 线索为公开内容启发式筛选，联系对方前请自行核实身份与意向。
