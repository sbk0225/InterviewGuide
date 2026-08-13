# submitAnswer

## 基本信息

**方法名**: `submitAnswer`
**原始接口**: `InterviewSessionService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.interview.service.InterviewSessionService`
**源文件**: `app/src/main/java/.../InterviewSessionService.java`
**业务描述**: 提交面试答案并进入下一题，最后一题自动触发异步评估

## 方法签名

```java
public SubmitAnswerResponse submitAnswer(SubmitAnswerRequest request)
```

## 业务说明

- 按 `questionIndex` 更新 Redis 缓存中的问题答案
- 自动推进 `currentIndex` 到下一题
- 如果是最后一题，将会话状态设为 `COMPLETED` 并通过 `EvaluateStreamProducer` 发送评估任务到 Redis Stream
- 同步保存答案到数据库，更新会话状态和当前索引

## 调用方式

```java
// 由 InterviewController.submitAnswer 调用
@PostMapping("/sessions/{sessionId}/answers")
public Result<SubmitAnswerResponse> submitAnswer(
    @PathVariable String sessionId,
    @Valid @RequestBody SubmitAnswerRequest request) {
    SubmitAnswerResponse response = interviewSessionService.submitAnswer(request);
    return Result.success(response);
}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| request.sessionId | `String` | 面试会话 ID |
| request.questionIndex | `Integer` | 当前问题索引 |
| request.answer | `String` | 用户回答文本 |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 还有下一题 | `SubmitAnswerResponse` 包含 `hasNextQuestion=true` 和下一题信息 |
| 最后一题已提交 | `SubmitAnswerResponse` 包含 `hasNextQuestion=false`，评估任务已入队 |
| 无效的问题索引 | 抛出 `BusinessException(INTERVIEW_QUESTION_NOT_FOUND)` |