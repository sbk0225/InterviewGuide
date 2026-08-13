# Controller 层 API Drilldown 索引

> 控制器层（REST API 入口），所有 HTTP 接口在此定义。

## 索引

| 方法名 | 原始接口 | 业务描述 | 源文件 | 文档 |
|--------|---------|----------|--------|------|
| listSessions | `InterviewController` | 列出所有面试会话 | `app/src/main/java/.../InterviewController.java` | [链接](interview.guide.modules.interview.InterviewController/listSessions.md) |
| createSession | `InterviewController` | 创建面试会话 | `app/src/main/java/.../InterviewController.java` | [链接](interview.guide.modules.interview.InterviewController/createSession.md) |
| getSession | `InterviewController` | 获取会话信息 | `app/src/main/java/.../InterviewController.java` | [链接](interview.guide.modules.interview.InterviewController/getSession.md) |
| getCurrentQuestion | `InterviewController` | 获取当前问题 | `app/src/main/java/.../InterviewController.java` | [链接](interview.guide.modules.interview.InterviewController/getCurrentQuestion.md) |
| submitAnswer | `InterviewController` | 提交答案 | `app/src/main/java/.../InterviewController.java` | [链接](interview.guide.modules.interview.InterviewController/submitAnswer.md) |
| getReport | `InterviewController` | 生成面试报告 | `app/src/main/java/.../InterviewController.java` | [链接](interview.guide.modules.interview.InterviewController/getReport.md) |
| completeInterview | `InterviewController` | 提前交卷 | `app/src/main/java/.../InterviewController.java` | [链接](interview.guide.modules.interview.InterviewController/completeInterview.md) |
| getAllKnowledgeBases | `KnowledgeBaseController` | 获取知识库列表 | `app/src/main/java/.../KnowledgeBaseController.java` | [链接](interview.guide.modules.knowledgebase.KnowledgeBaseController/getAllKnowledgeBases.md) |
| queryKnowledgeBase | `KnowledgeBaseController` | 知识库问答 | `app/src/main/java/.../KnowledgeBaseController.java` | [链接](interview.guide.modules.knowledgebase.KnowledgeBaseController/queryKnowledgeBase.md) |
| uploadKnowledgeBase | `KnowledgeBaseController` | 上传知识库文件 | `app/src/main/java/.../KnowledgeBaseController.java` | [链接](interview.guide.modules.knowledgebase.KnowledgeBaseController/uploadKnowledgeBase.md) |
| search | `KnowledgeBaseController` | 搜索知识库 | `app/src/main/java/.../KnowledgeBaseController.java` | [链接](interview.guide.modules.knowledgebase.KnowledgeBaseController/search.md) |
| createSession | `RagChatController` | 创建 RAG 问答会话 | `app/src/main/java/.../RagChatController.java` | [链接](interview.guide.modules.knowledgebase.RagChatController/createSession.md) |
| listSessions | `RagChatController` | 获取 RAG 会话列表 | `app/src/main/java/.../RagChatController.java` | [链接](interview.guide.modules.knowledgebase.RagChatController/listSessions.md) |
| sendMessageStream | `RagChatController` | 流式 RAG 问答 | `app/src/main/java/.../RagChatController.java` | [链接](interview.guide.modules.knowledgebase.RagChatController/sendMessageStream.md) |
| uploadAndAnalyze | `ResumeController` | 上传简历并分析 | `app/src/main/java/.../ResumeController.java` | [链接](interview.guide.modules.resume.ResumeController/uploadAndAnalyze.md) |
| getAllResumes | `ResumeController` | 获取简历列表 | `app/src/main/java/.../ResumeController.java` | [链接](interview.guide.modules.resume.ResumeController/getAllResumes.md) |
| getResumeDetail | `ResumeController` | 获取简历详情 | `app/src/main/java/.../ResumeController.java` | [链接](interview.guide.modules.resume.ResumeController/getResumeDetail.md) |
| deleteResume | `ResumeController` | 删除简历 | `app/src/main/java/.../ResumeController.java` | [链接](interview.guide.modules.resume.ResumeController/deleteResume.md) |
| reanalyze | `ResumeController` | 重新分析简历 | `app/src/main/java/.../ResumeController.java` | [链接](interview.guide.modules.resume.ResumeController/reanalyze.md) |
| createSession | `VoiceInterviewController` | 创建语音面试会话 | `app/src/main/java/.../VoiceInterviewController.java` | [链接](interview.guide.modules.voiceinterview.controller.VoiceInterviewController/createSession.md) |
| getSession | `VoiceInterviewController` | 获取语音面试详情 | `app/src/main/java/.../VoiceInterviewController.java` | [链接](interview.guide.modules.voiceinterview.controller.VoiceInterviewController/getSession.md) |
| endSession | `VoiceInterviewController` | 结束语音面试 | `app/src/main/java/.../VoiceInterviewController.java` | [链接](interview.guide.modules.voiceinterview.controller.VoiceInterviewController/endSession.md) |
| getEvaluation | `VoiceInterviewController` | 获取评估结果 | `app/src/main/java/.../VoiceInterviewController.java` | [链接](interview.guide.modules.voiceinterview.controller.VoiceInterviewController/getEvaluation.md) |
| generateEvaluation | `VoiceInterviewController` | 触发异步评估 | `app/src/main/java/.../VoiceInterviewController.java` | [链接](interview.guide.modules.voiceinterview.controller.VoiceInterviewController/generateEvaluation.md) |
| listProviders | `LlmProviderController` | 列出 LLM 供应商 | `app/src/main/java/.../LlmProviderController.java` | [链接](interview.guide.modules.llmprovider.controller.LlmProviderController/listProviders.md) |
| updateProvider | `LlmProviderController` | 更新 LLM 供应商 | `app/src/main/java/.../LlmProviderController.java` | [链接](interview.guide.modules.llmprovider.controller.LlmProviderController/updateProvider.md) |
| testProvider | `LlmProviderController` | 测试 LLM 供应商 | `app/src/main/java/.../LlmProviderController.java` | [链接](interview.guide.modules.llmprovider.controller.LlmProviderController/testProvider.md) |
| getDefaultProvider | `LlmProviderController` | 获取默认供应商 | `app/src/main/java/.../LlmProviderController.java` | [链接](interview.guide.modules.llmprovider.controller.LlmProviderController/getDefaultProvider.md) |
| parse | `InterviewScheduleController` | 解析面试邀约 | `app/src/main/java/.../InterviewScheduleController.java` | [链接](interview.guide.modules.interviewschedule.InterviewScheduleController/parse.md) |
| create | `InterviewScheduleController` | 创建面试记录 | `app/src/main/java/.../InterviewScheduleController.java` | [链接](interview.guide.modules.interviewschedule.InterviewScheduleController/create.md) |
| getAll | `InterviewScheduleController` | 获取面试记录列表 | `app/src/main/java/.../InterviewScheduleController.java` | [链接](interview.guide.modules.interviewschedule.InterviewScheduleController/getAll.md) |
| updateStatus | `InterviewScheduleController` | 更新面试状态 | `app/src/main/java/.../InterviewScheduleController.java` | [链接](interview.guide.modules.interviewschedule.InterviewScheduleController/updateStatus.md) |
| listSkills | `InterviewSkillController` | 列出面试技能 | `app/src/main/java/.../InterviewSkillController.java` | [链接](interview.guide.modules.interview.skill.InterviewSkillController/listSkills.md) |
| getSkill | `InterviewSkillController` | 获取技能详情 | `app/src/main/java/.../InterviewSkillController.java` | [链接](interview.guide.modules.interview.skill.InterviewSkillController/getSkill.md) |
| QuestionBankController | `QuestionBankController` | 题库管理（收藏/标签/笔记，14 端点） | `app/src/main/java/.../questionbank/QuestionBankController.java` | [链接](interview.guide.modules.questionbank.QuestionBankController/index.md) |