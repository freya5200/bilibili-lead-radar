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
