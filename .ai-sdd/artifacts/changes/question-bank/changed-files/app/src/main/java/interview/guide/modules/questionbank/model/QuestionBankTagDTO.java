package interview.guide.modules.questionbank.model;

import java.time.LocalDateTime;

/**
 * 标签 DTO
 */
public record QuestionBankTagDTO(
    Long id,
    Long userId,
    String name,
    Boolean isPreset,
    int questionCount,
    LocalDateTime createdAt
) {}