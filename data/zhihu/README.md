# 知乎线索数据（data/zhihu）

知乎侧与 B 站侧并行采集的 13 行业决策者线索。**只保留最近 14 天发布/更新的内容**（`--recent-days 14`），每条线索都带原文链接。

## 目录结构

```text
data/zhihu/
├── <YYYYMMDD>/                     # 每日文件夹（北京时间）
│   └── <YYYYMMDD>_<HHMMSS>.json    # 单次运行结果，文件名即时间戳
├── latest.json                     # 最新一次 run 的副本（含全部链接）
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
| contact_hint | 恒为 null（1.1 起保留字段，不抽取联系方式） |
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

## schema 1.1 增量（2026-12-15 起）

新 run 使用五维 0-100 评分与 `a/b/c/d` 层级；旧 1.0 run 保留六维 1-5 与 `A/B/C/D`，不回写、不改旧文件。

candidate 增量/变更：

- `author_id`：作者 ID；接口不返回主页 URL 时退化为 `sha1(昵称)`
- `signal_family`：S1 选址 / S2 获客 / S3 窗口
- `decision_maker_evidence`：≤60 字身份依据
- `suggested_angle`：≤40 字建议切入
- `published_at_confidence`：`high` / `low`
- `published_at_conflict`：布尔
- `dedup`：`{l1,l2,l3}` 实际命中
- `content_id` 既有字段保留

顶层增量：`batch`、`vocab_version`、`quota_used_total`、`breaker_state`、`verification_used`、`errors`。
`scoring.model = five_dim_v1`，`thresholds.a = 70`、`b = 40`。

评分：需求 30/15/0，付费 25/12/0，身份 20/10/0，可达性 10/5/0，时效性 `round(15 × (14 − age_days) / 14)`；合计 100。
分层：`≥70 a`，`40–69 b`，`<40 c`，淘汰 `d`。`contact_hint` 恒为 null，不再抽取电话/微信号。

新流程命令：`zhihu search zhihu <query> --count <1-10>`（旧 README 里的 `zhihu-cli` / 网页登录说明已过期）。

## schema 1.1 目录与收尾产物（2026-12-16 补登）

- `_index/seen_#YYYYMM#.jsonl`：跨天去重索引，只追加；每行 `key`、`layer`（l1/l2/l3）、`fingerprint_sha1`、`first_seen`、`industry_code`、`content_url`、`author_id`。
- `_state/quota_#TODAY#.json`：日配额计数；字段 `date`、`batch`、`used_total`、`used_by_industry`、`buffer_used`、`breaker_state`、`updated_at`。
- `_vocab/queries.json`：词库唯一载体；`{version, updated_at, queries:[{q, industry_code, signal_family, source, enabled_at, roi, calls, hits, new_unique, retired_at}]}`。
- `#TODAY#/daily_report.md`：B6 收尾日报（固定 6 段 + DoD 勾选）。
- `latest.json` 是最近一次 run 的副本，不再维护 14 天合并快照；`summary.md` 为旧版辅助文件。
- B6（20:00）为收尾批次：仅用 buffer 184 做全行业补采/重试/核验，不新发现；`quota_used_total` 为当日累计（B1-B5 行业调用 + B6 buffer）；`_state/quota_#TODAY#.json` 记录 `buffer_used`。
- 词库刷新：每批记录 calls/hits/roi，末位 `ceil(20%)` 淘汰并补替换词；B6 只累加 calls/hits/roi 并做重复条目修正，不再淘汰/补词。

## schema 1.2 增量（2026-12-21）

`_vocab/queries.json` 条目新增 L1–L5 lineage 字段（缺任一字段不得启用）：

| 字段 | 说明 |
|---|---|
| hypothesis_id | L2 假设编号（`#行业#-H1` 选址扩店/租金、`-H2` 获客复购/人力、`-H3` 合规设备/开业窗口） |
| root_cause | L2 根因假设（说明影响哪本账 + 可证伪） |
| trigger_event | L3 触发事件 |
| behavior_signal | L3.5 公开行为信号（用户原话/表达） |
| signal_type | 求推荐 / 求对比 / 求报价 / 避坑 / 流程条件 / 替代方案 / 具体求助 / 急招 / 找供应商 / 转让接手 |

- 自 2026-12-21 起，存量词库（原 v31 的 286 条）按 13 行业 L1–L5 推导补齐 lineage 字段（v35，258 条：234 启用 / 24 停用）；同日撤销 12-21 B1–B3 旧版刷新（1 次调用即淘汰 + 硬编码替换）：01–06/11 恢复 18 条启用、0 停用；07/08/09/10/12/13 保留 12-20 旧规则停用的 4 条/行业。
- 刷新规则（L5 驱动）：每条 query 累计 ≥5 次调用（或跨 3 批次）才进入淘汰评估；`ROI = (3 × a 命中 + 1 × b 命中) ÷ calls`（`new_unique` 仅诊断）；在可评估 query 中淘汰末位 `ceil(N×0.2)` 条（最少 1 条），同分按 a 命中 → b 命中 → 启用更早定序，有 a 命中的 query 当轮不得淘汰；补词必须来自当批 L1–L5 新假设并带齐 lineage 字段，禁止硬编码替换、同文重复与跨行业克隆。
- `run_log.md` 每行业必须先写 L1 / L2 / L3 / L3.5 / L4 / L5 五层推导及保留/剪枝记录；词库版本 `vN` 同时写入 run 文件 `vocab_version` 与 `run_log.md`。
