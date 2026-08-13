# getStreamAnswer

## 基本信息

**方法名**: `getStreamAnswer`
**原始接口**: `RagChatSessionService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.knowledgebase.service.RagChatSessionService`
**源文件**: `app/src/main/java/.../RagChatSessionService.java`
**业务描述**: 获取流式 RAG 问答响应（带多轮上下文）

## 方法签名

```java
public Flux<String> getStreamAnswer(Long sessionId, String question)
```

## 业务说明

- 加载会话关联的知识库 ID 列表，用于 RAG 检索
- 根据配置决定是否加载历史消息作为多轮上下文（`queryProperties.getHistory().isEnabled()`）
- 历史消息加载最近 N 条（`maxMessages` 配置），排除当前轮用户消息
- 委托 `KnowledgeBaseQueryService.answerQuestionStream` 执行流式问答

## 调用方式

```java
// 由 RagChatController.sendMessageStream 调用
@PostMapping(value = "/rag-chat/sessions/{sessionId}/messages/stream", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
public Flux<ServerSentEvent<String>> sendMessageStream(@PathVariable Long sessionId, @RequestBody String question) {
    Long messageId = ragChatSessionService.prepareStreamMessage(sessionId, question);
    return ragChatSessionService.getStreamAnswer(sessionId, question)
        .map(token -> ServerSentEvent.<String>builder().data(token).build())
        .doOnComplete(() -> { /* 更新完整消息 */ });
}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sessionId | `Long` | RAG 会话 ID |
| question | `String` | 用户提问文本 |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 正常响应 | `Flux<String>` 流式文本块 |
| 会话不存在 | 抛出 `BusinessException(NOT_FOUND)` |