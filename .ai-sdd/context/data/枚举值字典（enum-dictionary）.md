<!--
【文档说明】
承载内容：枚举值字典，承载状态码、类型码、配置编码、来源证据和使用注意事项。
适用范围：需求理解、数据设计、后端编码、DAO/BO 实现和验证阶段使用。
填充指引：由数据库字典、DDL、BO/.bo、DAO、枚举常量、配置表、GitNexus 和 context-update 补充；字段事实必须带来源，避免臆造。
加载建议：命中表、字段、枚举、数据归属、主数据源、状态流转或落库方案时加载。
-->
# 枚举值字典（Enum Dictionary）

> 本文用于维护项目枚举事实。新增枚举必须记录来源，不能根据字段名自行推断取值。

---

## 一、枚举维护规则

| 项 | 要求 |
|----|------|
| 来源 | 常量类、配置表、数据库字典、接口文档、需求确认 |
| 命名 | 记录业务名、代码标识、字段名和中文含义 |
| 适用范围 | 说明适用表、接口、页面或业务场景 |
| 冲突处理 | 同一值不同含义时记录上下文和裁决 |
| 更新方式 | 由 context-update 同步常量、配置表和字段字典 |

---

## 二、通用枚举模板

| 枚举名称 | 枚举标识 | 值 | 含义 | 适用表/字段 | 来源 |
|---------|---------|-----|------|-------------|------|
| RAG 聊天消息类型 | MessageType | USER | 用户消息 | `rag_chat_messages.type` | `RagChatMessageEntity.java` |
| RAG 聊天消息类型 | MessageType | ASSISTANT | AI 回答 | `rag_chat_messages.type` | `RagChatMessageEntity.java` |
| RAG 聊天会话状态 | SessionStatus | ACTIVE | 活跃会话 | `rag_chat_sessions.status` | `RagChatSessionEntity.java` |
| RAG 聊天会话状态 | SessionStatus | ARCHIVED | 已归档 | `rag_chat_sessions.status` | `RagChatSessionEntity.java` |
| 异步任务状态 | AsyncTaskStatus | PENDING | 待处理 | 异步任务通用 | `AsyncTaskStatus.java` |
| 异步任务状态 | AsyncTaskStatus | PROCESSING | 处理中 | 异步任务通用 | `AsyncTaskStatus.java` |
| 异步任务状态 | AsyncTaskStatus | COMPLETED | 完成 | 异步任务通用 | `AsyncTaskStatus.java` |
| 异步任务状态 | AsyncTaskStatus | FAILED | 失败 | 异步任务通用 | `AsyncTaskStatus.java` |
| 知识库向量化状态 | VectorStatus | PENDING | 待处理 | `knowledge_base_entities.vector_status` | `VectorStatus.java` |
| 知识库向量化状态 | VectorStatus | PROCESSING | 处理中 | `knowledge_base_entities.vector_status` | `VectorStatus.java` |
| 知识库向量化状态 | VectorStatus | COMPLETED | 完成 | `knowledge_base_entities.vector_status` | `VectorStatus.java` |
| 知识库向量化状态 | VectorStatus | FAILED | 失败 | `knowledge_base_entities.vector_status` | `VectorStatus.java` |
| 题库预设标签 | QuestionBankPresetTag | TO_REVIEW | 待复习 | `question_bank_tags.name`，is_preset=true | PRD-面试问题收藏与题库管理.md §6.2 |
| 题库预设标签 | QuestionBankPresetTag | MASTERED | 已掌握 | `question_bank_tags.name`，is_preset=true | PRD-面试问题收藏与题库管理.md §6.2 |
| 题库预设标签 | QuestionBankPresetTag | IMPORTANT | 重点 | `question_bank_tags.name`，is_preset=true | PRD-面试问题收藏与题库管理.md §6.2 |
| 题库预设标签 | QuestionBankPresetTag | EASY_MISTAKE | 易错 | `question_bank_tags.name`，is_preset=true | PRD-面试问题收藏与题库管理.md §6.2 |
| 出题模式 | QuestionMode | PURE_LLM | 纯 LLM 出题 | 面试配置弹窗，出题模式选择 | PRD-面试问题收藏与题库管理.md §4.3 |
| 出题模式 | QuestionMode | FROM_BANK | 从题库出题 | 面试配置弹窗，出题模式选择 | PRD-面试问题收藏与题库管理.md §4.3 |
| 出题模式 | QuestionMode | HYBRID | 混合出题 | 面试配置弹窗，出题模式选择 | PRD-面试问题收藏与题库管理.md §4.3 |
| 题库题目类型 | question_type | GENERAL | 通用题型（当前默认值） | `question_bank.question_type` | QuestionBankEntity / DDL design.md §10 |
| 默认出题模式常量 | CommonConstants.QUESTION_MODE | llm_only | 默认纯 LLM 出题（向后兼容） | 创建面试会话出题模式 | `CommonConstants.java` |

---

## 三、状态类枚举

