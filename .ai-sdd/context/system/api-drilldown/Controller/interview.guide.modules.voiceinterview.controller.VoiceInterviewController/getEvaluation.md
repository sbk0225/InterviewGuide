# getEvaluation

## 基本信息

**方法名**: `getEvaluation`
**原始接口**: `interview.guide.modules.voiceinterview.controller.VoiceInterviewController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.voiceinterview.controller.VoiceInterviewController`
**源文件**: `app/src/main/java/interview/guide/modules/voiceinterview/controller/VoiceInterviewController.java`
**业务描述**: 获取语音面试评估状态和结果

## 方法签名

```java
@GetMapping("/api/voice-interview/sessions/{sessionId}/evaluation")
public Result<VoiceEvaluationStatusDTO> getEvaluation(@PathVariable Long sessionId)
```

## 业务说明

获取评估状态（PENDING/PROCESSING/COMPLETED/FAILED），评估完成后返回评估详情。前端轮询此接口直到评估完成。

## 调用方式

Spring Boot REST Controller，通过 HTTP GET 调用：

```java
// HTTP GET /api/voice-interview/sessions/{sessionId}/evaluation
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sessionId | `Long` | 会话 ID（路径变量） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 评估中 | `Result.success(StatusDTO{status: "PENDING"/"PROCESSING"})` |
| 评估完成 | `Result.success(StatusDTO{status: "COMPLETED", evaluation: {...}})` |
| 会话不存在 | 抛出 `BusinessException(VOICE_SESSION_NOT_FOUND)` |