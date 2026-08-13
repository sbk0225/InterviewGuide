# createSession

## 基本信息

**方法名**: `createSession`
**原始接口**: `interview.guide.modules.voiceinterview.controller.VoiceInterviewController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.voiceinterview.controller.VoiceInterviewController`
**源文件**: `app/src/main/java/interview/guide/modules/voiceinterview/controller/VoiceInterviewController.java`
**业务描述**: 创建语音面试会话

## 方法签名

```java
@PostMapping("/api/voice-interview/sessions")
public Result<SessionResponseDTO> createSession(@Valid @RequestBody CreateSessionRequest request)
```

## 业务说明

创建新的语音面试会话，指定角色类型（如面试官角色）等参数。

## 调用方式

Spring Boot REST Controller，通过 HTTP POST 调用：

```java
// HTTP POST /api/voice-interview/sessions
// Content-Type: application/json
// Body: {"roleType": "JAVA_ARCHITECT", ...}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| request | `CreateSessionRequest` | 创建请求，包含 `roleType`（角色类型）等 |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(SessionResponseDTO)` — 包含会话 ID 和 WebSocket 连接信息 |