我们只识别选址意图信号并交付线索，不做商圈分析，不做租金测算，不给开店建议。

## schema_snapshot（取自 20261225_235500.json candidates[0]）

- 顶层键: `schema_version`,
      `run_id`,
      `generated_at`,
      `source`,
      `recent_days`,
      `cutoff`,
      `batch`,
      `vocab_version`,
      `quota_used_total`,
      `breaker_state`,
      `verification_used`,
      `scoring`,
      `queries`,
      `by_industry`,
      `candidates`,
      `totals`,
      `errors`
- candidate keys: `username`,
      `user_url`,
      `author_headline`,
      `author_badge`,
      `role`,
      `author_kind`,
      `content_type`,
      `content_id`,
      `content_title`,
      `content_url`,
      `content_excerpt`,
      `content_published_at`,
      `content_updated_at`,
      `age_days`,
      `votes`,
      `comments`,
      `authority_level`,
      `contact_hint`,
      `industry`,
      `industry_code`,
      `keyword`,
      `scores`,
      `reasons`,
      `weighted_score`,
      `tier`,
      `author_id`,
      `signal_family`,
      `decision_maker_evidence`,
      `suggested_angle`,
      `published_at_confidence`,
      `published_at_conflict`,
      `dedup`
- scores keys: `need`,
      `payment`,
      `authority`,
      `freshness`,
      `reachability`
- tier 取值: `a` / `b` / `c` / `d`

## 推导 01/02（B1，L1–L5）
1. L1 商业目标：找到正在选址/扩店/搬迁/续租/获客/采购窗口的医美（轻医美）/口腔（牙科）实体门店决策者（老板/店长/合伙人/主理人）；决策者即付费者，学员/顾客/服务商不算。
2. L2 根因：01-H1/02-H1 租约到期、房东涨租、扩二店或搬迁致租金与装修成本上升（成本账）；01-H2/02-H2 客流或复购下滑、同商圈竞争、招不到人（客流/复购/人力成本账）；01-H3/02-H3 新规合规、设备更新或开业窗口带来采购支出（设备/合规成本账）。三根因均列出可证伪条件：连续 5 次调用无经营者行动信号即判不成立（详见本文件「L1–L5 因果推导补齐」段 01/02）。
3. L3 触发事件：H1 房东涨租/租约到期/二店筹备/搬迁窗口；H2 同商圈新店分流/差评集中/核心员工离职或招不到/招生季；H3 新规落地/设备到期或故障/开业倒计时/行业展会。
4. L3.5 公开行为信号：按 signal_type 分为 具体求助/求对比/求报价/流程条件/急招/求推荐 等（用户原话示例与映射见 L1–L5 段表格）；仅经营者-as-buyer 信号计入，消费者/服务商广告不算。
5. L4 检索指令与 L5 验证：启用 18 条 query/行业，逐条映射 hypothesis_id（见 L1–L5 段 L4 表）；本批 36 次调用、a/b 命中 0；本批按 L5 剪枝 6 条（累计 calls≥5、ROI 0、无 A/B 命中）并补 6 条新假设 query（01/02-H1f/H2f/H3f 等）；批后 01/02 各 18 条、13 行业合计 234 启用（v58）。
边界：仅 01/02；不扩展其他行业；10 条/查询；14 天；dedupe L1-L3；日报 B6。

## 本跑账 20261226_102852

推导：01/02 五层见上及本文件 L1–L5 段；其他行业沿用各自批次（12-25 B2-B6）。

- 生成：2026-12-26T10:28:52+08:00；查询 36 条；扫描 360；候选 2 (A 0 / B 0 / C 0 / D 2)
- 配额（本批调用）：36；熔断：closed；校验调用：0
- 丢弃（时效/去重/缺字段）：358
- 错误模式：0

| 行业 | 计划 | 实采 | 扫描 | A | B | C | D |
|---|---|---|---|---|---|---|---|
| 01 医美（轻医美） | 320 | 18 | 180 | 0 | 0 | 0 | 1 |
| 02 口腔（牙科） | 320 | 18 | 180 | 0 | 0 | 0 | 1 |

