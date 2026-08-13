# getAll

## 基本信息

**方法名**: `getAll`
**原始接口**: `interview.guide.modules.interviewschedule.InterviewScheduleController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.interviewschedule.InterviewScheduleController`
**源文件**: `app/src/main/java/interview/guide/modules/interviewschedule/InterviewScheduleController.java`
**业务描述**: 获取面试记录列表，支持状态和时间过滤

## 方法签名

```java
@GetMapping("/api/interview-schedule")
public Result<List<InterviewScheduleDTO>> getAll(
    @RequestParam(required = false) String status,
    @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) LocalDateTime start,
    @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) LocalDateTime end)
```

## 业务说明

获取面试安排列表，支持按状态（如待面试/已完成/已取消）和时间范围过滤。

## 调用方式

Spring Boot REST Controller，通过 HTTP GET 调用：

```java
// HTTP GET /api/interview-schedule?status=PENDING&start=2024-01-01T00:00:00&end=2024-12-31T23:59:59
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| status | `String` | 状态过滤（可选） |
| start | `LocalDateTime` | 开始时间（可选，ISO 格式） |
| end | `LocalDateTime` | 结束时间（可选，ISO 格式） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(List<InterviewScheduleDTO>)` |