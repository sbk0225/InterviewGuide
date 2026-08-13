# submitAnswer

## 基本信息

**方法名**: `submitAnswer`
**原始接口**: `interview.guide.modules.interview.InterviewController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.interview.InterviewController`
**源文件**: `app/src/main/java/interview/guide/modules/interview/InterviewController.java`
**业务描述**: 提交面试答案并进入下一题

## 方法签名

```java
@PostMapping("/api/interview/sessions/{sessionId}/answers")
@RateLimit(dimension = RateLimit.Dimension.GLOBAL, count = 10)
public Result<SubmitAnswerResponse> submitAnswer(
        @PathVariable String sessionId,
        @RequestBody Map<String, Object> body)
```

## 业务说明

提交当前面试题目的答案，触发 AI 评估并返回下一题或完成状态。受全局限流保护（每分钟 10 次）。

## 调用方式

Spring Boot REST Controller，通过 HTTP POST 调用：

```java
// HTTP POST /api/interview/sessions/{sessionId}/answers
// Content-Type: application/json
// Body: {"questionIndex": 0, "answer": "我的回答内容..."}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sessionId | `String` | 面试会话 ID（路径变量） |
| body.questionIndex | `Integer` | 题目索引（从 0 开始） |
| body.answer | `String` | 用户回答内容 |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(SubmitAnswerResponse)` — 包含评估结果和下一题信息 |