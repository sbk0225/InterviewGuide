# createSession

## 基本信息

**方法名**: `createSession`
**原始接口**: `interview.guide.modules.interview.InterviewController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.interview.InterviewController`
**源文件**: `app/src/main/java/interview/guide/modules/interview/InterviewController.java`
**业务描述**: 创建面试会话，支持题目数量配置

## 方法签名

```java
@PostMapping("/api/interview/sessions")
@RateLimit(dimension = RateLimit.Dimension.GLOBAL, count = 5)
@RateLimit(dimension = RateLimit.Dimension.IP, count = 5)
public Result<InterviewSessionDTO> createSession(@RequestBody CreateInterviewRequest request)
```

## 业务说明

创建模拟面试会话。根据请求中的题目数量等参数，调用 `InterviewSessionService.createSession` 生成面试题并返回会话信息。受全局和 IP 双重限流保护（每分钟 5 次）。

## 调用方式

Spring Boot REST Controller，通过 HTTP POST 调用：

```java
// HTTP POST /api/interview/sessions
// Content-Type: application/json
// Body: {"questionCount": 5, ...}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| request | `CreateInterviewRequest` | 创建请求体，包含 `questionCount`（题目数量）等字段 |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(InterviewSessionDTO)` — 包含会话 ID、题目列表等 |