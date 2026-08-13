# uploadKnowledgeBase

## 基本信息

**方法名**: `uploadKnowledgeBase`
**原始接口**: `KnowledgeBaseUploadService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.knowledgebase.service.KnowledgeBaseUploadService`
**源文件**: `app/src/main/java/.../KnowledgeBaseUploadService.java`
**业务描述**: 上传知识库文件，支持去重、存储到 RustFS/S3、异步向量化

## 方法签名

```java
public Map<String, Object> uploadKnowledgeBase(MultipartFile file, String name, String category)
```

## 业务说明

- 文件校验：验证文件大小（最大 50MB）、文件类型（PDF/DOCX/TXT/MD 等）
- 去重：通过文件哈希（`FileHashService`）检查是否已存在，存在时返回 `duplicate=true`
- 保存到 RustFS：通过 `FileStorageService.uploadKnowledgeBase` 上传
- 保存元数据到数据库：知识库名称、分类、文件大小、存储 Key 等
- 异步向量化：通过 `VectorizeStreamProducer.sendVectorizeTask` 发送向量化任务到 Redis Stream
- 返回结果包含 `vectorStatus: PENDING`，前端可轮询获取向量化进度

## 调用方式

```java
// 由 KnowledgeBaseController.uploadKnowledgeBase 调用
@PostMapping("/knowledge-bases/upload")
public Result<Map<String, Object>> uploadKnowledgeBase(
    @RequestParam("file") MultipartFile file,
    @RequestParam(value = "name", required = false) String name,
    @RequestParam(value = "category", required = false) String category) {
    Map<String, Object> result = knowledgeBaseUploadService.uploadKnowledgeBase(file, name, category);
    return Result.success(result);
}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| file | `MultipartFile` | 上传的文件（PDF/DOCX/TXT/MD 等） |
| name | `String` | 知识库名称（可选，为空时从文件名提取） |
| category | `String` | 分类（可选） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 首次上传 | `Map` 包含 `knowledgeBase`（id、name、vectorStatus 等）和 `storage`（fileKey、fileUrl）信息，`duplicate=false` |
| 重复上传 | `Map` 包含已有知识库信息，`duplicate=true` |
| 文件类型不支持 | 抛出 `BusinessException` |
| 文件过大 | 抛出 `BusinessException` |
| 内容提取失败 | 抛出 `BusinessException(INTERNAL_ERROR)` |