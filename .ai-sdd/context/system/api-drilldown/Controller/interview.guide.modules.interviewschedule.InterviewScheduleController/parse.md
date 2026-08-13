# parse

## 基本信息

**方法名**: `parse`
**原始接口**: `interview.guide.modules.interviewschedule.InterviewScheduleController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.interviewschedule.InterviewScheduleController`
**源文件**: `app/src/main/java/interview/guide/modules/interviewschedule/InterviewScheduleController.java`
**业务描述**: 解析面试邀约文本

## 方法签名

```java
@PostMapping("/api/interview-schedule/parse")
public Result<ParseResponse> parse(@Valid @RequestBody ParseRequest request)
```

## 业务说明

解析面试邀约邮件或文本，提取公司名称、职位、面试时间、地点等结构化信息。

## 调用方式

Spring Boot REST Controller，通过 HTTP POST 调用：

```java
// HTTP POST /api/interview-schedule/parse
// Content-Type: application/json
// Body: {"rawText": "尊敬的xxx，邀请您参加Java开发工程师面试...", "source": "email"}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| request | `ParseRequest` | 解析请求，包含 `rawText`（原始文本）和 `source`（来源，如 email/manual） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(ParseResponse)` — 包含解析后的结构化数据 |