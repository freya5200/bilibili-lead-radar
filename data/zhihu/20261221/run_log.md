我们只识别选址意图信号并交付线索，不做商圈分析，不做租金测算，不给开店建议。

## schema_snapshot（取自 20261220_200641.json candidates[0]）

- 顶层键: `schema_version`, `run_id`, `generated_at`, `source`, `recent_days`, `cutoff`, `batch`, `vocab_version`, `quota_used_total`, `breaker_state`, `verification_used`, `scoring`, `queries`, `by_industry`, `candidates`, `totals`, `errors`
- candidate keys: `username`, `user_url`, `author_headline`, `author_badge`, `role`, `author_kind`, `content_type`, `content_id`, `content_title`, `content_url`, `content_excerpt`, `content_published_at`, `content_updated_at`, `age_days`, `votes`, `comments`, `authority_level`, `contact_hint`, `industry`, `industry_code`, `keyword`, `scores`, `reasons`, `weighted_score`, `tier`, `author_id`, `signal_family`, `decision_maker_evidence`, `suggested_angle`, `published_at_confidence`, `published_at_conflict`, `dedup`
- scores keys: `need`, `payment`, `authority`, `freshness`, `reachability`
- tier 取值: `a` / `b` / `c` / `d`

## 推导 01/02（B1）
1. 事实：01 医美（轻医美）、02 口腔（牙科）；18 查询/行业（S1 选址/租/装/搬/店址，S2 获客/复购/招/转化，S3 政策/设备/开业/展会/竞争/转让），10 条/查询，14 天，计划 320/320。
2. 杠杆：S1 店面/租金/装修/搬迁/选址；S2 获客/复购/招聘/转化；S3 政策/设备/开业/展会/竞争/转让；owner-voice 首人称。
3. 触发：我开了/我开的/我开店/我开馆/我开工作室/我的店/我们店/本人经营/我经营/我是...老板；14 天；author/signature；auth 0 → d。
4. 话术：先确认店面/租金/装修/人才/政策，再给获客/复购/转化/设备/转让路径；不猜身份。
5. 边界：仅 01/02；不扩展其他行业；10/查询；dedupe L1-L3；日报 B6。

## 本跑账 20261221_114121

推导：01/02 五节见上；其他行业沿用各自批次（12-20 B2-B6）。

- 生成：2026-12-21T11:41:21+08:00；查询 36 条；扫描 360；候选 9 (A 0 / B 0 / C 0 / D 9)
- 配额（本批调用）：36；熔断：closed；校验调用：0
- 丢弃（时效/去重/缺字段）：351
- 错误模式：0

| 行业 | 计划 | 实采 | 扫描 | A | B | C | D |
|---|---|---|---|---|---|---|---|
| 01 医美（轻医美） | 320 | 18 | 180 | 0 | 0 | 0 | 8 |
| 02 口腔（牙科） | 320 | 18 | 180 | 0 | 0 | 0 | 1 |

词库 ROI：A/B 命中×3 + 去重后新增 ÷ 调用；末位 20% 已标记 retired_at（每行业 4 条），并补了 4 条 template 替换词（本批不执行）。

已知限制：搜索接口不返回作者主页 URL，author_id 退化为 sha1(昵称)，user_url 置 null；正文已含在搜索结果中，未额外打开详情页；历史 L2 仅能用旧 excerpt 前 200 字代理指纹；L3 覆盖本次与 12-15/12-16/12-17/12-18/12-19/12-20/12-21 run 昵称（monthly index）。

## 推导 03/04（B2）
1. 事实：03 美容院（皮肤管理）、04 普拉提；18 查询/行业（S1 选址/租/装/搬/店址，S2 获客/复购/招/转化，S3 政策/设备/开业/展会/竞争/转让），10 条/查询，14 天，计划 320/256。
2. 杠杆：S1 店面/租金/装修/搬迁/选址；S2 获客/复购/招聘/转化；S3 政策/设备/开业/展会/竞争/转让；owner-voice 首人称。
3. 触发：我开了/我开的/我开店/我开馆/我开工作室/我的店/我们店/本人经营/我经营/我是...老板；14 天；author/signature；auth 0 → d。
4. 话术：先确认店面/租金/装修/人才/政策，再给获客/复购/转化/设备/转让路径；不猜身份。
5. 边界：仅 03/04；不扩展其他行业；10/查询；dedupe L1-L3；日报 B6。

## 本跑账 20261221_114531

推导：03/04 五节见上；其他行业沿用各自批次（12-21 B1；12-20 B3-B6）。

- 生成：2026-12-21T11:45:31+08:00；查询 36 条；扫描 360；候选 3 (A 0 / B 0 / C 0 / D 3)
- 配额（本批调用）：36；熔断：closed；校验调用：0
- 丢弃（时效/去重/缺字段）：357
- 错误模式：0

| 行业 | 计划 | 实采 | 扫描 | A | B | C | D |
|---|---|---|---|---|---|---|---|
| 03 美容院（皮肤管理） | 320 | 18 | 180 | 0 | 0 | 0 | 2 |
| 04 普拉提 | 256 | 18 | 180 | 0 | 0 | 0 | 1 |

词库 ROI：A/B 命中×3 + 去重后新增 ÷ 调用；末位 20% 已标记 retired_at（每行业 4 条），并补了 4 条 template 替换词（本批不执行）。

已知限制：搜索接口不返回作者主页 URL，author_id 退化为 sha1(昵称)，user_url 置 null；正文已含在搜索结果中，未额外打开详情页；历史 L2 仅能用旧 excerpt 前 200 字代理指纹；L3 覆盖本次与 12-15/12-16/12-17/12-18/12-19/12-20/12-21 run 昵称（monthly index）。
