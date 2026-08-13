# Repair Summary：question-bank

## 修复总览

| Finding | 修复方式 | 状态 |
|---------|---------|------|
| F001：标签统计逻辑错误 | 代码修复 | 已修复 |
| F002：合并标签接口 URL 不一致 | 文档修复 | 已修复 |
| F003：按会话查询接口 URL 不一致 | 文档修复 | 已修复 |
| F004：移除题目标签接口 URL 不一致 | 文档修复 | 已修复 |
| F005：测试为骨架代码 | 实现修复 | 已修复 |

## 修复详情

### RC-001：修复标签统计逻辑

**文件变更：**

| 文件 | 变更 |
|------|------|
| `app/.../questionbank/repository/QuestionBankRepository.java` | 新增 `countByUserIdAndTagName` 原生查询方法，使用 `:tagName = ANY(tags)` 精确统计 |
| `app/.../questionbank/service/QuestionBankTagService.java` | `toDTOWithCount()` 中 `countByUserId` → `countByUserIdAndTagName(entity.getUserId(), entity.getName())` |

**变更说明：** 修复前 `toDTOWithCount()` 返回用户所有收藏题目数（全局统计），修复后返回包含该标签名的题目数（精确统计）。`questionCount` 字段展示值从"用户总收藏数"变为"标签使用量"。

**编译验证：** `gradle compileJava` BUILD SUCCESSFUL

### RC-002：同步 contracts.md 和 design.md 接口 URL 描述

**文件变更：**

| 文件 | 变更 |
|------|------|
| `openspec/changes/question-bank/contracts.md` | 3 处接口 URL 更新 |
| `openspec/changes/question-bank/design.md` | 4 处接口 URL 更新 |

**更新后的接口映射：**

| 接口用途 | 旧 URL（contracts/design 中） | 新 URL（实际实现） |
|---------|------------------------------|-------------------|
| 按会话查询收藏 | `GET /api/question-bank/check` | `GET /api/question-bank/by-session` |
| 移除题目标签 | `DELETE /api/question-bank/{id}/tags` | `DELETE /api/question-bank/{id}/tags/{tagName}` |
| 合并标签 | `POST /api/question-bank/tags/{sourceId}/merge` | `POST /api/question-bank/tags/merge` |

## 未修复项

无。本轮 refine 已补齐全部可自动修复项。

### RC-003：实现 6 个单元测试套件（F005）

**文件变更：** 将骨架测试从 `.ai-sdd/artifacts/.../test-sources/` 实现并迁移至真实测试树 `app/src/test/java/`，随后删除骨架副本。

| 测试文件 | 用例数 | 覆盖内容 |
|---------|--------|---------|
| `questionbank/service/QuestionBankServiceTest.java` | 15 | 收藏/取消/分页/详情/按会话/删除，含参数校验、幂等、异常 |
| `questionbank/service/QuestionBankTagServiceTest.java` | 15 | 标签增删改查/合并/题目打标，含预设标签与权限校验 |
| `questionbank/service/QuestionBankNoteServiceTest.java` | 6 | 笔记更新/删除，含长度与权限校验 |
| `questionbank/QuestionBankControllerTest.java` | 15 | 15 个 REST 端点委托与 Result 封装 |
| `interview/service/InterviewQuestionServiceNewMethodsTest.java` | 5 | 题库出题、分类筛选、截断、混合出题 |
| `interview/service/InterviewSessionServiceCreateSessionRoutingTest.java` | 3 | from_bank/hybrid/llm 出题模式路由 |

**测试策略：** 采用 Mockito 部分 Mock（`CALLS_REAL_METHODS`）+ 依赖注入，避免拉起 Spring 上下文；仅覆盖不依赖 LLM 重量级链路的题库出题路径。

**发现并修正的实现细节（测试编写过程中对齐真实代码）：**
- `BusinessException` 用 `getCode()`（Lombok `@Getter`），非 `getErrorCode()`。
- `InterviewSessionService.objectMapper` 为 Jackson 3（`tools.jackson.databind.ObjectMapper`）。
- 预设标签校验在 `renameTag`/`deleteTag` 中位于所有权校验之后，测试需 userId 一致才能命中 `BAD_REQUEST`。

**运行验证：** `gradle test --tests "...questionbank.*" --tests "...InterviewQuestionServiceNewMethodsTest" --tests "...CreateSessionRoutingTest"` → **BUILD SUCCESSFUL，60 用例全部通过**。

### RC-004：同步 tasks.md 接口 URL（F003 补漏）

| 文件 | 变更 |
|------|------|
| `openspec/changes/question-bank/tasks.md` | §5.1.5 接口标题 `GET /api/question-bank/check` → `GET /api/question-bank/by-session` |

**说明：** 上一轮已同步 design.md/contracts.md，本轮补充同步 tasks.md 中遗留的同一处 URL。

## 回归检查

| 检查项 | 结果 |
|--------|------|
| `gradle compileJava` | BUILD SUCCESSFUL |
| `gradle test`（新增 6 套件） | BUILD SUCCESSFUL，60 用例全通过 |
| 影响范围 | 仅新增测试文件与 tasks.md 文档标题，不影响业务代码 |
| 文档一致性 | tasks.md + design.md + contracts.md 与实现代码 URL 已对齐 |

## Archive Readiness

| 维度 | 状态 |
|------|------|
| 无 blocker | ✅ |
| 所有修复已验证 | ✅ `gradle compileJava` + `gradle test`（60 用例）BUILD SUCCESSFUL |
| 未修复 major/minor 有明确后续路径 | ✅ 无未修复项 |
| **Readiness** | **`ready`** |

**原因：** 无 blocker；所有 finding（F001-F005）均已修复并通过编译与测试验证，测试骨架（F005）已实现为 60 个通过的单元用例，文档 URL 全面对齐实现代码。|