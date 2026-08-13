# getSkill

## 基本信息

**方法名**: `getSkill`
**原始接口**: `interview.guide.modules.interview.skill.InterviewSkillController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.interview.skill.InterviewSkillController`
**源文件**: `app/src/main/java/interview/guide/modules/interview/skill/InterviewSkillController.java`
**业务描述**: 获取技能标签详情

## 方法签名

```java
@GetMapping("/api/interview/skills/{id}")
public Result<InterviewSkillService.SkillDTO> getSkill(@PathVariable String id)
```

## 业务说明

根据技能 ID 获取单个技能标签的详细信息。

## 调用方式

Spring Boot REST Controller，通过 HTTP GET 调用：

```java
// HTTP GET /api/interview/skills/{id}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| id | `String` | 技能 ID（路径变量） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(SkillDTO)` |