词库 ROI：A/B 命中×3 + 去重后新增 ÷ 调用；本批标记 retired_at 6 条、同日补 6 条新假设 query；批后 13 行业合计 234 启用，v58。

已知限制：搜索接口不返回作者主页 URL，author_id 退化为 sha1(昵称)，user_url 置 null；正文已含在搜索结果中，未额外打开详情页；历史 L2 仅能用旧 excerpt 前 200 字代理指纹；L3 覆盖本次与 12-15/12-16/12-17/12-18/12-19/12-20/12-21/12-22/12-23/12-24/12-25 run 昵称（monthly index）。

## schema_snapshot（取自 20261226_102852.json，B1 最近文件）

- 顶层键: `schema_version`,
      `run_id`,
      `generated_at`,
      `source`,
      `recent_days`,
      `cutoff`,
      `batch`,
      `vocab_version`,
      `quota_used_total`,
      `breaker_state`,
      `verification_used`,
      `scoring`,
      `queries`,
      `by_industry`,
      `candidates`,
      `totals`,
      `errors`
- candidate keys: `username`,
      `user_url`,
      `author_headline`,
      `author_badge`,
      `role`,
      `author_kind`,
      `content_type`,
      `content_id`,
      `content_title`,
      `content_url`,
      `content_excerpt`,
      `content_published_at`,
      `content_updated_at`,
      `age_days`,
      `votes`,
      `comments`,
      `authority_level`,
      `contact_hint`,
      `industry`,
      `industry_code`,
      `keyword`,
      `scores`,
      `reasons`,
      `weighted_score`,
      `tier`,
      `author_id`,
      `signal_family`,
      `decision_maker_evidence`,
      `suggested_angle`,
      `published_at_confidence`,
      `published_at_conflict`,
      `dedup`
- scores keys: `need`,
      `payment`,
      `authority`,
      `freshness`,
      `reachability`
- tier 取值: `a` / `b` / `c` / `d`

## 推导 03/04（B2，L1–L5）
1. L1 商业目标：找到正在选址/扩店/搬迁/续租/获客/采购窗口的美容院（皮肤管理）/普拉提实体门店决策者（老板/店长/合伙人/主理人）；决策者即付费者，学员/顾客/服务商不算。
2. L2 根因：03-H1/04-H1 租约到期、房东涨租、扩二店或搬迁致租金与装修成本上升（成本账）；03-H2/04-H2 客流或复购下滑、同商圈竞争、招不到人（客流/复购/人力成本账）；03-H3/04-H3 新规合规、设备更新或开业窗口带来采购支出（设备/合规成本账）。三根因均列出可证伪条件：连续 5 次调用无经营者行动信号即判不成立（详见本文件「L1–L5 因果推导补齐」段 03/04）。
3. L3 触发事件：H1 房东涨租/租约到期/二店筹备/搬迁窗口；H2 同商圈新店分流/差评集中/核心员工离职或招不到/招生季；H3 新规落地/设备到期或故障/开业倒计时/行业展会。
4. L3.5 公开行为信号：按 signal_type 分为 具体求助/求对比/求报价/流程条件/急招/求推荐 等（用户原话示例与映射见 L1–L5 段表格）；仅经营者-as-buyer 信号计入，消费者/服务商广告不算。
5. L4 检索指令与 L5 验证：启用 18 条 query/行业，逐条映射 hypothesis_id（见 L1–L5 段 L4 表）；本批 36 次调用、a/b 命中 0；本批按 L5 剪枝 6 条（累计 calls≥5、ROI 0、无 A/B 命中）并补 6 条新假设 query（03/04-H1f/H2f/H3f 等）；批后 03/04 各 18 条、13 行业合计 234 启用（v59）。
边界：仅 03/04；不扩展其他行业；10 条/查询；14 天；dedupe L1-L3；日报 B6。

## 本跑账 20261226_110133

