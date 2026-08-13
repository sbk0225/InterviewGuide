# deleteFile

## 基本信息

**方法名**: `deleteFile`
**原始接口**: `interview.guide.infrastructure.file.FileStorageService`
**层次**: `Service`
**实现类**: `interview.guide.infrastructure.file.FileStorageService`
**源文件**: `app/src/main/java/interview/guide/infrastructure/file/FileStorageService.java`
**业务描述**: 从 S3 存储删除文件

## 方法签名

```java
private void deleteFile(String fileKey)
```

## 业务说明

根据文件存储键从 S3 兼容存储删除文件。空键直接跳过，文件不存在时仅警告不抛异常。

## 调用方式

通过公开方法间接调用（`deleteResume` 或 `deleteKnowledgeBase`）：

```java
fileStorageService.deleteResume("resumes/...");
fileStorageService.deleteKnowledgeBase("knowledgebases/...");
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| fileKey | `String` | 文件存储键 |

## 返回值

`void`