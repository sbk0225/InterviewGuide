# uploadResume

## 基本信息

**方法名**: `uploadResume`
**原始接口**: `interview.guide.infrastructure.file.FileStorageService`
**层次**: `Service`
**实现类**: `interview.guide.infrastructure.file.FileStorageService`
**源文件**: `app/src/main/java/interview/guide/infrastructure/file/FileStorageService.java`
**业务描述**: 上传简历文件到 S3 兼容存储

## 方法签名

```java
public String uploadResume(MultipartFile file)
```

## 业务说明

将简历文件上传到 S3 兼容存储（RustFS），自动生成按日期分层的文件键，返回文件存储键。文件名中的汉字自动转换为拼音。

## 调用方式

Spring Bean 注入后直接调用：

```java
@Autowired
private FileStorageService fileStorageService;

String fileKey = fileStorageService.uploadResume(multipartFile);
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| file | `MultipartFile` | 简历文件，支持 PDF/DOCX/TXT 等格式 |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `String` — 文件存储键（如 `resumes/2024/03/15/uuid_Resume.pdf`） |
| 失败 | 抛出 `BusinessException(STORAGE_UPLOAD_FAILED)` |