# parseSchedule

## 基本信息

**方法名**: `parseSchedule`
**原始接口**: `InterviewScheduleService`（实际实现位于 `InterviewParseService`）
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.interviewschedule.service.InterviewParseService`
**源文件**: `app/src/main/java/.../InterviewParseService.java`
**业务描述**: 解析面试邀约文本，提取面试安排信息

## 方法签名

```java
public ParseResponse parse(String rawText, String source)
```

## 业务说明

- 三步解析策略：
  1. 规则解析：根据 `source` 类型（feishu/tencent/zoom）使用正则提取信息
  2. AI 解析：规则解析失败时使用 LLM 提取
  3. 全部失败：返回失败响应
- 支持飞书、腾讯会议、Zoom 三种格式的规则解析
- 提取字段：公司、职位、面试时间、会议链接、面试官、轮次等

## 调用方式

```java
// 由 InterviewScheduleController.parse 调用
@PostMapping("/interview-schedule/parse")
public Result<ParseResponse> parse(@Valid @RequestBody ParseRequest request) {
    ParseResponse response = parseService.parse(request.getRawText(), request.getSource());
    return Result.success(response);
}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| rawText | `String` | 面试邀约原始文本 |
| source | `String` | 来源平台（feishu/tencent/zoom，null 时自动检测） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 解析成功 | `ParseResponse` 包含 `success=true`、`CreateInterviewRequest`、置信度、来源 |
| 解析失败 | `ParseResponse` 包含 `success=false` 和错误消息 |