推导：03/04 五层见上及本文件 L1–L5 段；其他行业沿用各自批次（12-26 B1；12-25 B3-B6）。

- 生成：2026-12-26T11:01:33+08:00；查询 36 条；扫描 360；候选 0 (A 0 / B 0 / C 0 / D 0)
- 配额（本批调用）：36；熔断：closed；校验调用：0
- 丢弃（时效/去重/缺字段）：360
- 错误模式：0

| 行业 | 计划 | 实采 | 扫描 | A | B | C | D |
|---|---|---|---|---|---|---|---|
| 03 美容院（皮肤管理） | 320 | 18 | 180 | 0 | 0 | 0 | 0 |
| 04 普拉提 | 256 | 18 | 180 | 0 | 0 | 0 | 0 |

词库 ROI：A/B 命中×3 + 去重后新增 ÷ 调用；本批标记 retired_at 6 条、同日补 6 条新假设 query；批后 13 行业合计 234 启用，v59。

已知限制：搜索接口不返回作者主页 URL，author_id 退化为 sha1(昵称)，user_url 置 null；正文已含在搜索结果中，未额外打开详情页；历史 L2 仅能用旧 excerpt 前 200 字代理指纹；L3 覆盖本次与 12-15/12-16/12-17/12-18/12-19/12-20/12-21/12-22/12-23/12-24/12-25 run 昵称（monthly index）。

## schema_snapshot（取自 20261226_102852.json，B1 最近文件）

- 顶层键: `schema_version`,
      `run_id`,
      `generated_at`,
      `source`,
      `recent_days`,
      `cutoff`,
      `batch`,
      `vocab_version`,
      `quota_used_total`,
      `breaker_state`,
      `verification_used`,
      `scoring`,
      `queries`,
      `by_industry`,
      `candidates`,
      `totals`,
      `errors`
- candidate keys: `username`,
      `user_url`,
      `author_headline`,
      `author_badge`,
      `role`,
      `author_kind`,
      `content_type`,
      `content_id`,
      `content_title`,
      `content_url`,
      `content_excerpt`,
      `content_published_at`,
      `content_updated_at`,
      `age_days`,
      `votes`,
      `comments`,
      `authority_level`,
      `contact_hint`,
      `industry`,
      `industry_code`,
      `keyword`,
      `scores`,
      `reasons`,
      `weighted_score`,
      `tier`,
      `author_id`,
      `signal_family`,
      `decision_maker_evidence`,
      `suggested_angle`,
      `published_at_confidence`,
      `published_at_conflict`,
      `dedup`
- scores keys: `need`,
      `payment`,
      `authority`,
      `freshness`,
      `reachability`
- tier 取值: `a` / `b` / `c` / `d`

## 推导 05/06/11（B3，L1–L5）
1. L1 商业目标：找到正在选址/扩店/搬迁/续租/获客/采购窗口的高端瑜伽/网球/健身私教实体门店决策者（老板/店长/合伙人/主理人）；决策者即付费者，学员/顾客/服务商不算。
2. L2 根因：05-H1/06-H1/11-H1 租约到期、房东涨租、扩二店或搬迁致租金与装修成本上升（成本账）；05-H2/06-H2/11-H2 客流或复购下滑、同商圈竞争、招不到人（客流/复购/人力成本账）；05-H3/06-H3/11-H3 新规合规、设备更新或开业窗口带来采购支出（设备/合规成本账）。三根因均列出可证伪条件：连续 5 次调用无经营者行动信号即判不成立（详见本文件「L1–L5 因果推导补齐」段 05/06/11）。
3. L3 触发事件：H1 房东涨租/租约到期/二店筹备/搬迁窗口；H2 同商圈新店分流/差评集中/核心员工离职或招不到/招生季；H3 新规落地/设备到期或故障/开业倒计时/行业展会。
4. L3.5 公开行为信号：按 signal_type 分为 具体求助/求对比/求报价/流程条件/急招/求推荐 等（用户原话示例与映射见 L1–L5 段表格）；仅经营者-as-buyer 信号计入，消费者/服务商广告不算。
5. L4 检索指令与 L5 验证：启用 18 条 query/行业，逐条映射 hypothesis_id（见 L1–L5 段 L4 表）；本批 54 次调用、a/b 命中 0；本批按 L5 剪枝 9 条（累计 calls≥5、ROI 0、无 A/B 命中）并补 9 条新假设 query（05/06/11-H1f/H2f/H3f 等）；批后 05/06/11 各 18 条、13 行业合计 234 启用（v60）。
边界：仅 05/06/11；不扩展其他行业；10 条/查询；14 天；dedupe L1-L3；日报 B6。

