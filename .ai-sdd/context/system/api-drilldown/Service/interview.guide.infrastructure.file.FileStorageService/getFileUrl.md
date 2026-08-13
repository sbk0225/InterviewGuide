# getFileUrl

## 基本信息

**方法名**: `getFileUrl`
**原始接口**: `interview.guide.infrastructure.file.FileStorageService`
**层次**: `Service`
**实现类**: `interview.guide.infrastructure.file.FileStorageService`
**源文件**: `app/src/main/java/interview/guide/infrastructure/file/FileStorageService.java`
**业务描述**: 获取文件访问 URL

## 方法签名

```java
public String getFileUrl(String fileKey)
```

## 业务说明

根据文件存储键构造完整的文件访问 URL，格式为 `{endpoint}/{bucket}/{fileKey}`。

## 调用方式

Spring Bean 注入后直接调用：

```java
String url = fileStorageService.getFileUrl("resumes/2024/03/15/uuid_Resume.pdf");
// 返回: https://storage.example.com/interview-bucket/resumes/2024/03/15/uuid_Resume.pdf
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| fileKey | `String` | 文件存储键 |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `String` — 完整文件访问 URL |