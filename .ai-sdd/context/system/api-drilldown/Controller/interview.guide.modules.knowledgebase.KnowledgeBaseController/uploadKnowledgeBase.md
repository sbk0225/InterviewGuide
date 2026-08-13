# uploadKnowledgeBase

## 基本信息

**方法名**: `uploadKnowledgeBase`
**原始接口**: `interview.guide.modules.knowledgebase.KnowledgeBaseController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.knowledgebase.KnowledgeBaseController`
**源文件**: `app/src/main/java/interview/guide/modules/knowledgebase/KnowledgeBaseController.java`
**业务描述**: 上传知识库文件，支持指定名称和分类

## 方法签名

```java
@PostMapping(value = "/api/knowledgebase/upload", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
@RateLimit(dimension = RateLimit.Dimension.GLOBAL, count = 3)
@RateLimit(dimension = RateLimit.Dimension.IP, count = 3)
public Result<Map<String, Object>> uploadKnowledgeBase(
        @RequestParam("file") MultipartFile file,
        @RequestParam(value = "name", required = false) String name,
        @RequestParam(value = "category", required = false) String category)
```

## 业务说明

上传文件到知识库，自动进行解析和向量化处理。支持自定义名称和分类。受严格限流保护（每分钟 3 次）。

## 调用方式

Spring Boot REST Controller，通过 HTTP POST 调用：

```java
// HTTP POST /api/knowledgebase/upload
// Content-Type: multipart/form-data
// Body: file=@文档.pdf, name=可选名称, category=可选分类
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| file | `MultipartFile` | 上传的文件，支持 PDF、DOCX、TXT 等格式 |
| name | `String` | 知识库名称（可选，默认用文件名） |
| category | `String` | 知识库分类（可选） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(Map<String, Object>)` — 包含上传结果信息 |