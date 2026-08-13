# Evaluation After：question-bank

## Resolved Findings

### R001：标签统计逻辑错误（F001）

| 字段 | 值 |
|------|-----|
| category | E2 |
| evidence | `QuestionBankTagService.toDTOWithCount()` 第 289 行 |
| 修复 | `countByUserId` → `countByUserIdAndTagName(entity.getUserId(), entity.getName())` |
| 验证 | `gradle compileJava` BUILD SUCCESSFUL；`questionCount` 字段改从 `countByUserIdAndTagName` 原生查询精确统计 |

### R002：合并标签接口 URL 不一致（F002）

| 字段 | 值 |
|------|-----|
| category | B2 |
| 修复 | contracts.md 和 design.md 中 `POST /api/question-bank/tags/{sourceId}/merge` → `POST /api/question-bank/tags/merge` |
| 验证 | 视觉检查文档一致性 |

### R003：按会话查询接口 URL 不一致（F003）

| 字段 | 值 |
|------|-----|
| category | B2 |
| 修复 | contracts.md 和 design.md 中 `GET /api/question-bank/check` → `GET /api/question-bank/by-session` |
| 验证 | 视觉检查文档一致性 |

### R004：移除题目标签接口 URL 不一致（F004）

| 字段 | 值 |
|------|-----|
| category | B2 |
| 修复 | contracts.md 中 `DELETE /api/question-bank/{id}/tags` 加 query → `DELETE /api/question-bank/{id}/tags/{tagName}` 加 path |
| 验证 | 视觉检查文档一致性 |

---

### R005：测试骨架代码已填充（F005）

| 字段 | 值 |
|------|-----|
| category | E3 |
| 修复 | 6 个测试套件已实现并迁移至 `app/src/test/java/`，删除骨架副本 |
| 验证 | `gradle test` BUILD SUCCESSFUL，60 用例全部通过 |

### R006：tasks.md 按会话查询 URL 补同步（F003 补漏）

| 字段 | 值 |
|------|-----|
| category | B2 |
| 修复 | tasks.md §5.1.5 接口标题 `GET /api/question-bank/check` → `GET /api/question-bank/by-session` |
| 验证 | 视觉检查文档一致性 |

---

## New Findings

无修复引入的新问题。

---

## Check Results

| ID | 维度 | 状态 | 说明 |
|----|------|------|------|
| B1 | 需求覆盖 | pass | 需求覆盖：收藏、题库管理、标签管理、题库出题、混合出题、题目笔记均已实现 |
| B2 | 规格与契约 | pass | 3 处接口 URL 不一致已修复，tasks.md + contracts.md + design.md 已对齐实现 |
| B3 | 设计 Trace 与 tasks | pass | 所有 D-* Trace 已落地（D1-D6），tasks 完成证据匹配 |
| B4 | 原型遵循 | not_applicable | 无原型 |
| P1 | 代码模式校准 | pass | 代码模式未命中（项目无此分类），记录为"代码模式：未命中" |
| P2 | playbook 边界 | not_applicable | 无 playbook |
| O1 | OUTBOUND 出站 body 字段契约 | not_applicable | 无 OUTBOUND 调用 |
| E1 | 架构与分层 | pass | 遵循 Controller-Service-Repository 分层，依赖方向正确 |
| E2 | 健壮性与边界 | pass | 标签统计逻辑已修复（F001），其他边界正常 |
| E3 | 验证与产物 | pass | 6 个测试套件已实现，60 用例全部通过 |

---

## Code Pattern Calibration

| 模式项 | 评估 | 说明 |
|--------|------|------|
| 代码模式 | 未命中 | 项目 `.ai-sdd/context/system/代码模式（code-patterns）/` 无适用分类 |
| 日志规范 | ✓ | 各 Service 方法均有 `log.info`/`log.warn` 日志 |
| 异常处理 | ✓ | 使用 `BusinessException` + `GlobalExceptionHandler` 统一处理 |
| 事务控制 | ✓ | 关键方法使用 `@Transactional` 注解 |
| 权限隔离 | ✓ | 数据查询按 `userId` 过滤，用户间数据隔离 |