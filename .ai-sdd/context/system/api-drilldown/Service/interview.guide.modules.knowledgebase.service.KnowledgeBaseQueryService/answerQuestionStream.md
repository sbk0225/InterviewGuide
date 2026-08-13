# answerQuestionStream

## 基本信息

**方法名**: `answerQuestionStream`
**原始接口**: `interview.guide.modules.knowledgebase.service.KnowledgeBaseQueryService`
**层次**: `Service`
**实现类**: `interview.guide.modules.knowledgebase.service.KnowledgeBaseQueryService`
**源文件**: `app/src/main/java/interview/guide/modules/knowledgebase/service/KnowledgeBaseQueryService.java`
**业务描述**: 流式 RAG 问答，支持多轮对话上下文

## 方法签名

```java
public Flux<String> answerQuestionStream(List<Long> knowledgeBaseIds, String question)

public Flux<String> answerQuestionStream(List<Long> knowledgeBaseIds, String question, List<Message> history)
```

## 业务说明

流式 RAG 问答，支持 SSE 逐字推送。包含 Query 改写、动态 topK 检索、探测窗口快速识别无信息模板等功能。支持多轮对话历史上下文。

## 调用方式

Spring Bean 注入后直接调用：

```java
Flux<String> stream = queryService.answerQuestionStream(
    List.of(1L), "什么是微服务?", historyMessages);
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| knowledgeBaseIds | `List<Long>` | 知识库 ID 列表 |
| question | `String` | 用户问题 |
| history | `List<Message>` | 历史对话消息（可选） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 有相关文档 | `Flux<String>` — 流式回答片段 |
| 无相关文档 | `Flux.just(NO_RESULT_RESPONSE)` |