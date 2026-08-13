# answerQuestion

## 基本信息

**方法名**: `answerQuestion`
**原始接口**: `interview.guide.modules.knowledgebase.service.KnowledgeBaseQueryService`
**层次**: `Service`
**实现类**: `interview.guide.modules.knowledgebase.service.KnowledgeBaseQueryService`
**源文件**: `app/src/main/java/interview/guide/modules/knowledgebase/service/KnowledgeBaseQueryService.java`
**业务描述**: 基于知识库进行 RAG 问答

## 方法签名

```java
public String answerQuestion(Long knowledgeBaseId, String question)

public String answerQuestion(List<Long> knowledgeBaseIds, String question)
```

## 业务说明

基于向量检索的 RAG 问答。接收知识库 ID 列表和问题，进行向量检索找到相关文档片段，构建提示词后调用 LLM 生成回答。支持单/多知识库、Query 改写、动态 topK 参数。

## 调用方式

Spring Bean 注入后直接调用：

```java
@Autowired
private KnowledgeBaseQueryService queryService;

String answer = queryService.answerQuestion(List.of(1L, 2L), "什么是微服务?");
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| knowledgeBaseIds | `List<Long>` | 知识库 ID 列表 |
| question | `String` | 用户问题 |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 有相关文档 | `String` — AI 生成的回答 |
| 无相关文档 | `"抱歉，在选定的知识库中未检索到相关信息..."` |