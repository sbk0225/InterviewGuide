# getReport

## 基本信息

**方法名**: `getReport`
**原始接口**: `interview.guide.modules.interview.InterviewController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.interview.InterviewController`
**源文件**: `app/src/main/java/interview/guide/modules/interview/InterviewController.java`
**业务描述**: 生成面试评估报告

## 方法签名

```java
@GetMapping("/api/interview/sessions/{sessionId}/report")
public Result<InterviewReportDTO> getReport(@PathVariable String sessionId)
```

## 业务说明

为已完成的面试会话生成综合评估报告，包含各题评分、总评、技能维度和改进建议等。

## 调用方式

Spring Boot REST Controller，通过 HTTP GET 调用：

```java
// HTTP GET /api/interview/sessions/{sessionId}/report
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sessionId | `String` | 面试会话 ID（路径变量） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(InterviewReportDTO)` — 完整的面试评估报告 |