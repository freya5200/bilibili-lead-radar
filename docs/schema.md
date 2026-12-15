# 数据字段

## 顶层

| 字段 | 说明 |
|---|---|
| schema_version | 数据结构版本 |
| generated_at | 生成时间（ISO 8601，带时区） |
| source | 数据来源（bilibili.com） |
| totals | 轮次、线索数、A/B/C/D 数量 |
| by_industry | 各行业线索数 |
| runs | 每次采集的关键词、城市变体、统计 |
| candidates | 去重后的线索数组 |

## candidate

| 字段 | 说明 |
|---|---|
| username | B 站用户名 |
| user_url | 空间链接（可空） |
| role | video_author / commenter |
| author_kind | owner_creator / commenter / service_provider / media / consumer 等 |
| video_url | 来源视频链接 |
| video_title | 视频标题 |
| video_published_at | 视频发布日期（YYYY-MM-DD） |
| comment | 评论原文（UP 主候选为空） |
| comment_published_at | 评论日期 |
| comment_likes | 评论点赞数 |
| contact_hint | 评论/简介里抽到的微信、手机号等（可能为空） |
| industry | 所属行业 |
| keyword | 命中的关键词 |
| scores | 六维分数（1-5） |
| reasons | 每维度的中文判断理由 |
| weighted_score | 加权总分（0-100） |
| tier | A/B/C/D |
| first_seen_run / last_seen_run | 首次/最近出现的轮次 |
| seen_runs | 被多少轮命中（去重后） |

## 知乎侧（data/zhihu）

知乎轮次文件与 B 站同源同分，差异字段如下（详见 `data/zhihu/README.md`）：

| 字段 | 说明 |
|---|---|
| content_type | Answer / Article |
| content_id | 知乎内容 ID |
| content_title | 标题 |
| **content_url** | 原文链接（去 utm 参数） |
| content_excerpt | 正文摘要（180 字） |
| content_published_at / content_updated_at | 发布 / 更新日期 |
| age_days | 距今天数，只保留 ≤14 |
| votes / comments / authority_level | 点赞、评论、权威等级 |
| author_headline / author_badge | 作者简介与认证 |
| industry_code | 行业 code（yimei/kouqiang/... ） |
| first_seen_run / last_seen_run | 首次 / 最近出现的轮次 |
