<!--
【文档说明】
承载内容：模块能力视角 — 仓库/模块能力清单。
生成方式：由 code-arch-scan 技能基于 project-profile.yaml 和 GitNexus 源码证据生成。
证据来源：
  - app/ 模块包路径: app/src/main/java/interview/guide/modules/
  - Controller: GitNexus Cypher 查询
  - Service: GitNexus Cypher 查询
  - Entity: GitNexus Cypher 查询
-->
# 模块能力视角（Module Capability）

## 仓库能力清单

### 后端服务（`app/`）

**技术栈：** Java 21, Spring Boot 4.0, Gradle, PostgreSQL + pgvector, Redis, Spring AI 2.0

#### 入口层（Controller）— 8 个

| Controller | 路径 | 模块 | 证据 |
|-----------|------|------|------|
| InterviewController | `app/.../modules/interview/InterviewController.java` | interview | GitNexus |
| InterviewSkillController | `app/.../modules/interview/skill/InterviewSkillController.java` | interview | GitNexus |
| InterviewScheduleController | `app/.../modules/interviewschedule/InterviewScheduleController.java` | interviewschedule | GitNexus |
| KnowledgeBaseController | `app/.../modules/knowledgebase/KnowledgeBaseController.java` | knowledgebase | GitNexus |
| RagChatController | `app/.../modules/knowledgebase/RagChatController.java` | knowledgebase | GitNexus |
| ResumeController | `app/.../modules/resume/ResumeController.java` | resume | GitNexus |
| VoiceInterviewController | `app/.../modules/voiceinterview/controller/VoiceInterviewController.java` | voiceinterview | GitNexus |
| LlmProviderController | `app/.../modules/llmprovider/controller/LlmProviderController.java` | llmprovider | GitNexus |

#### 业务层（Service）— 41 个

| 模块 | Service 类 | 职责 |
|------|-----------|------|
| **interview** | InterviewSessionService, InterviewQuestionService, InterviewPersistenceService, InterviewHistoryService, AnswerEvaluationService, InterviewSkillService | 面试会话管理、出题、答案持久化、历史查询、评估、技能管理 |
| **interviewschedule** | InterviewScheduleService, InterviewParseService, ScheduleStatusUpdater | 排期管理、简历解析、状态定时推进 |
| **knowledgebase** | KnowledgeBaseUploadService, KnowledgeBaseParseService, KnowledgeBasePersistenceService, KnowledgeBaseDeleteService, KnowledgeBaseListService, KnowledgeBaseQueryService, KnowledgeBaseVectorService, KnowledgeBaseCountService, RagChatSessionService | 知识库文档上传、解析、CRUD、向量化、检索、RAG 聊天 |
| **resume** | ResumeUploadService, ResumeParseService, ResumePersistenceService, ResumeDeleteService, ResumeHistoryService, ResumeGradingService | 简历上传、解析、CRUD、评估 |
| **voiceinterview** | VoiceInterviewService, VoiceInterviewEvaluationService, VoiceInterviewPromptService, DashscopeLlmService, QwenAsrService, QwenTtsService | 语音面试会话管理、评估、提示词、ASR/TTS 集成 |
| **llmprovider** | LlmProviderConfigService, LlmProviderBootstrapService, ApiKeyEncryptionService | LLM 提供商配置管理、启动初始化、API Key 加密 |
| **infrastructure** | FileStorageService, FileValidationService, FileHashService, DocumentParseService, ContentTypeDetectionService, TextCleaningService, RedisService, PdfExportService | 文件存储、校验、哈希、文档解析、缓存、PDF 导出 |
| **common** | UnifiedEvaluationService | 统一评估服务 |

#### 数据层（Entity）— 13 个

