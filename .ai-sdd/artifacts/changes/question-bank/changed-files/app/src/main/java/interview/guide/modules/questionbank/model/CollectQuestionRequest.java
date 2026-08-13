package interview.guide.modules.questionbank.model;

import java.util.List;

/**
 * 收藏题目请求
 */
public record CollectQuestionRequest(
    String sessionId,
    int questionIndex,
    List<String> tags,
    String note
) {}