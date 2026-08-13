package interview.guide.modules.questionbank.model;

import java.time.LocalDateTime;
import java.util.List;

/**
 * 收藏题目 DTO
 * 列表查询时不返回 note 字段，详情查询时返回完整信息
 */
public record QuestionBankDTO(
    Long id,
    Long userId,
    String sessionId,
    Integer questionIndex,
    String question,
    String questionType,
    String category,
    Integer score,
    String feedback,
    List<String> tags,
    String note,
    LocalDateTime createdAt,
    LocalDateTime updatedAt
) {}