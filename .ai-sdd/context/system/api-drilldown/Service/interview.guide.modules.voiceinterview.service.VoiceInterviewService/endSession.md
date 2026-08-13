# endSession

## 基本信息

**方法名**: `endSession`
**原始接口**: `VoiceInterviewService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.voiceinterview.service.VoiceInterviewService`
**源文件**: `app/src/main/java/.../VoiceInterviewService.java`
**业务描述**: 结束语音面试会话，更新状态并触发异步评估

## 方法签名

```java
@Transactional
public void endSession(String sessionId)
```

## 业务说明

- 将 `sessionId`（String）转为 Long 后查找会话
- 设置结束时间、阶段为 `COMPLETED`、状态为 `COMPLETED`
- 计算实际时长（`endTime - startTime`）
- 设置评估状态为 `PENDING`
- 通过 `VoiceEvaluateStreamProducer.sendEvaluateTask` 发送评估任务到 Redis Stream
- 失效 Redis 缓存

## 调用方式

```java
// 由 VoiceInterviewController.endSession 调用
@PostMapping("/voice-interview/sessions/{sessionId}/end")
public Result<Void> endSession(@PathVariable String sessionId) {
    voiceInterviewService.endSession(sessionId);
    return Result.success();
}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sessionId | `String` | 语音面试会话 ID |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 结束成功 | `void` |
| 会话不存在 | 日志警告，无异常抛出 |