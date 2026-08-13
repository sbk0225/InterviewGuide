# getSession

## 基本信息

**方法名**: `getSession`
**原始接口**: `interview.guide.modules.interview.InterviewController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.interview.InterviewController`
**源文件**: `app/src/main/java/interview/guide/modules/interview/InterviewController.java`
**业务描述**: 根据会话 ID 获取面试会话信息

## 方法签名

```java
@GetMapping("/api/interview/sessions/{sessionId}")
public Result<InterviewSessionDTO> getSession(@PathVariable String sessionId)
```

## 业务说明

通过会话 ID 查询单个面试会话的详细信息，包含会话状态、题目列表、已答题数等。

## 调用方式

Spring Boot REST Controller，通过 HTTP GET 调用：

```java
// HTTP GET /api/interview/sessions/{sessionId}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sessionId | `String` | 面试会话 ID（路径变量） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(InterviewSessionDTO)` |
| 会话不存在 | `Result.success(null)` |