# generateEvaluation

## 基本信息

**方法名**: `generateEvaluation`
**原始接口**: `interview.guide.modules.voiceinterview.controller.VoiceInterviewController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.voiceinterview.controller.VoiceInterviewController`
**源文件**: `app/src/main/java/interview/guide/modules/voiceinterview/controller/VoiceInterviewController.java`
**业务描述**: 触发异步评估，支持幂等

## 方法签名

```java
@PostMapping("/api/voice-interview/sessions/{sessionId}/evaluation")
public Result<VoiceEvaluationStatusDTO> generateEvaluation(@PathVariable Long sessionId)
```

## 业务说明

触发语音面试的异步 AI 评估。已完成的返回缓存结果，进行中的返回当前状态，新触发的通过 Redis Stream 异步处理。前端轮询 GET /evaluation 跟踪进度。幂等设计。

## 调用方式

Spring Boot REST Controller，通过 HTTP POST 调用：

```java
// HTTP POST /api/voice-interview/sessions/{sessionId}/evaluation
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sessionId | `Long` | 会话 ID（路径变量） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 已完成 | `Result.success(StatusDTO{status: "COMPLETED", evaluation: {...}})` |
| 进行中 | `Result.success(StatusDTO{status: "PENDING"/"PROCESSING"})` |
| 新触发 | `Result.success(StatusDTO{status: "PENDING"})` |
| 会话不存在 | 抛出 `BusinessException(VOICE_SESSION_NOT_FOUND)` |