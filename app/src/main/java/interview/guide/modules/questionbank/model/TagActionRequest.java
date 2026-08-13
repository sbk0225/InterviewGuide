package interview.guide.modules.questionbank.model;

/**
 * 标签操作请求（添加标签、创建标签、重命名标签）
 */
public record TagActionRequest(
    String name,
    String tagName
) {}