# exportPdf

## 基本信息

**方法名**: `exportPdf`
**原始接口**: `PdfExportService`
**层次**: Service（基础设施层）
**实现类**: `interview.guide.infrastructure.export.PdfExportService`
**源文件**: `app/src/main/java/.../PdfExportService.java`
**业务描述**: 导出 PDF 报告（简历分析报告或面试报告）

## 方法签名

```java
public byte[] exportResumeAnalysis(ResumeEntity resume, ResumeAnalysisResponse analysis)
public byte[] exportInterviewReport(InterviewSessionEntity session)
```

## 业务说明

- 使用 iText 7 生成 PDF，支持中文（内嵌朱雀仿宋字体）
- `exportResumeAnalysis`：导出简历分析报告，包含基本信息、各维度评分、优势亮点、改进建议
- `exportInterviewReport`：导出面试报告，包含面试信息、综合评分、总体评价、优势、改进建议、问答详情
- 评分颜色：>=80 绿色，>=60 黄色，<60 红色
- 特殊字符清理：移除 emoji 等可能导致字体问题的字符

## 调用方式

```java
// 由 Controller 层调用
byte[] pdfBytes = pdfExportService.exportInterviewReport(session);
// 返回给前端下载
HttpServletResponse response.setContentType("application/pdf");
response.getOutputStream().write(pdfBytes);
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| resume | `ResumeEntity` | 简历实体（包含文件名、上传时间等） |
| analysis | `ResumeAnalysisResponse` | 简历分析结果（包含评分、建议等） |
| session | `InterviewSessionEntity` | 面试会话实体（包含题目、答案、评分等） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 导出成功 | `byte[]` PDF 文件字节数组 |
| 字体缺失 | 抛出 `BusinessException(EXPORT_PDF_FAILED)` |
| 生成失败 | 抛出 `BusinessException(EXPORT_PDF_FAILED)` |