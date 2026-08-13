# Service 层 API Drilldown 索引

> 业务逻辑层，被 Controller 调用，实现核心业务逻辑。

## 索引

| 方法名 | 原始接口 | 业务描述 | 源文件 | 文档 |
|--------|---------|----------|--------|------|
| uploadResume | `FileStorageService` | 上传简历文件到 S3 存储 | `app/src/main/java/.../FileStorageService.java` | [链接](interview.guide.infrastructure.file.FileStorageService/uploadResume.md) |
| uploadKnowledgeBase | `FileStorageService` | 上传知识库文件到 S3 存储 | `app/src/main/java/.../FileStorageService.java` | [链接](interview.guide.infrastructure.file.FileStorageService/uploadKnowledgeBase.md) |
| downloadFile | `FileStorageService` | 从 S3 下载文件 | `app/src/main/java/.../FileStorageService.java` | [链接](interview.guide.infrastructure.file.FileStorageService/downloadFile.md) |
| deleteFile | `FileStorageService` | 从 S3 删除文件 | `app/src/main/java/.../FileStorageService.java` | [链接](interview.guide.infrastructure.file.FileStorageService/deleteFile.md) |
| getFileUrl | `FileStorageService` | 获取文件访问 URL | `app/src/main/java/.../FileStorageService.java` | [链接](interview.guide.infrastructure.file.FileStorageService/getFileUrl.md) |
| answerQuestion | `KnowledgeBaseQueryService` | 知识库 RAG 问答 | `app/src/main/java/.../KnowledgeBaseQueryService.java` | [链接](interview.guide.modules.knowledgebase.service.KnowledgeBaseQueryService/answerQuestion.md) |
| answerQuestionStream | `KnowledgeBaseQueryService` | 流式 RAG 问答 | `app/src/main/java/.../KnowledgeBaseQueryService.java` | [链接](interview.guide.modules.knowledgebase.service.KnowledgeBaseQueryService/answerQuestionStream.md) |
| createSession | `InterviewSessionService` | 创建面试会话 | `app/src/main/java/.../InterviewSessionService.java` | [链接](interview.guide.modules.interview.service.InterviewSessionService/createSession.md) |
| getSession | `InterviewSessionService` | 获取面试会话信息 | `app/src/main/java/.../InterviewSessionService.java` | [链接](interview.guide.modules.interview.service.InterviewSessionService/getSession.md) |
| submitAnswer | `InterviewSessionService` | 提交面试答案 | `app/src/main/java/.../InterviewSessionService.java` | [链接](interview.guide.modules.interview.service.InterviewSessionService/submitAnswer.md) |
| completeInterview | `InterviewSessionService` | 提前交卷 | `app/src/main/java/.../InterviewSessionService.java` | [链接](interview.guide.modules.interview.service.InterviewSessionService/completeInterview.md) |
| generateReport | `InterviewSessionService` | 生成面试评估报告 | `app/src/main/java/.../InterviewSessionService.java` | [链接](interview.guide.modules.interview.service.InterviewSessionService/generateReport.md) |
| evaluateInterview | `AnswerEvaluationService` | 评估面试回答 | `app/src/main/java/.../AnswerEvaluationService.java` | [链接](interview.guide.modules.interview.service.AnswerEvaluationService/evaluateInterview.md) |
| buildEvaluationKnowledgeContext | `UnifiedEvaluationService` | 构建评估知识上下文 | `app/src/main/java/.../UnifiedEvaluationService.java` | [链接](interview.guide.common.evaluation.UnifiedEvaluationService/buildEvaluationKnowledgeContext.md) |
| evaluateAnswer | `UnifiedEvaluationService` | 统一评估答案 | `app/src/main/java/.../UnifiedEvaluationService.java` | [链接](interview.guide.common.evaluation.UnifiedEvaluationService/evaluateAnswer.md) |
| getStreamAnswer | `RagChatSessionService` | 流式 RAG 问答 | `app/src/main/java/.../RagChatSessionService.java` | [链接](interview.guide.modules.knowledgebase.service.RagChatSessionService/getStreamAnswer.md) |
| listSessions | `RagChatSessionService` | 获取 RAG 会话列表 | `app/src/main/java/.../RagChatSessionService.java` | [链接](interview.guide.modules.knowledgebase.service.RagChatSessionService/listSessions.md) |
| createSession | `RagChatSessionService` | 创建 RAG 会话 | `app/src/main/java/.../RagChatSessionService.java` | [链接](interview.guide.modules.knowledgebase.service.RagChatSessionService/createSession.md) |
| deleteSession | `RagChatSessionService` | 删除 RAG 会话 | `app/src/main/java/.../RagChatSessionService.java` | [链接](interview.guide.modules.knowledgebase.service.RagChatSessionService/deleteSession.md) |
| createSession | `VoiceInterviewService` | 创建语音面试会话 | `app/src/main/java/.../VoiceInterviewService.java` | [链接](interview.guide.modules.voiceinterview.service.VoiceInterviewService/createSession.md) |
| endSession | `VoiceInterviewService` | 结束语音面试 | `app/src/main/java/.../VoiceInterviewService.java` | [链接](interview.guide.modules.voiceinterview.service.VoiceInterviewService/endSession.md) |
| getEvaluation | `VoiceInterviewEvaluationService` | 获取语音面试评估 | `app/src/main/java/.../VoiceInterviewEvaluationService.java` | [链接](interview.guide.modules.voiceinterview.service.VoiceInterviewEvaluationService/getEvaluation.md) |
| uploadKnowledgeBase | `KnowledgeBaseUploadService` | 上传知识库文件 | `app/src/main/java/.../KnowledgeBaseUploadService.java` | [链接](interview.guide.modules.knowledgebase.service.KnowledgeBaseUploadService/uploadKnowledgeBase.md) |
| listProviders | `LlmProviderConfigService` | 列出 LLM 供应商 | `app/src/main/java/.../LlmProviderConfigService.java` | [链接](interview.guide.modules.llmprovider.service.LlmProviderConfigService/listProviders.md) |
| updateProvider | `LlmProviderConfigService` | 更新 LLM 供应商 | `app/src/main/java/.../LlmProviderConfigService.java` | [链接](interview.guide.modules.llmprovider.service.LlmProviderConfigService/updateProvider.md) |
| testProvider | `LlmProviderConfigService` | 测试 LLM 供应商 | `app/src/main/java/.../LlmProviderConfigService.java` | [链接](interview.guide.modules.llmprovider.service.LlmProviderConfigService/testProvider.md) |
| listKnowledgeBases | `KnowledgeBaseListService` | 获取知识库列表 | `app/src/main/java/.../KnowledgeBaseListService.java` | [链接](interview.guide.modules.knowledgebase.service.KnowledgeBaseListService/listKnowledgeBases.md) |
| searchDocuments | `KnowledgeBaseListService` | 搜索知识库文档 | `app/src/main/java/.../KnowledgeBaseListService.java` | [链接](interview.guide.modules.knowledgebase.service.KnowledgeBaseListService/searchDocuments.md) |
| generateQuestions | `InterviewQuestionService` | 生成面试题目 | `app/src/main/java/.../InterviewQuestionService.java` | [链接](interview.guide.modules.interview.service.InterviewQuestionService/generateQuestions.md) |
| saveSession | `InterviewPersistenceService` | 保存面试会话 | `app/src/main/java/.../InterviewPersistenceService.java` | [链接](interview.guide.modules.interview.service.InterviewPersistenceService/saveSession.md) |
| findSession | `InterviewPersistenceService` | 查找面试会话 | `app/src/main/java/.../InterviewPersistenceService.java` | [链接](interview.guide.modules.interview.service.InterviewPersistenceService/findSession.md) |
| create | `InterviewScheduleService` | 创建面试安排 | `app/src/main/java/.../InterviewScheduleService.java` | [链接](interview.guide.modules.interviewschedule.InterviewScheduleService/create.md) |
| listSchedules | `InterviewScheduleService` | 获取面试安排列表 | `app/src/main/java/.../InterviewScheduleService.java` | [链接](interview.guide.modules.interviewschedule.InterviewScheduleService/listSchedules.md) |
| parseSchedule | `InterviewScheduleService` | 解析面试邀约 | `app/src/main/java/.../InterviewScheduleService.java` | [链接](interview.guide.modules.interviewschedule.InterviewScheduleService/parseSchedule.md) |
| exportPdf | `PdfExportService` | 导出 PDF 报告 | `app/src/main/java/.../PdfExportService.java` | [链接](interview.guide.infrastructure.pdf.PdfExportService/exportPdf.md) |