<!--
【文档说明】
承载内容：API 接口目录概览，按模块分组列出后端所有公开接口。
内容来源：GitNexus 代码扫描，经源码确认。
适用范围：设计、任务拆分和编码阶段用于查找可复用 API。
加载建议：命中 API 复用、接口契约、方法签名或调用约束时加载。
-->

# API 接口目录概览

> 本文档汇总后端服务（app）全部公开接口，按模块分组，提供接口名→方法→用途速查。

---

## 模块：面试（interview）

### 控制器层

| 接口 | 文件 | 方法数 | 主要方法 |
|------|------|--------|----------|
| InterviewController | `app/.../interview/InterviewController.java` | 11 | createSession, listSessions, getSession, getCurrentQuestion, submitAnswer, getReport, findUnfinishedSession, saveAnswer, completeInterview, getInterviewDetail, exportInterviewPdf, deleteInterview |

### 服务层

| 接口 | 文件 | 主要方法 |
|------|------|---------|
| InterviewSessionService | `app/.../interview/service/InterviewSessionService.java` | createSession, getSession, findUnfinishedSession, submitAnswer, saveAnswer, completeInterview, generateReport |
| InterviewQuestionService | `app/.../interview/service/InterviewQuestionService.java` | 出题相关 |
| InterviewPersistenceService | `app/.../interview/service/InterviewPersistenceService.java` | 持久化操作 |
| InterviewHistoryService | `app/.../interview/service/InterviewHistoryService.java` | 历史记录 |
| InterviewSkillService | `app/.../interview/skill/InterviewSkillService.java` | 技能相关 |

---

## 模块：面试安排（interviewschedule）

### 控制器层

| 接口 | 文件 | 方法数 |
|------|------|--------|
| InterviewScheduleController | `app/.../interviewschedule/InterviewScheduleController.java` | - |
| InterviewSkillController | `app/.../interview/skill/InterviewSkillController.java` | - |

### 服务层

| 接口 | 文件 | 说明 |
|------|------|------|
| InterviewScheduleService | `app/.../interviewschedule/service/InterviewScheduleService.java` | 面试安排逻辑 |
| InterviewParseService | `app/.../interviewschedule/service/InterviewParseService.java` | 解析服务 |

---

## 模块：知识库（knowledgebase）

### 控制器层

| 接口 | 文件 | 说明 |
|------|------|------|
| KnowledgeBaseController | `app/.../knowledgebase/KnowledgeBaseController.java` | 知识库 CRUD |
| RagChatController | `app/.../knowledgebase/RagChatController.java` | RAG 对话 |

### 服务层

| 接口 | 文件 | 说明 |
|------|------|------|
| KnowledgeBaseUploadService | `app/.../knowledgebase/service/KnowledgeBaseUploadService.java` | 上传与向量化 |
| KnowledgeBaseListService | `app/.../knowledgebase/service/KnowledgeBaseListService.java` | 列表查询 |
| KnowledgeBaseCountService | `app/.../knowledgebase/service/KnowledgeBaseCountService.java` | 计数统计 |
| KnowledgeBaseDeleteService | `app/.../knowledgebase/service/KnowledgeBaseDeleteService.java` | 删除管理 |
| KnowledgeBaseParseService | `app/.../knowledgebase/service/KnowledgeBaseParseService.java` | 文档解析 |
| KnowledgeBasePersistenceService | `app/.../knowledgebase/service/KnowledgeBasePersistenceService.java` | 持久化 |
| VectorRepository | `app/.../knowledgebase/repository/VectorRepository.java` | 向量检索 |

---

## 模块：LLM 供应商（llmprovider）

### 控制器层

| 接口 | 文件 | 说明 |
|------|------|------|
| LlmProviderController | `app/.../llmprovider/controller/LlmProviderController.java` | 供应商管理 |

### 服务层

| 接口 | 文件 | 说明 |
|------|------|------|
| LlmProviderConfigService | `app/.../llmprovider/service/LlmProviderConfigService.java` | 配置管理 |
| LlmProviderBootstrapService | `app/.../llmprovider/service/LlmProviderBootstrapService.java` | 启动加载 |
| ApiKeyEncryptionService | `app/.../llmprovider/service/ApiKeyEncryptionService.java` | 密钥加密 |

---

## 模块：简历（resume）

### 控制器层

| 接口 | 文件 | 说明 |
|------|------|------|
| ResumeController | `app/.../resume/ResumeController.java` | 简历管理 |

### 服务层

| 接口 | 文件 | 说明 |
|------|------|------|
| ResumeParseService | `app/.../resume/service/ResumeParseService.java` | 简历解析 |
| ResumeGradingService | `app/.../resume/service/ResumeGradingService.java` | 简历评分 |

---

## 模块：语音面试（voiceinterview）

### 控制器层

| 接口 | 文件 | 说明 |
|------|------|------|
| VoiceInterviewController | `app/.../voiceinterview/controller/VoiceInterviewController.java` | 语音面试 HTTP 接口 |

### WebSocket

| 接口 | 文件 | 说明 |
|------|------|------|
| VoiceInterviewWebSocketHandler | `app/.../voiceinterview/handler/VoiceInterviewWebSocketHandler.java` | WebSocket 处理 |

### 服务层

| 接口 | 文件 | 说明 |
|------|------|------|
| VoiceInterviewService | `app/.../voiceinterview/service/VoiceInterviewService.java` | 核心业务逻辑 |
| VoiceInterviewEvaluationService | `app/.../voiceinterview/service/VoiceInterviewEvaluationService.java` | 评估服务 |
| VoiceInterviewPromptService | `app/.../voiceinterview/service/VoiceInterviewPromptService.java` | Prompt 管理 |

---

## 模块：通用能力（common）

### 服务层

| 接口 | 文件 | 说明 |
|------|------|------|
| UnifiedEvaluationService | `app/.../common/evaluation/UnifiedEvaluationService.java` | 统一评估引擎 |

### 基础设施

| 接口 | 文件 | 说明 |
|------|------|------|
| FileStorageService | `app/.../infrastructure/file/FileStorageService.java` | 文件存储 |
| TextCleaningService | `app/.../infrastructure/file/TextCleaningService.java` | 文本清洗 |
| DocumentParseService | `app/.../infrastructure/file/DocumentParseService.java` | 文档解析 |
| PdfExportService | `app/.../infrastructure/export/PdfExportService.java` | PDF 导出 |