| 对象 | 字段/表 | 值 | 含义 | 是否终态 | 来源 |
|------|--------|-----|------|----------|------|
| 文字面试会话 | `interview_sessions.status` | CREATED | 已创建 | 否 | `InterviewSessionEntity.java` |
| 文字面试会话 | `interview_sessions.status` | IN_PROGRESS | 面试进行中 | 否 | `InterviewSessionEntity.java` |
| 文字面试会话 | `interview_sessions.status` | COMPLETED | 面试已完成 | 否 | `InterviewSessionEntity.java` |
| 文字面试会话 | `interview_sessions.status` | EVALUATED | 已生成评估报告 | 是 | `InterviewSessionEntity.java` |
| 面试排期 | `interview_schedules.status` | PENDING | 待面试 | 否 | `InterviewStatus.java` |
| 面试排期 | `interview_schedules.status` | COMPLETED | 已完成 | 是 | `InterviewStatus.java` |
| 面试排期 | `interview_schedules.status` | CANCELLED | 已取消 | 是 | `InterviewStatus.java` |
| 面试排期 | `interview_schedules.status` | RESCHEDULED | 已重新排期 | 是 | `InterviewStatus.java` |
| 语音面试会话 | `voice_interview_sessions.status` | IN_PROGRESS | 进行中 | 否 | `VoiceInterviewSessionStatus.java` |
| 语音面试会话 | `voice_interview_sessions.status` | PAUSED | 已暂停 | 否 | `VoiceInterviewSessionStatus.java` |
| 语音面试会话 | `voice_interview_sessions.status` | COMPLETED | 已完成 | 是 | `VoiceInterviewSessionStatus.java` |
| 语音面试会话 | `voice_interview_sessions.status` | FAILED | 失败 | 是 | `VoiceInterviewSessionStatus.java` |

**状态转换关系：**

- **文字面试会话**：CREATED → IN_PROGRESS → COMPLETED → EVALUATED
- **面试排期**：PENDING → COMPLETED / CANCELLED / RESCHEDULED
- **语音面试会话**：IN_PROGRESS ↔ PAUSED → COMPLETED / FAILED

状态类枚举必须说明允许转换关系，复杂状态机应同步更新业务规则文档。

---

## 四、类型类枚举

| 枚举名称 | 字段/表 | 值 | 含义 | 使用场景 |
|---------|--------|-----|------|----------|
| 错误码 | - | 1xxx | 通用错误（参数、鉴权、资源、服务端） | 全局异常处理 |
| 错误码 | - | 2xxx | 简历模块错误 | `ResumeController`/`ResumeService` |
| 错误码 | - | 3xxx | 面试模块错误 | `InterviewController`/`InterviewSessionService` |
| 错误码 | - | 4xxx | 存储模块错误 | `FileStorageService` |
| 错误码 | - | 5xxx | 导出模块错误 | `PdfExportService` |
| 错误码 | - | 6xxx | 知识库模块错误 | `KnowledgeBaseController`/`KnowledgeBaseService` |
| 错误码 | - | 7xxx | AI 服务错误 | `LlmProviderRegistry`/`StructuredOutputInvoker` |
| 错误码 | - | 8xxx | 限流模块错误 | `RateLimitAspect` |
| 错误码 | - | 9xxx | 面试日程模块错误 | `InterviewScheduleController` |
| 错误码 | - | 10xxx | 语音面试模块错误 | `VoiceInterviewController` |

> **错误码复用约定**：question-bank（题库）模块**复用**通用错误码（1xxx：`BAD_REQUEST`/`NOT_FOUND`/`FORBIDDEN`）与面试模块错误码（3xxx：`INTERVIEW_SESSION_NOT_FOUND`/`INTERVIEW_QUESTION_NOT_FOUND`），**未分配独立错误码段**。若题库错误码增长，建议分配独立段（如 11xxx）。来源：QuestionBankService/QuestionBankTagService。

---

## 五、场景与服务编码

| 编码类型 | 格式规则 | 生成/配置方式 | 使用位置 | 示例 |
|---------|---------|---------------|----------|------|
| HTTP 状态码 | 标准 HTTP 状态码 | `CommonConstants.StatusCode` 常量 | Controller 响应 | `200`(成功), `400`(参数错误), `500`(服务端错误) |
| 业务错误码 | 模块前缀 + 序号 | `ErrorCode` 枚举 | `GlobalExceptionHandler` 统一返回 | `3001`(面试会话不存在), `7001`(AI 服务不可用) |
| 面试主题 ID | 英文小写连字符 | `InterviewSkillProperties` 预设 | 创建面试会话时选择 | `java-backend`, `python` |
| 异步任务 Stream Key | 模块:动作:stream | `AsyncTaskStreamConstants` 常量 | Redis Stream 异步任务 | `resume:analyze:stream`, `interview:evaluate:stream` |
| RAG 查询模式 | 配置属性 | `KnowledgeBaseQueryProperties` | 知识库检索参数 | `topkShort=20`, `minScore=0.28` |

---

## 六、使用注意

| 风险 | 要求 |
|------|------|
| 枚举缺失 | 标记待确认，不要编造默认值 |
| 字段复用 | 同名字段在不同表/接口中可能含义不同 |
| 历史兼容 | 修改枚举前确认存量数据和调用方 |
| 展示文案 | 后端枚举含义和前端展示文案可分开维护 |
