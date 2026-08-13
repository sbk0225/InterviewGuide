# completeInterview

## 基本信息

**方法名**: `completeInterview`
**原始接口**: `interview.guide.modules.interview.InterviewController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.interview.InterviewController`
**源文件**: `app/src/main/java/interview/guide/modules/interview/InterviewController.java`
**业务描述**: 提前交卷，结束面试会话

## 方法签名

```java
@PostMapping("/api/interview/sessions/{sessionId}/complete")
public Result<Void> completeInterview(@PathVariable String sessionId)
```

## 业务说明

用户提前结束面试，标记会话为已完成状态。未答题目将标记为未作答。

## 调用方式

Spring Boot REST Controller，通过 HTTP POST 调用：

```java
// HTTP POST /api/interview/sessions/{sessionId}/complete
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sessionId | `String` | 面试会话 ID（路径变量） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(null)` |