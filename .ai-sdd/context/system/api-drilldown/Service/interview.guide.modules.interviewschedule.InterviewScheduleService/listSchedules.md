# listSchedules

## 基本信息

**方法名**: `listSchedules`
**原始接口**: `InterviewScheduleService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.interviewschedule.service.InterviewScheduleService`
**源文件**: `app/src/main/java/.../InterviewScheduleService.java`
**业务描述**: 获取面试安排列表，支持按状态或时间范围过滤

## 方法签名

```java
public List<InterviewScheduleDTO> getAll(String status, LocalDateTime start, LocalDateTime end)
```

## 业务说明

- 三种查询模式：
  - 同时指定 `start` 和 `end`：按时间范围查询
  - 仅指定 `status`：按状态过滤
  - 均不指定：返回全部记录
- 状态值对应 `InterviewStatus` 枚举

## 调用方式

```java
// 由 InterviewScheduleController.getAll 调用
@GetMapping("/interview-schedule")
public Result<List<InterviewScheduleDTO>> getAll(
    @RequestParam(required = false) String status,
    @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) LocalDateTime start,
    @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) LocalDateTime end) {
    List<InterviewScheduleDTO> list = scheduleService.getAll(status, start, end);
    return Result.success(list);
}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| status | `String` | 状态过滤（可选，如 PENDING/CONFIRMED/COMPLETED） |
| start | `LocalDateTime` | 开始时间（可选，需与 end 同时使用） |
| end | `LocalDateTime` | 结束时间（可选，需与 start 同时使用） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 查询成功 | `List<InterviewScheduleDTO>` 面试安排列表 |
| 无匹配 | 空列表 |