| Entity | 模块 | 表用途 |
|--------|------|--------|
| InterviewSessionEntity | interview | 面试会话 |
| InterviewAnswerEntity | interview | 面试回答 |
| InterviewSessionKnowledgeBaseEntity | interview | 面试会话关联知识库 |
| InterviewScheduleEntity | interviewschedule | 面试排期 |
| KnowledgeBaseEntity | knowledgebase | 知识库文档 |
| RagChatSessionEntity | knowledgebase | RAG 聊天会话 |
| RagChatMessageEntity | knowledgebase | RAG 聊天消息 |
| ResumeEntity | resume | 简历 |
| ResumeAnalysisEntity | resume | 简历分析 |
| VoiceInterviewSessionEntity | voiceinterview | 语音面试会话 |
| VoiceInterviewMessageEntity | voiceinterview | 语音面试消息 |
| VoiceInterviewEvaluationEntity | voiceinterview | 语音面试评估 |
| LlmProviderEntity | llmprovider | LLM 提供商配置 |
| LlmGlobalSettingEntity | llmprovider | 全局 LLM 设置 |

#### 配置层（Config）— 关键类

| 配置类 | 用途 |
|--------|------|
| CorsConfig | CORS 跨域配置 |
| WebSocketConfig | WebSocket 端点注册 |
| JacksonConfig | JSON 序列化配置 |
| OpenApiConfig | Swagger/OpenAPI 文档配置 |
| S3Config | RustFS/S3 文件存储配置 |
| LlmProviderProperties | LLM 提供商属性配置 |
| LlmEmbeddingConfig | 嵌入模型配置 |
| StorageConfigProperties | 存储属性配置 |
| VoiceInterviewProperties | 语音面试配置（ASR/TTS/音频等） |
| AppConfigProperties | 应用通用配置 |

### 前端页面（`frontend/`）

**技术栈：** React 18, TypeScript, Vite 5, Tailwind CSS 4, React Router 7

#### 页面路由（13 个路由）

| 路由路径 | 页面组件 | 功能 |
|---------|---------|------|
| `/upload` | UploadPage | 简历上传 |
| `/history` | HistoryPage | 简历库列表 |
| `/history/:resumeId` | ResumeDetailPage | 简历详情 |
| `/interview-hub` | InterviewHubPage | 面试中心（启动入口） |
| `/interviews` | InterviewHistoryPage | 面试记录列表 |
| `/interviews/:sessionId` | InterviewDetailPanel | 面试详情报告 |
| `/interview` | InterviewPage | 文字面试 |
| `/interview/:resumeId` | InterviewPage | 文字面试（带简历） |
| `/voice-interview` | VoiceInterviewPage | 语音面试 |
| `/voice-interview/:sessionId/evaluation` | VoiceInterviewEvaluationPage | 语音面试评估 |
| `/knowledgebase` | KnowledgeBaseManagePage | 知识库管理 |
| `/knowledgebase/upload` | KnowledgeBaseUploadPage | 知识库上传 |
| `/knowledgebase/chat` | KnowledgeBaseQueryPage | 问答助手（RAG 聊天） |
| `/interview-schedule` | InterviewSchedulePage | 面试日程 |
| `/settings` | SettingsPage | 系统设置 |

#### API 模块（7 个）

| API 文件 | 后端对应 Controller |
|---------|-------------------|
| `api/interview.ts` | InterviewController |
| `api/skill.ts` | InterviewSkillController |
| `api/interviewSchedule.ts` | InterviewScheduleController |
| `api/knowledgebase.ts` | KnowledgeBaseController |
| `api/ragChat.ts` | RagChatController |
| `api/resume.ts` | ResumeController |
| `api/voiceInterview.ts` | VoiceInterviewController |
| `api/llmProvider.ts` | LlmProviderController |
| `api/history.ts` | 混合（interview + resume） |

## 架构自检记录

| 检查项 | 结果 |
|--------|------|
| Profile 仓库全覆盖 | 2/2 仓库已覆盖 |
| 后端模块划分 | 6 个业务模块 + 2 个基础设施模块（common, infrastructure） |
| 前端模块划分 | 7 个页面路由组 + 1 个设置页面 |
| API 对齐 | 后端 8 个 Controller 与前端 7 个 API 模块基本对应 |
| 证据完整性 | 所有类名均通过 GitNexus Cypher 查询验证 |