# getSession

## 基本信息

**方法名**: `getSession`
**原始接口**: `interview.guide.modules.voiceinterview.controller.VoiceInterviewController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.voiceinterview.controller.VoiceInterviewController`
**源文件**: `app/src/main/java/interview/guide/modules/voiceinterview/controller/VoiceInterviewController.java`
**业务描述**: 获取语音面试会话详情

## 方法签名

```java
@GetMapping("/api/voice-interview/sessions/{sessionId}")
public Result<SessionResponseDTO> getSession(@PathVariable Long sessionId)
```

## 业务说明

根据会话 ID 获取语音面试会话的详细信息，包含会话状态、角色、对话摘要等。

## 调用方式

Spring Boot REST Controller，通过 HTTP GET 调用：

```java
// HTTP GET /api/voice-interview/sessions/{sessionId}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sessionId | `Long` | 会话 ID（路径变量） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(SessionResponseDTO)` |
| 会话不存在 | `Result.error("Session not found: ...")` |