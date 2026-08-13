# completeInterview

## 基本信息

**方法名**: `completeInterview`
**原始接口**: `InterviewSessionService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.interview.service.InterviewSessionService`
**源文件**: `app/src/main/java/.../InterviewSessionService.java`
**业务描述**: 提前交卷，触发异步评估任务

## 方法签名

```java
public void completeInterview(String sessionId)
```

## 业务说明

- 检查会话状态，如果已经是 `COMPLETED` 或 `EVALUATED` 则抛出异常
- 更新 Redis 缓存和数据库状态为 `COMPLETED`
- 设置评估状态为 `PENDING` 并通过 `EvaluateStreamProducer` 发送评估任务到 Redis Stream
- 异步评估由消费者从 Stream 拉取后执行

## 调用方式

```java
// 由 InterviewController.completeInterview 调用
@PostMapping("/sessions/{sessionId}/complete")
public Result<Void> completeInterview(@PathVariable String sessionId) {
    interviewSessionService.completeInterview(sessionId);
    return Result.success();
}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sessionId | `String` | 面试会话 ID |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 交卷成功 | `void`（无返回值） |
| 会话已结束 | 抛出 `BusinessException(INTERVIEW_ALREADY_COMPLETED)` |