# createSession

## 基本信息

**方法名**: `createSession`
**原始接口**: `interview.guide.modules.knowledgebase.RagChatController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.knowledgebase.RagChatController`
**源文件**: `app/src/main/java/interview/guide/modules/knowledgebase/RagChatController.java`
**业务描述**: 创建 RAG 知识库问答会话

## 方法签名

```java
@PostMapping("/api/rag-chat/sessions")
public Result<SessionDTO> createSession(@Valid @RequestBody CreateSessionRequest request)
```

## 业务说明

创建新的 RAG 问答会话，指定关联的知识库。会话用于管理多轮对话上下文。

## 调用方式

Spring Boot REST Controller，通过 HTTP POST 调用：

```java
// HTTP POST /api/rag-chat/sessions
// Content-Type: application/json
// Body: {"knowledgeBaseIds": [1, 2], "title": "会话标题（可选）"}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| request | `CreateSessionRequest` | 创建请求，包含 `knowledgeBaseIds` 和可选 `title` |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(SessionDTO)` — 包含会话 ID |