# getAllResumes

## 基本信息

**方法名**: `getAllResumes`
**原始接口**: `interview.guide.modules.resume.ResumeController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.resume.ResumeController`
**源文件**: `app/src/main/java/interview/guide/modules/resume/ResumeController.java`
**业务描述**: 获取所有简历列表

## 方法签名

```java
@GetMapping("/api/resumes")
public Result<List<ResumeListItemDTO>> getAllResumes()
```

## 业务说明

获取所有已上传简历的概要列表，包含简历 ID、文件名、评分、上传时间等。

## 调用方式

Spring Boot REST Controller，通过 HTTP GET 调用：

```java
// HTTP GET /api/resumes
```

## 参数说明

无

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(List<ResumeListItemDTO>)` |