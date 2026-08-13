# getEvaluation

## 基本信息

**方法名**: `getEvaluation`
**原始接口**: `VoiceInterviewEvaluationService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.voiceinterview.service.VoiceInterviewEvaluationService`
**源文件**: `app/src/main/java/.../VoiceInterviewEvaluationService.java`
**业务描述**: 获取语音面试评估结果

## 方法签名

```java
public VoiceEvaluationDetailDTO getEvaluation(Long sessionId)
```

## 业务说明

- 从数据库查询 `VoiceInterviewEvaluationEntity`
- 反序列化 JSON 字段（questionEvaluationsJson、strengthsJson、improvementsJson、referenceAnswersJson）
- 构建完整的 `VoiceEvaluationDetailDTO`，包含每个问题的评分、反馈、参考答案

## 调用方式

```java
// 由 VoiceInterviewController.getEvaluation 调用
@GetMapping("/voice-interview/sessions/{sessionId}/evaluation")
public Result<VoiceEvaluationDetailDTO> getEvaluation(@PathVariable Long sessionId) {
    VoiceEvaluationDetailDTO evaluation = voiceInterviewEvaluationService.getEvaluation(sessionId);
    return Result.success(evaluation);
}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sessionId | `Long` | 语音面试会话 ID |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 评估存在 | `VoiceEvaluationDetailDTO` 包含总分、各题详情、优势、改进建议、参考答案 |
| 评估不存在 | 抛出 `BusinessException(VOICE_EVALUATION_NOT_FOUND)` |