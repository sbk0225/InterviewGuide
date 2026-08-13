# getDefaultProvider

## 基本信息

**方法名**: `getDefaultProvider`
**原始接口**: `interview.guide.modules.llmprovider.controller.LlmProviderController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.llmprovider.controller.LlmProviderController`
**源文件**: `app/src/main/java/interview/guide/modules/llmprovider/controller/LlmProviderController.java`
**业务描述**: 获取默认 LLM 供应商配置

## 方法签名

```java
@GetMapping("/api/llm-provider/default-provider")
@RateLimit(dimension = RateLimit.Dimension.GLOBAL, count = 30)
public Result<DefaultProviderDTO> getDefaultProvider()
```

## 业务说明

获取系统默认的 LLM 供应商配置，用于 AI 对话和评估等场景。

## 调用方式

Spring Boot REST Controller，通过 HTTP GET 调用：

```java
// HTTP GET /api/llm-provider/default-provider
```

## 参数说明

无

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(DefaultProviderDTO)` |