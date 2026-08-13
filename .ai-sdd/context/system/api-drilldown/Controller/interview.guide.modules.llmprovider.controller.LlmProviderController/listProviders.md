# listProviders

## 基本信息

**方法名**: `listProviders`
**原始接口**: `interview.guide.modules.llmprovider.controller.LlmProviderController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.llmprovider.controller.LlmProviderController`
**源文件**: `app/src/main/java/interview/guide/modules/llmprovider/controller/LlmProviderController.java`
**业务描述**: 列出所有 LLM 供应商配置

## 方法签名

```java
@GetMapping("/api/llm-provider/list")
@RateLimit(dimension = RateLimit.Dimension.GLOBAL, count = 30)
public Result<List<ProviderDTO>> listProviders()
```

## 业务说明

获取所有已配置的 LLM 供应商列表，包含供应商名称、模型类型、状态等。

## 调用方式

Spring Boot REST Controller，通过 HTTP GET 调用：

```java
// HTTP GET /api/llm-provider/list
```

## 参数说明

无

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(List<ProviderDTO>)` |