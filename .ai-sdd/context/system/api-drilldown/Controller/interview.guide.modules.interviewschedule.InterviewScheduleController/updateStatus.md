# updateStatus

## 基本信息

**方法名**: `updateStatus`
**原始接口**: `interview.guide.modules.interviewschedule.InterviewScheduleController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.interviewschedule.InterviewScheduleController`
**源文件**: `app/src/main/java/interview/guide/modules/interviewschedule/InterviewScheduleController.java`
**业务描述**: 更新面试状态

## 方法签名

```java
@RequestMapping(path = "/api/interview-schedule/{id}/status", method = {RequestMethod.PATCH, RequestMethod.PUT})
public Result<InterviewScheduleDTO> updateStatus(
    @PathVariable Long id,
    @RequestParam InterviewStatus status)
```

## 业务说明

更新面试安排的状态，如标记为已面试、已取消等。支持 PATCH 和 PUT 两种 HTTP 方法。

## 调用方式

Spring Boot REST Controller，通过 PATCH/PUT 调用：

```java
// PATCH /api/interview-schedule/{id}/status?status=INTERVIEWED
// PUT /api/interview-schedule/{id}/status?status=CANCELLED
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| id | `Long` | 面试记录 ID（路径变量） |
| status | `InterviewStatus` | 新状态（请求参数），枚举值 |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(InterviewScheduleDTO)` |