## 本跑账 20261226_131947

推导：05/06/11 五层见上及本文件 L1–L5 段；其他行业沿用各自批次（12-26 B1-B2；12-25 B4-B6）。

- 生成：2026-12-26T13:19:47+08:00；查询 54 条；扫描 540；候选 5 (A 0 / B 0 / C 0 / D 5)
- 配额（本批调用）：54；熔断：closed；校验调用：0
- 丢弃（时效/去重/缺字段）：535
- 错误模式：0

| 行业 | 计划 | 实采 | 扫描 | A | B | C | D |
|---|---|---|---|---|---|---|---|
| 05 高端瑜伽 | 256 | 18 | 180 | 0 | 0 | 0 | 4 |
| 06 网球 | 220 | 18 | 180 | 0 | 0 | 0 | 1 |
| 11 健身私教 | 256 | 18 | 180 | 0 | 0 | 0 | 0 |

词库 ROI：A/B 命中×3 + 去重后新增 ÷ 调用；本批标记 retired_at 9 条、同日补 9 条新假设 query；批后 13 行业合计 234 启用，v60。

已知限制：搜索接口不返回作者主页 URL，author_id 退化为 sha1(昵称)，user_url 置 null；正文已含在搜索结果中，未额外打开详情页；历史 L2 仅能用旧 excerpt 前 200 字代理指纹；L3 覆盖本次与 12-15/12-16/12-17/12-18/12-19/12-20/12-21/12-22/12-23/12-24/12-25 run 昵称（monthly index）。

## schema_snapshot（取自 20261226_131947.json，B3 最近文件）

- 顶层键: `schema_version`,
      `run_id`,
      `generated_at`,
      `source`,
      `recent_days`,
      `cutoff`,
      `batch`,
      `vocab_version`,
      `quota_used_total`,
      `breaker_state`,
      `verification_used`,
      `scoring`,
      `queries`,
      `by_industry`,
      `candidates`,
      `totals`,
      `errors`
- candidate keys: `username`,
      `user_url`,
      `author_headline`,
      `author_badge`,
      `role`,
      `author_kind`,
      `content_type`,
      `content_id`,
      `content_title`,
      `content_url`,
      `content_excerpt`,
      `content_published_at`,
      `content_updated_at`,
      `age_days`,
      `votes`,
      `comments`,
      `authority_level`,
      `contact_hint`,
      `industry`,
      `industry_code`,
      `keyword`,
      `scores`,
      `reasons`,
      `weighted_score`,
      `tier`,
      `author_id`,
      `signal_family`,
      `decision_maker_evidence`,
      `suggested_angle`,
      `published_at_confidence`,
      `published_at_conflict`,
      `dedup`
- scores keys: `need`,
      `payment`,
      `authority`,
      `freshness`,
      `reachability`
- tier 取值: `a` / `b` / `c` / `d`

