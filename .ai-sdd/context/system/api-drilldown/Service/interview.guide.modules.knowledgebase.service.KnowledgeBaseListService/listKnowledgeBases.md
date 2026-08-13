# listKnowledgeBases

## 基本信息

**方法名**: `listKnowledgeBases`
**原始接口**: `KnowledgeBaseListService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.knowledgebase.service.KnowledgeBaseListService`
**源文件**: `app/src/main/java/.../KnowledgeBaseListService.java`
**业务描述**: 获取知识库列表，支持状态过滤和排序

## 方法签名

```java
public List<KnowledgeBaseListItemDTO> listKnowledgeBases(VectorStatus vectorStatus, String sortBy)
public List<KnowledgeBaseListItemDTO> listKnowledgeBases()
public List<KnowledgeBaseListItemDTO> listKnowledgeBasesByStatus(VectorStatus vectorStatus)
```

## 业务说明

- 三个重载方法：全量查询、按状态过滤、按状态+排序查询
- 支持排序字段：`time`（默认，按上传时间倒序）、`size`（按文件大小）、`access`（按访问次数）、`question`（按提问次数）
- 排序在内存中执行（`sortEntities` 方法）
- 通过 `KnowledgeBaseMapper` 将实体转为 DTO

## 调用方式

```java
// 由 KnowledgeBaseController.getAllKnowledgeBases 调用
@GetMapping("/knowledge-bases")
public Result<List<KnowledgeBaseListItemDTO>> getAllKnowledgeBases(
    @RequestParam(required = false) VectorStatus vectorStatus,
    @RequestParam(required = false) String sortBy) {
    List<KnowledgeBaseListItemDTO> list = knowledgeBaseListService.listKnowledgeBases(vectorStatus, sortBy);
    return Result.success(list);
}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| vectorStatus | `VectorStatus` | 向量化状态过滤（可选，null 表示不过滤） |
| sortBy | `String` | 排序字段（可选，`time`/`size`/`access`/`question`） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 查询成功 | `List<KnowledgeBaseListItemDTO>` 知识库列表，包含 id、name、category、vectorStatus、fileSize 等 |
| 无匹配 | 空列表 |