# listSessions

## 基本信息

**方法名**: `listSessions`
**原始接口**: `interview.guide.modules.interview.InterviewController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.interview.InterviewController`
**源文件**: `app/src/main/java/interview/guide/modules/interview/InterviewController.java`
**业务描述**: 列出所有面试会话，用于面试记录页

## 方法签名

```java
@GetMapping("/api/interview/sessions")
public Result<List<SessionListItemDTO>> listSessions()
```

## 业务说明

查询所有面试会话记录并返回列表，每个会话包含会话 ID、岗位/角色信息、面试时间、状态等概要信息。直接从持久化服务查询全部记录，不做分页或过滤。

## 调用方式

Spring Boot REST Controller，通过 HTTP GET 调用：

```java
// HTTP GET /api/interview/sessions
// 无请求体
```

## 参数说明

无

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(List<SessionListItemDTO>)` |