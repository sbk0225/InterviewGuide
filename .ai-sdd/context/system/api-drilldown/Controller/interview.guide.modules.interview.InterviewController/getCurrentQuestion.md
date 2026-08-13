# getCurrentQuestion

## 基本信息

**方法名**: `getCurrentQuestion`
**原始接口**: `interview.guide.modules.interview.InterviewController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.interview.InterviewController`
**源文件**: `app/src/main/java/interview/guide/modules/interview/InterviewController.java`
**业务描述**: 获取当前面试的题目内容

## 方法签名

```java
@GetMapping("/api/interview/sessions/{sessionId}/question")
public Result<Map<String, Object>> getCurrentQuestion(@PathVariable String sessionId)
```

## 业务说明

获取指定面试会话中当前还未回答的题目内容，包含题目描述、提示信息等。

## 调用方式

Spring Boot REST Controller，通过 HTTP GET 调用：

```java
// HTTP GET /api/interview/sessions/{sessionId}/question
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sessionId | `String` | 面试会话 ID（路径变量） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(Map<String, Object>)` — 包含题目内容 |