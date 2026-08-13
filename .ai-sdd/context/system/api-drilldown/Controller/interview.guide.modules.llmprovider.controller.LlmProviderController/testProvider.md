# testProvider

## 基本信息

**方法名**: `testProvider`
**原始接口**: `interview.guide.modules.llmprovider.controller.LlmProviderController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.llmprovider.controller.LlmProviderController`
**源文件**: `app/src/main/java/interview/guide/modules/llmprovider/controller/LlmProviderController.java`
**业务描述**: 测试 LLM 供应商连接

## 方法签名

```java
@PostMapping("/api/llm-provider/{id}/test")
@RateLimit(dimension = RateLimit.Dimension.GLOBAL, count = 10)
public Result<ProviderTestResult> testProvider(@PathVariable String id)
```

## 业务说明

测试指定 LLM 供应商的连通性，发送测试请求并返回响应结果和延迟信息。

## 调用方式

Spring Boot REST Controller，通过 HTTP POST 调用：

```java
// HTTP POST /api/llm-provider/{id}/test
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| id | `String` | 供应商 ID（路径变量） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success(ProviderTestResult)` — 包含测试结果和延迟 |
| 失败 | 异常由全局异常处理器处理 |