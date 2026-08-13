# deleteResume

## 基本信息

**方法名**: `deleteResume`
**原始接口**: `interview.guide.modules.resume.ResumeController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.resume.ResumeController`
**源文件**: `app/src/main/java/interview/guide/modules/resume/ResumeController.java`
**业务描述**: 删除指定简历

## 方法签名

```java
@DeleteMapping("/api/resumes/{id}")
public Result<Void> deleteResume(@PathVariable Long id)
```

## 业务说明

根据简历 ID 删除对应的简历记录及其分析结果。

## 调用方式

Spring Boot REST Controller，通过 HTTP DELETE 调用：

```java
// HTTP DELETE /api/resumes/{id}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| id | `Long` | 简历 ID（路径变量） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(null)` |