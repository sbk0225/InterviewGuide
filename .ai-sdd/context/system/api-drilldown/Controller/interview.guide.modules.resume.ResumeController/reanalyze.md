# reanalyze

## 基本信息

**方法名**: `reanalyze`
**原始接口**: `interview.guide.modules.resume.ResumeController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.resume.ResumeController`
**源文件**: `app/src/main/java/interview/guide/modules/resume/ResumeController.java`
**业务描述**: 重新分析简历，用于失败后重试

## 方法签名

```java
@PostMapping("/api/resumes/{id}/reanalyze")
@RateLimit(dimension = RateLimit.Dimension.GLOBAL, count = 2)
@RateLimit(dimension = RateLimit.Dimension.IP, count = 2)
public Result<Void> reanalyze(@PathVariable Long id)
```

## 业务说明

对指定简历重新触发 AI 分析流程，用于分析失败后的手动重试。受严格限流保护（每分钟 2 次）。

## 调用方式

Spring Boot REST Controller，通过 HTTP POST 调用：

```java
// HTTP POST /api/resumes/{id}/reanalyze
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| id | `Long` | 简历 ID（路径变量） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(null)` |