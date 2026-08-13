# downloadFile

## 基本信息

**方法名**: `downloadFile`
**原始接口**: `interview.guide.infrastructure.file.FileStorageService`
**层次**: `Service`
**实现类**: `interview.guide.infrastructure.file.FileStorageService`
**源文件**: `app/src/main/java/interview/guide/infrastructure/file/FileStorageService.java`
**业务描述**: 从 S3 存储下载文件

## 方法签名

```java
public byte[] downloadFile(String fileKey)
```

## 业务说明

根据文件存储键从 S3 兼容存储下载文件，返回文件字节数组。文件不存在时抛出异常。

## 调用方式

Spring Bean 注入后直接调用：

```java
byte[] fileBytes = fileStorageService.downloadFile("resumes/2024/03/15/uuid_Resume.pdf");
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| fileKey | `String` | 文件存储键 |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `byte[]` — 文件字节数组 |
| 文件不存在 | 抛出 `BusinessException(STORAGE_DOWNLOAD_FAILED)` |