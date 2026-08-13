# create

## 基本信息

**方法名**: `create`
**原始接口**: `interview.guide.modules.interviewschedule.InterviewScheduleController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.interviewschedule.InterviewScheduleController`
**源文件**: `app/src/main/java/interview/guide/modules/interviewschedule/InterviewScheduleController.java`
**业务描述**: 创建面试记录

## 方法签名

```java
@PostMapping("/api/interview-schedule")
public Result<InterviewScheduleDTO> create(@Valid @RequestBody CreateInterviewRequest request)
```

## 业务说明

手动创建面试安排记录，包含公司名称、职位、面试时间、地点等信息。

## 调用方式

Spring Boot REST Controller，通过 HTTP POST 调用：

```java
// HTTP POST /api/interview-schedule
// Content-Type: application/json
// Body: {"companyName": "字节跳动", "position": "Java开发工程师", "interviewTime": "2024-03-15T14:00:00", ...}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| request | `CreateInterviewRequest` | 创建请求，包含公司、职位、面试时间、地点等 |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(InterviewScheduleDTO)` |