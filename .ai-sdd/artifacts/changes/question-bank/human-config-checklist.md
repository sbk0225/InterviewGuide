# Human Config Checklist：question-bank

| 类型 | 动作 | 验证方式 | 状态 |
|---|---|---|---|
| 数据库迁移 | 按顺序执行 V1/V2/V3 SQL 脚本 | 确认表结构、索引、预设数据正确 | pending |
| 数据库迁移 | 确认 `question_bank_tags` 表 `name` 列唯一约束生效 | 插入重复名称测试 | pending |
| 数据库迁移 | 确认 `question_bank` 表 `user_id` 和 `session_id` 索引创建成功 | 查看索引列表 | pending |