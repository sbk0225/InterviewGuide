# uploadKnowledgeBase

## 基本信息

**方法名**: `uploadKnowledgeBase`
**原始接口**: `interview.guide.infrastructure.file.FileStorageService`
**层次**: `Service`
**实现类**: `interview.guide.infrastructure.file.FileStorageService`
**源文件**: `app/src/main/java/interview/guide/infrastructure/file/FileStorageService.java`
**业务描述**: 上传知识库文件到 S3 存储

## 方法签名

```java
public String uploadKnowledgeBase(MultipartFile file)
```

## 业务说明

将知识库文件上传到 S3 兼容存储，自动生成按日期分层的文件键，前缀为 `knowledgebases/`。

## 调用方式

Spring Bean 注入后直接调用：

```java
@Autowired
private FileStorageService fileStorageService;

String fileKey = fileStorageService.uploadKnowledgeBase(multipartFile);
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| file | `MultipartFile` | 知识库文件 |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `String` — 文件存储键 |
| 失败 | 抛出 `BusinessException(STORAGE_UPLOAD_FAILED)` |