# getAllKnowledgeBases

## 基本信息

**方法名**: `getAllKnowledgeBases`
**原始接口**: `interview.guide.modules.knowledgebase.KnowledgeBaseController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.knowledgebase.KnowledgeBaseController`
**源文件**: `app/src/main/java/interview/guide/modules/knowledgebase/KnowledgeBaseController.java`
**业务描述**: 获取知识库列表，支持排序和向量化状态过滤

## 方法签名

```java
@GetMapping("/api/knowledgebase/list")
public Result<List<KnowledgeBaseListItemDTO>> getAllKnowledgeBases(
        @RequestParam(value = "sortBy", required = false) String sortBy,
        @RequestParam(value = "vectorStatus", required = false) String vectorStatus)
```

## 业务说明

获取所有知识库的列表，支持按字段排序（如名称、创建时间）和按向量化状态（VECTORIZED/PENDING/FAILED）过滤。

## 调用方式

Spring Boot REST Controller，通过 HTTP GET 调用：

```java
// HTTP GET /api/knowledgebase/list?sortBy=name&vectorStatus=VECTORIZED
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sortBy | `String` | 排序字段（可选），如 name、createdAt |
| vectorStatus | `String` | 向量化状态过滤（可选），VECTORIZED/PENDING/FAILED |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(List<KnowledgeBaseListItemDTO>)` |
| 无效状态 | `Result.error("无效的向量化状态: ...")` |