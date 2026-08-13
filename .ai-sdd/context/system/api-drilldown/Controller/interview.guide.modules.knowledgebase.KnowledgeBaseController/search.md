# search

## 基本信息

**方法名**: `search`
**原始接口**: `interview.guide.modules.knowledgebase.KnowledgeBaseController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.knowledgebase.KnowledgeBaseController`
**源文件**: `app/src/main/java/interview/guide/modules/knowledgebase/KnowledgeBaseController.java`
**业务描述**: 按关键词搜索知识库

## 方法签名

```java
@GetMapping("/api/knowledgebase/search")
public Result<List<KnowledgeBaseListItemDTO>> search(@RequestParam("keyword") String keyword)
```

## 业务说明

根据关键词搜索知识库名称和内容，返回匹配的知识库列表。

## 调用方式

Spring Boot REST Controller，通过 HTTP GET 调用：

```java
// HTTP GET /api/knowledgebase/search?keyword=Spring
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| keyword | `String` | 搜索关键词 |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(List<KnowledgeBaseListItemDTO>)` |