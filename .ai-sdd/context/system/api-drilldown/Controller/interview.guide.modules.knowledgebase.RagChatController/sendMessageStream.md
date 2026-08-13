# sendMessageStream

## 基本信息

**方法名**: `sendMessageStream`
**原始接口**: `interview.guide.modules.knowledgebase.RagChatController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.knowledgebase.RagChatController`
**源文件**: `app/src/main/java/interview/guide/modules/knowledgebase/RagChatController.java`
**业务描述**: 流式 RAG 问答，支持 SSE 实时推送

## 方法签名

```java
@PostMapping(value = "/api/rag-chat/sessions/{sessionId}/messages/stream",
             produces = MediaType.TEXT_EVENT_STREAM_VALUE)
public Flux<ServerSentEvent<String>> sendMessageStream(
        @PathVariable Long sessionId,
        @Valid @RequestBody SendMessageRequest request)
```

## 业务说明

发送问题并接收流式回答（SSE 格式）。流程：先同步保存用户消息和创建 AI 消息占位，返回流式响应，流式完成后通过回调更新消息内容。支持错误处理，错误时保存已接收内容。

## 调用方式

Spring Boot REST Controller + WebFlux，通过 HTTP POST 调用：

```java
// HTTP POST /api/rag-chat/sessions/{sessionId}/messages/stream
// Content-Type: application/json
// Accept: text/event-stream
// Body: {"question": "什么是微服务架构?"}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sessionId | `Long` | 会话 ID（路径变量） |
| request | `SendMessageRequest` | 消息请求，包含 `question`（问题内容） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Flux<ServerSentEvent<String>>` — SSE 流式响应，每个 chunk 为回答片段 |
| 错误 | 流式 doOnError 触发，保存错误信息 |