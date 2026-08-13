# listSkills

## 基本信息

**方法名**: `listSkills`
**原始接口**: `interview.guide.modules.interview.skill.InterviewSkillController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.interview.skill.InterviewSkillController`
**源文件**: `app/src/main/java/interview/guide/modules/interview/skill/InterviewSkillController.java`
**业务描述**: 列出所有面试技能标签

## 方法签名

```java
@GetMapping("/api/interview/skills")
public Result<List<InterviewSkillService.SkillDTO>> listSkills()
```

## 业务说明

获取所有可用的面试技能标签列表，用于面试题生成时的技能维度选择。

## 调用方式

Spring Boot REST Controller，通过 HTTP GET 调用：

```java
// HTTP GET /api/interview/skills
```

## 参数说明

无

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(List<SkillDTO>)` |