# listSessions

## 基本信息

**方法名**: `listSessions`
**原始接口**: `interview.guide.modules.knowledgebase.RagChatController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.knowledgebase.RagChatController`
**源文件**: `app/src/main/java/interview/guide/modules/knowledgebase/RagChatController.java`
**业务描述**: 获取 RAG 问答会话列表

## 方法签名

```java
@GetMapping("/api/rag-chat/sessions")
public Result<List<SessionListItemDTO>> listSessions()
```

## 业务说明

获取所有 RAG 问答会话的概要列表，包含会话标题、创建时间、置顶状态等。

## 调用方式

Spring Boot REST Controller，通过 HTTP GET 调用：

```java
// HTTP GET /api/rag-chat/sessions
```

## 参数说明

无

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(List<SessionListItemDTO>)` |