## 推导 07/08/13（B4，L1–L5）
1. L1 商业目标：找到正在选址/扩店/搬迁/续租/获客/采购窗口的高尔夫/马术俱乐部/高端宠物实体门店决策者（老板/店长/合伙人/主理人）；决策者即付费者，学员/顾客/服务商不算。
2. L2 根因：07-H1/08-H1/13-H1 租约到期、房东涨租、扩二店或搬迁致租金与装修成本上升（成本账）；07-H2/08-H2/13-H2 客流或复购下滑、同商圈竞争、招不到人（客流/复购/人力成本账）；07-H3/08-H3/13-H3 新规合规、设备更新或开业窗口带来采购支出（设备/合规成本账）。三根因均列出可证伪条件：连续 5 次调用无经营者行动信号即判不成立（详见本文件「L1–L5 因果推导补齐」段 07/08/13）。
3. L3 触发事件：H1 房东涨租/租约到期/二店筹备/搬迁窗口；H2 同商圈新店分流/差评集中/核心员工离职或招不到/招生季；H3 新规落地/设备到期或故障/开业倒计时/行业展会。
4. L3.5 公开行为信号：按 signal_type 分为 具体求助/求对比/求报价/流程条件/急招/求推荐 等（用户原话示例与映射见 L1–L5 段表格）；仅经营者-as-buyer 信号计入，消费者/服务商广告不算。
5. L4 检索指令与 L5 验证：启用 18 条 query/行业，逐条映射 hypothesis_id（见 L1–L5 段 L4 表）；本批 54 次调用、a/b 命中 0；本批按 L5 剪枝 9 条（累计 calls≥5、ROI 0、无 A/B 命中）并补 9 条新假设 query（07/08/13-H1f/H2f/H3f 等）；批后 07/08/13 各 18 条、13 行业合计 234 启用（v61）。
边界：仅 07/08/13；不扩展其他行业；10 条/查询；14 天；dedupe L1-L3；日报 B6。

## 本跑账 20261226_150345

推导：07/08/13 五层见上及本文件 L1–L5 段；其他行业沿用各自批次（12-26 B1-B3；12-25 B5-B6）。

- 生成：2026-12-26T15:03:45+08:00；查询 54 条；扫描 540；候选 4 (A 0 / B 0 / C 0 / D 4)
- 配额（本批调用）：54；熔断：closed；校验调用：0
- 丢弃（时效/去重/缺字段）：536
- 错误模式：0

| 行业 | 计划 | 实采 | 扫描 | A | B | C | D |
|---|---|---|---|---|---|---|---|
| 07 高尔夫 | 220 | 18 | 180 | 0 | 0 | 0 | 3 |
| 08 马术俱乐部 | 160 | 18 | 180 | 0 | 0 | 0 | 1 |
| 13 高端宠物 | 220 | 18 | 180 | 0 | 0 | 0 | 0 |

词库 ROI：A/B 命中×3 + 去重后新增 ÷ 调用；本批标记 retired_at 9 条、同日补 9 条新假设 query；批后 13 行业合计 234 启用，v61。

已知限制：搜索接口不返回作者主页 URL，author_id 退化为 sha1(昵称)，user_url 置 null；正文已含在搜索结果中，未额外打开详情页；历史 L2 仅能用旧 excerpt 前 200 字代理指纹；L3 覆盖本次与 12-15/12-16/12-17/12-18/12-19/12-20/12-21/12-22/12-23/12-24/12-25 run 昵称（monthly index）。

## schema_snapshot（取自 20261226_150345.json，B4 最近文件）

- 顶层键: `schema_version`,
      `run_id`,
      `generated_at`,
      `source`,
      `recent_days`,
      `cutoff`,
      `batch`,
      `vocab_version`,
      `quota_used_total`,
      `breaker_state`,
      `verification_used`,
      `scoring`,
      `queries`,
      `by_industry`,
      `candidates`,
      `totals`,
      `errors`
- candidate keys: `username`,
      `user_url`,
      `author_headline`,
      `author_badge`,
      `role`,
      `author_kind`,
      `content_type`,
      `content_id`,
      `content_title`,
      `content_url`,
      `content_excerpt`,
      `content_published_at`,
      `content_updated_at`,
      `age_days`,
      `votes`,
      `comments`,
      `authority_level`,
      `contact_hint`,
      `industry`,
      `industry_code`,
      `keyword`,
      `scores`,
      `reasons`,
      `weighted_score`,
      `tier`,
      `author_id`,
      `signal_family`,
      `decision_maker_evidence`,
      `suggested_angle`,
      `published_at_confidence`,
      `published_at_conflict`,
      `dedup`
