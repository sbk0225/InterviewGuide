# QuestionBankController — 题库管理 REST API

## 基本信息

**原始接口**: `interview.guide.modules.questionbank.QuestionBankController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.questionbank.QuestionBankController`
**源文件**: `app/src/main/java/interview/guide/modules/questionbank/QuestionBankController.java`
**基路径**: `/api/question-bank`
**业务描述**: 收藏题目、标签管理、笔记管理（14 个端点）

## 用户来源约定

- 所有接口的 `userId` **不显式传参**，由 `currentUserId()` 从请求头 `X-User-Id` 读取（与 `RateLimitAspect` 一致），缺失/非法回退 `DEFAULT_USER_ID=0L`。
- 后续接入鉴权后改为从 SecurityContext / 登录上下文获取。

## 端点清单

| 方法 | 路径 | 业务 | 入参 |
|------|------|------|------|
| POST | `/collect` | 收藏题目 | `CollectQuestionRequest`（sessionId, questionIndex, tags, note） |
| DELETE | `/{id}` | 取消收藏 | `id` |
| GET | `/` | 分页查询收藏列表 | `page, size, category, tags, scoreMin, scoreMax` |
| GET | `/{id}` | 获取题目详情 | `id` |
| GET | `/by-session` | 按会话+题目索引查收藏状态 | `sessionId, questionIndex` |
| DELETE | `/by-session/{sessionId}` | 按会话删除收藏（审计/清理） | `sessionId` |
| PUT | `/{id}/note` | 更新笔记 | `id, UpdateNoteRequest.note` |
| DELETE | `/{id}/note` | 删除笔记 | `id` |
| GET | `/tags` | 获取标签列表 | - |
| POST | `/tags` | 创建标签 | `TagActionRequest.name` |
| PUT | `/tags/{id}` | 重命名标签 | `id, TagActionRequest.name` |
| POST | `/tags/merge` | 合并标签 | `MergeTagsRequest(sourceTagId, targetTagId)` |
| DELETE | `/tags/{id}` | 删除标签 | `id` |
| POST | `/{id}/tags` | 为题目添加标签 | `id, TagActionRequest.tagName` |
| DELETE | `/{id}/tags/{tagName}` | 移除题目标签 | `id, tagName` |

## 依赖 Service

- `QuestionBankService`（收藏 CRUD、列表、详情）
- `QuestionBankNoteService`（笔记管理）
- `QuestionBankTagService`（标签 CRUD、合并、题目标签）

## 返回格式

统一 `Result<T>` 包装；分页返回 `Page<QuestionBankDTO>`。错误复用通用错误码（1xxx）与面试模块错误码（3xxx），无独立错误码段。

<!-- 来源：harvest-2026-08-13.md，导入日期：2026-08-13 -->
