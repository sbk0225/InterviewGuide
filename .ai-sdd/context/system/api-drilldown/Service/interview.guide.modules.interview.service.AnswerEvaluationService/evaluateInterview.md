# evaluateInterview

## 基本信息

**方法名**: `evaluateInterview`
**原始接口**: `AnswerEvaluationService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.interview.service.AnswerEvaluationService`
**源文件**: `app/src/main/java/.../AnswerEvaluationService.java`
**业务描述**: 评估完整面试并生成报告（DTO 适配器，将 `InterviewQuestionDTO` 转为通用 `QaRecord` 后调用 `UnifiedEvaluationService`）

## 方法签名

```java
public InterviewReportDTO evaluateInterview(ChatClient chatClient, String sessionId, String resumeText,
                                            List<InterviewQuestionDTO> questions)
```

## 业务说明

- 将 `InterviewQuestionDTO` 列表转为 `QaRecord` 列表
- 从数据库获取会话关联的 `skillId`，构建参考基线
- 解析会话关联的知识库 ID 列表（JSON 反序列化）
- 委托 `UnifiedEvaluationService.evaluate` 执行分批评估 + 结构化输出 + 二次汇总
- 将通用 `EvaluationReport` 转为文字面试专用 `InterviewReportDTO`

## 调用方式

```java
// 由 InterviewSessionService.generateReport 调用
InterviewReportDTO report = evaluationService.evaluateInterview(
    chatClient, sessionId, session.getResumeText(), questions
);
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| chatClient | `ChatClient` | Spring AI 聊天客户端 |
| sessionId | `String` | 面试会话 ID |
| resumeText | `String` | 简历文本（可选） |
| questions | `List<InterviewQuestionDTO>` | 面试问题列表（含用户答案） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 评估成功 | `InterviewReportDTO` 包含总分、各维度评分、问题详情、参考答案、改进建议等 |
| 评估失败 | 抛出 `BusinessException(INTERVIEW_EVALUATION_FAILED)` |