- scores keys: `need`,
      `payment`,
      `authority`,
      `freshness`,
      `reachability`
- tier 取值: `a` / `b` / `c` / `d`

## 推导 09/10/12（B5，L1–L5）
1. L1 商业目标：找到正在选址/扩店/搬迁/续租/获客/采购窗口的少儿艺术·音乐/少儿STEM·英语/摄影·婚纱实体门店决策者（老板/店长/合伙人/主理人）；决策者即付费者，学员/顾客/服务商不算。
2. L2 根因：09-H1/10-H1/12-H1 租约到期、房东涨租、扩二店或搬迁致租金与装修成本上升（成本账）；09-H2/10-H2/12-H2 客流或复购下滑、同商圈竞争、招不到人（客流/复购/人力成本账）；09-H3/10-H3/12-H3 新规合规、设备更新或开业窗口带来采购支出（设备/合规成本账）。三根因均列出可证伪条件：连续 5 次调用无经营者行动信号即判不成立（详见本文件「L1–L5 因果推导补齐」段 09/10/12）。
3. L3 触发事件：H1 房东涨租/租约到期/二店筹备/搬迁窗口；H2 同商圈新店分流/差评集中/核心员工离职或招不到/招生季；H3 新规落地/设备到期或故障/开业倒计时/行业展会。
4. L3.5 公开行为信号：按 signal_type 分为 具体求助/求对比/求报价/流程条件/急招/求推荐 等（用户原话示例与映射见 L1–L5 段表格）；仅经营者-as-buyer 信号计入，消费者/服务商广告不算。
5. L4 检索指令与 L5 验证：启用 18 条 query/行业，逐条映射 hypothesis_id（见 L1–L5 段 L4 表）；本批 54 次调用、a/b 命中 0；本批按 L5 剪枝 9 条（累计 calls≥5、ROI 0、无 A/B 命中）并补 9 条新假设 query（09/10/12-H1f/H2f/H3f 等）；批后 09/10/12 各 18 条、13 行业合计 234 启用（v62）。
边界：仅 09/10/12；不扩展其他行业；10 条/查询；14 天；dedupe L1-L3；日报 B6。

## 本跑账 20261226_181322

推导：09/10/12 五层见上及本文件 L1–L5 段；其他行业沿用各自批次（12-26 B1-B4；12-25 B6）。

- 生成：2026-12-26T18:13:22+08:00；查询 54 条；扫描 540；候选 5 (A 0 / B 0 / C 0 / D 5)
- 配额（本批调用）：54；熔断：closed；校验调用：0
- 丢弃（时效/去重/缺字段）：535
- 错误模式：0

| 行业 | 计划 | 实采 | 扫描 | A | B | C | D |
|---|---|---|---|---|---|---|---|
| 09 少儿艺术·音乐 | 256 | 18 | 180 | 0 | 0 | 0 | 1 |
| 10 少儿STEM·英语 | 256 | 18 | 180 | 0 | 0 | 0 | 2 |
| 12 摄影·婚纱 | 256 | 18 | 180 | 0 | 0 | 0 | 2 |

词库 ROI：A/B 命中×3 + 去重后新增 ÷ 调用；本批标记 retired_at 9 条、同日补 9 条新假设 query；批后 13 行业合计 234 启用，v62。

已知限制：搜索接口不返回作者主页 URL，author_id 退化为 sha1(昵称)，user_url 置 null；正文已含在搜索结果中，未额外打开详情页；历史 L2 仅能用旧 excerpt 前 200 字代理指纹；L3 覆盖本次与 12-15/12-16/12-17/12-18/12-19/12-20/12-21/12-22/12-23/12-24/12-25 run 昵称（monthly index）。

## B6 收尾与日报（20261226_231227）

