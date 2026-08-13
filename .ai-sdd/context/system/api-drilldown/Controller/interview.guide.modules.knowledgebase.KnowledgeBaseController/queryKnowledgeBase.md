# queryKnowledgeBase

## 基本信息

**方法名**: `queryKnowledgeBase`
**原始接口**: `interview.guide.modules.knowledgebase.KnowledgeBaseController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.knowledgebase.KnowledgeBaseController`
**源文件**: `app/src/main/java/interview/guide/modules/knowledgebase/KnowledgeBaseController.java`
**业务描述**: 基于知识库回答问题，支持多知识库

## 方法签名

```java
@PostMapping("/api/knowledgebase/query")
@RateLimit(dimension = RateLimit.Dimension.GLOBAL, count = 10)
@RateLimit(dimension = RateLimit.Dimension.IP, count = 10)
public Result<QueryResponse> queryKnowledgeBase(@Valid @RequestBody QueryRequest request)
```

## 业务说明

基于指定知识库集合进行 RAG 问答，返回完整的非流式回答。受全局和 IP 双重限流保护（每分钟 10 次）。

## 调用方式

Spring Boot REST Controller，通过 HTTP POST 调用：

```java
// HTTP POST /api/knowledgebase/query
// Content-Type: application/json
// Body: {"knowledgeBaseIds": [1, 2, 3], "question": "什么是Spring Boot?"}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| request | `QueryRequest` | 查询请求，包含 `knowledgeBaseIds`（知识库 ID 列表）和 `question`（问题） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(QueryResponse)` — 包含回答内容和引用来源 |