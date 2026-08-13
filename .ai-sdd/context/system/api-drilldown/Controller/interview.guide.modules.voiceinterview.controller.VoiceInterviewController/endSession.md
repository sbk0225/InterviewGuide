# endSession

## 基本信息

**方法名**: `endSession`
**原始接口**: `interview.guide.modules.voiceinterview.controller.VoiceInterviewController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.voiceinterview.controller.VoiceInterviewController`
**源文件**: `app/src/main/java/interview/guide/modules/voiceinterview/controller/VoiceInterviewController.java`
**业务描述**: 结束语音面试会话，触发异步评估

## 方法签名

```java
@PostMapping("/api/voice-interview/sessions/{sessionId}/end")
public Result<Void> endSession(@PathVariable Long sessionId)
```

## 业务说明

结束语音面试会话，标记会话为已完成，并通过 Redis Stream 异步触发 AI 评估。

## 调用方式

Spring Boot REST Controller，通过 HTTP POST 调用：

```java
// HTTP POST /api/voice-interview/sessions/{sessionId}/end
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sessionId | `Long` | 会话 ID（路径变量） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success()` |