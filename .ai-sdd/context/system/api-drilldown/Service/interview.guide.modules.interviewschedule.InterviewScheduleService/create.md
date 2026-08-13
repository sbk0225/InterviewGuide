# create

## 基本信息

**方法名**: `create`
**原始接口**: `InterviewScheduleService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.interviewschedule.service.InterviewScheduleService`
**源文件**: `app/src/main/java/.../InterviewScheduleService.java`
**业务描述**: 创建面试安排记录

## 方法签名

```java
@Transactional
public InterviewScheduleDTO create(CreateInterviewRequest request)
```

## 业务说明

- 使用 `BeanUtils.copyProperties` 将请求对象转为实体
- 初始状态设为 `PENDING`
- 保存到数据库后返回 DTO

## 调用方式

```java
// 由 InterviewScheduleController.create 调用
@PostMapping("/interview-schedule")
public Result<InterviewScheduleDTO> create(@Valid @RequestBody CreateInterviewRequest request) {
    InterviewScheduleDTO dto = scheduleService.create(request);
    return Result.success(dto);
}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| request.companyName | `String` | 公司名称 |
| request.position | `String` | 职位名称 |
| request.interviewTime | `LocalDateTime` | 面试时间 |
| request.interviewType | `String` | 面试类型（如 VIDEO/PHONE） |
| request.meetingLink | `String` | 会议链接（可选） |
| request.roundNumber | `Integer` | 面试轮次（可选） |
| request.interviewer | `String` | 面试官（可选） |
| request.notes | `String` | 备注（可选） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 创建成功 | `InterviewScheduleDTO` 包含 id、公司信息、时间、状态等 |