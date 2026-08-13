# searchDocuments

## 基本信息

**方法名**: `searchDocuments`
**原始接口**: `KnowledgeBaseListService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.knowledgebase.service.KnowledgeBaseListService`
**源文件**: `app/src/main/java/.../KnowledgeBaseListService.java`
**业务描述**: 按关键词搜索知识库文档

## 方法签名

```java
public List<KnowledgeBaseListItemDTO> search(String keyword)
```

## 业务说明

- 关键词为空或空白时返回全量知识库列表
- 通过 `KnowledgeBaseRepository.searchByKeyword` 执行数据库模糊搜索
- 搜索范围包括知识库名称和文件名

## 调用方式

```java
// 由 KnowledgeBaseController.search 调用
@GetMapping("/knowledge-bases/search")
public Result<List<KnowledgeBaseListItemDTO>> search(@RequestParam String keyword) {
    List<KnowledgeBaseListItemDTO> results = knowledgeBaseListService.search(keyword);
    return Result.success(results);
}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| keyword | `String` | 搜索关键词 |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 搜索成功 | `List<KnowledgeBaseListItemDTO>` 匹配的知识库列表 |
| 关键词为空 | 返回全量知识库列表 |