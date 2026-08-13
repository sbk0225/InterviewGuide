# getResumeDetail

## 基本信息

**方法名**: `getResumeDetail`
**原始接口**: `interview.guide.modules.resume.ResumeController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.resume.ResumeController`
**源文件**: `app/src/main/java/interview/guide/modules/resume/ResumeController.java`
**业务描述**: 获取简历详情和分析历史

## 方法签名

```java
@GetMapping("/api/resumes/{id}/detail")
public Result<ResumeDetailDTO> getResumeDetail(@PathVariable Long id)
```

## 业务说明

获取指定简历的详细信息，包含简历内容、AI 分析评分、技能匹配度、改进建议等。

## 调用方式

Spring Boot REST Controller，通过 HTTP GET 调用：

```java
// HTTP GET /api/resumes/{id}/detail
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| id | `Long` | 简历 ID（路径变量） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(ResumeDetailDTO)` |