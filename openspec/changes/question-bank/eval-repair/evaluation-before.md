# Evaluation Before：question-bank

## 核对维度概览

| ID | 维度 | 状态 | 原因 |
|----|------|------|------|
| B1 | 需求覆盖 | pass | 所有 specs 需求点已实现 |
| B2 | 规格与契约 | warning | 3 处接口 URL 路径与 contracts.md 不一致 |
| B3 | 设计 Trace 与 tasks | pass | 所有 D-* Trace 已落地 |
| B4 | 原型遵循 | not_applicable | 无原型 |
| P1 | 代码模式校准 | pass | 代码模式未命中（项目无此分类） |
| P2 | playbook 边界 | not_applicable | 无 playbook |
| O1 | OUTBOUND 出站 body 字段契约 | not_applicable | 无 OUTBOUND 调用 |
| E1 | 架构与分层 | pass | 遵循 Controller-Service-Repository 分层 |
| E2 | 健壮性与边界 | warning | toDTOWithCount 标签统计逻辑有误 |
| E3 | 验证与产物 | warning | 测试为骨架代码（TODO 未实现） |

---

## Findings

### F001：标签统计逻辑错误（minor）

| 字段 | 值 |
|------|-----|
| severity | minor |
| category | E2 |
| evidence | `QuestionBankTagService.java` 第 289 行 `toDTOWithCount()` 方法 |
| issue | `toDTOWithCount()` 使用 `countByUserId(entity.getUserId())` 统计用户所有收藏题目数，而非含有该标签的题目数。`questionCount` 字段本意是展示该标签被多少题目使用，当前逻辑错误地返回用户总收藏数。 |
| repair_hint | 改为统计 `question_bank` 表中 `tags` 数组包含该标签名的记录数。可使用 `findByUserIdAndTag` 的 count query 或新增 `@Query("SELECT count(*) FROM question_bank WHERE userId=:userId AND :tagName=ANY(tags)")` 方法 |
| evidence_chain | contracts.md §3.2 `question_bank_tags` 表无 `questionCount` 字段 → design.md §6.3.4 前端类型 `QuestionBankTag.questionCount` → 源码 `QuestionBankTagService.toDTOWithCount()` 使用了错误的统计方法 |

### F002：合并标签接口 URL 与 contracts 不一致（minor）

| 字段 | 值 |
|------|-----|
| severity | minor |
| category | B2 |
| evidence | contracts.md §2.2 第 4 行 vs `QuestionBankController.java` 第 170 行 |
| issue | contracts.md 规定 `POST /api/question-bank/tags/{sourceId}/merge`，实际实现为 `POST /api/question-bank/tags/merge` 加请求体 `MergeTagsRequest { sourceTagId, targetTagId }`。前后端已对齐，但与 contracts.md 不一致。 |
| repair_hint | 同步更新 contracts.md 中的 URL 描述以匹配实际实现 |
| evidence_chain | contracts.md §2.2 mergeTags 行 → `QuestionBankController.java` L170 → `questionBank.ts` L126 |

### F003：按会话查询收藏接口 URL 与 contracts 不一致（minor）

| 字段 | 值 |
|------|-----|
| severity | minor |
| category | B2 |
| evidence | contracts.md §2.1 第 5 行 vs `QuestionBankController.java` 第 47 行 |
| issue | contracts.md 规定 `GET /api/question-bank/check?sessionId=&questionIndex=`，实际实现为 `GET /api/question-bank/by-session?sessionId=&questionIndex=`。前后端已对齐，但与 contracts.md 不一致。 |
| repair_hint | 同步更新 contracts.md 中的 URL 描述以匹配实际实现 |
| evidence_chain | contracts.md §2.1 check 行 → `QuestionBankController.java` L47 → `questionBank.ts` L78 |

### F004：移除题目标签接口 URL 与 contracts 不一致（minor）

| 字段 | 值 |
|------|-----|
| severity | minor |
| category | B2 |
| evidence | contracts.md §2.1 第 9 行 vs `QuestionBankController.java` 第 202 行 |
| issue | contracts.md 规定 `DELETE /api/question-bank/{id}/tags` 加 query 参数 `tagName`，实际实现为 `DELETE /api/question-bank/{id}/tags/{tagName}` 加路径变量。前后端已对齐，但与 contracts.md 不一致。 |
| repair_hint | 同步更新 contracts.md 中的 URL 描述以匹配实际实现 |
| evidence_chain | contracts.md §2.1 removeTagFromQuestion 行 → `QuestionBankController.java` L202 → `questionBank.ts` L147 |

### F005：测试为骨架代码，未实现具体测试（minor）

| 字段 | 值 |
|------|-----|
| severity | minor |
| category | E3 |
| evidence | `.ai-sdd/artifacts/changes/question-bank/test-sources/app/` 下 6 个 Java 测试文件 |
| issue | 6 个测试类的所有测试方法均为 `// TODO: implement` 骨架代码，未填充具体 Mock 逻辑。测试报告 `test-report-summary.md` 标注为 `skeleton`。 |
| repair_hint | 填充具体 Mock 测试逻辑，覆盖主流程、参数校验、异常场景 |
| evidence_chain | tasks.md T-A.1 ~ T-A.6 → 测试骨架文件 → test-report-summary.md |