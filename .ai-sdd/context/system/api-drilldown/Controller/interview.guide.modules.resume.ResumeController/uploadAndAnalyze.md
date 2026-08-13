# uploadAndAnalyze

## 基本信息

**方法名**: `uploadAndAnalyze`
**原始接口**: `interview.guide.modules.resume.ResumeController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.resume.ResumeController`
**源文件**: `app/src/main/java/interview/guide/modules/resume/ResumeController.java`
**业务描述**: 上传简历文件并获取 AI 分析结果

## 方法签名

```java
@PostMapping(value = "/api/resumes/upload", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
@RateLimit(dimension = RateLimit.Dimension.GLOBAL, count = 5)
@RateLimit(dimension = RateLimit.Dimension.IP, count = 5)
public Result<Map<String, Object>> uploadAndAnalyze(@RequestParam("file") MultipartFile file)
```

## 业务说明

上传简历文件（支持 PDF、DOCX、DOC、TXT、MD 等格式），自动进行 AI 解析和评分分析。检测到重复简历时直接返回历史分析结果。受双重限流保护（每分钟 5 次）。

## 调用方式

Spring Boot REST Controller，通过 HTTP POST 调用：

```java
// HTTP POST /api/resumes/upload
// Content-Type: multipart/form-data
// Body: file=@简历.pdf
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| file | `MultipartFile` | 简历文件，支持 PDF/DOCX/DOC/TXT/MD 格式 |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 新简历 | `Result.success(Map<String, Object>)` — 包含评分、分析结果 |
| 重复简历 | `Result.success("检测到相同简历，已返回历史分析结果", Map)` |