- 边界声明：我们只识别选址意图信号并交付线索，不做商圈分析，不做租金测算，不给开店建议。
- 配额账：行业合计 234 + buffer 184 = 日累计 418；行业合计 234 ≤3316；buffer 184 ≤184；日累计 418 ≤3500；熔断 closed。
- 详情补全：`zhihu creator detail/comments` 仅支持已授权用户本人内容，其他用户详情不可用；本轮 0 次详情调用；已完成队列正文/摘要来自 `zhihu search` 结果；未绕过登录墙。
- 失败模式：0；B1-B5 errors 0；B6 errors 0。
- 词库：v62；13 行业各 18 enabled（lineage 字段齐全）；本日 L5：B1–B5 每行业剪枝 3 条（累计 calls≥5、ROI 0）并各补 3 条新假设（共 39/39），B6 无淘汰/无补词；B6 补采 calls 已累加；词库 calls 合计 2700（跨日累计），今日各批调用合计 234 + buffer 184 = 418 与日累计一致。
- schema_snapshot：顶层键 ['schema_version', 'run_id', 'generated_at', 'source', 'recent_days', 'cutoff', 'batch', 'vocab_version', 'quota_used_total', 'breaker_state', 'verification_used', 'scoring', 'queries', 'by_industry', 'candidates', 'totals', 'errors']；candidate 键 ['username', 'user_url', 'author_headline', 'author_badge', 'role', 'author_kind', 'content_type', 'content_id', 'content_title', 'content_url', 'content_excerpt', 'content_published_at', 'content_updated_at', 'age_days', 'votes', 'comments', 'authority_level', 'contact_hint', 'industry', 'industry_code', 'keyword', 'scores', 'reasons', 'weighted_score', 'tier', 'author_id', 'signal_family', 'decision_maker_evidence', 'suggested_angle', 'published_at_confidence', 'published_at_conflict', 'dedup']。
- L1–L5 推导覆盖：13 行业见本文件各批段（B1 01/02；B2 03/04；B3 05/06/11；B4 07/08/13；B5 09/10/12）；L5 保留/剪枝记录：B1–B5 每行业剪枝 3 并补 3（见各批段词库 ROI 行），B6 buffer 补采 14 条/行业（02 16 条），无剪枝/无补词。
- DoD：见 daily_report.md（12 项；A 层 0 条，第 4 项抽样按实际情况标注）。

| 行业 | 计划 | 实采 | 扫描 | A | B | C | D |
|---|---|---|---|---|---|---|---|
| 01 医美（轻医美） | 320 | 14 | 140 | 0 | 0 | 0 | 1 |
| 02 口腔（牙科） | 320 | 16 | 160 | 0 | 0 | 0 | 0 |
| 03 美容院（皮肤管理） | 320 | 14 | 140 | 0 | 0 | 0 | 0 |
| 04 普拉提 | 256 | 14 | 140 | 0 | 0 | 0 | 0 |
| 05 高端瑜伽 | 256 | 14 | 140 | 0 | 0 | 0 | 2 |
| 06 网球 | 220 | 14 | 140 | 0 | 0 | 0 | 1 |
| 07 高尔夫 | 220 | 14 | 140 | 0 | 0 | 0 | 0 |
| 08 马术俱乐部 | 160 | 14 | 140 | 0 | 0 | 0 | 0 |
| 09 少儿艺术·音乐 | 256 | 14 | 140 | 0 | 0 | 0 | 0 |
| 10 少儿STEM·英语 | 256 | 14 | 140 | 0 | 0 | 0 | 0 |
| 11 健身私教 | 256 | 14 | 140 | 0 | 0 | 0 | 0 |
| 12 摄影·婚纱 | 256 | 14 | 140 | 0 | 0 | 0 | 0 |
| 13 高端宠物 | 220 | 14 | 140 | 0 | 0 | 0 | 0 |

已知限制：搜索接口不返回作者主页 URL；author_id 退化为 sha1(昵称)；正文已含在搜索结果中；L2 用 excerpt 前 200 字；L3 覆盖 12-15/12-16/12-17/12-18/12-19/12-20/12-21/12-22/12-23/12-24/12-25/12-26 run。
