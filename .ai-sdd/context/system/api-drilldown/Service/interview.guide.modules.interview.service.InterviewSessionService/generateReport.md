# generateReport

## 基本信息

**方法名**: `generateReport`
**原始接口**: `InterviewSessionService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.interview.service.InterviewSessionService`
**源文件**: `app/src/main/java/.../InterviewSessionService.java`
**业务描述**: 生成面试评估报告（同步调用 LLM 评估）

## 方法签名

```java
public InterviewReportDTO generateReport(String sessionId)
```

## 业务说明

- 检查会话状态必须是 `COMPLETED` 或 `EVALUATED`
- 从 Redis 缓存获取会话的问题列表
- 从数据库获取 `llmProvider` 配置，创建 `ChatClient`
- 委托 `AnswerEvaluationService.evaluateInterview` 调用 LLM 评估
- 更新 Redis 缓存状态为 `EVALUATED`
- 保存评估报告到数据库（包含总分、各维度评分、参考答案、改进建议等）

## 调用方式

```java
// 由 InterviewController.getReport 调用
@GetMapping("/sessions/{sessionId}/report")
public Result<InterviewReportDTO> getReport(@PathVariable String sessionId) {
    InterviewReportDTO report = interviewSessionService.generateReport(sessionId);
    return Result.success(report);
}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sessionId | `String` | 面试会话 ID |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 报告生成成功 | `InterviewReportDTO` 包含总分、分类评分、问题详情、参考答案等 |
| 面试尚未完成 | 抛出 `BusinessException(INTERVIEW_NOT_COMPLETED)` |