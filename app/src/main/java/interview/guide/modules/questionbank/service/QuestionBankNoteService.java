package interview.guide.modules.questionbank.service;

import interview.guide.common.exception.BusinessException;
import interview.guide.common.exception.ErrorCode;
import interview.guide.modules.questionbank.entity.QuestionBankEntity;
import interview.guide.modules.questionbank.model.QuestionBankDTO;
import interview.guide.modules.questionbank.repository.QuestionBankRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/**
 * 笔记管理服务
 * 提供笔记更新、删除功能，含长度校验
 */
@Service
public class QuestionBankNoteService {

    private static final Logger log = LoggerFactory.getLogger(QuestionBankNoteService.class);

    private static final int MAX_NOTE_LENGTH = 10000;

    private final QuestionBankRepository questionBankRepository;

    public QuestionBankNoteService(QuestionBankRepository questionBankRepository) {
        this.questionBankRepository = questionBankRepository;
    }

    /**
     * 更新笔记
     */
    @Transactional
    public QuestionBankDTO updateNote(Long userId, Long questionBankId, String note) {
        QuestionBankEntity entity = questionBankRepository.findById(questionBankId)
            .orElseThrow(() -> new BusinessException(ErrorCode.NOT_FOUND, "收藏记录不存在: " + questionBankId));

        if (!entity.getUserId().equals(userId)) {
            throw new BusinessException(ErrorCode.FORBIDDEN, "无权操作此收藏记录");
        }

        if (note != null && note.length() > MAX_NOTE_LENGTH) {
            throw new BusinessException(ErrorCode.BAD_REQUEST, "笔记长度不能超过" + MAX_NOTE_LENGTH + "字符");
        }

        entity.setNote(note);
        entity = questionBankRepository.save(entity);

        log.info("笔记更新成功: userId={}, questionBankId={}, noteLength={}",
            userId, questionBankId, note != null ? note.length() : 0);

        return toDTO(entity);
    }

    /**
     * 删除笔记（置为 NULL）
     */
    @Transactional
    public void deleteNote(Long userId, Long questionBankId) {
        QuestionBankEntity entity = questionBankRepository.findById(questionBankId)
            .orElseThrow(() -> new BusinessException(ErrorCode.NOT_FOUND, "收藏记录不存在: " + questionBankId));

        if (!entity.getUserId().equals(userId)) {
            throw new BusinessException(ErrorCode.FORBIDDEN, "无权操作此收藏记录");
        }

        entity.setNote(null);
        questionBankRepository.save(entity);

        log.info("笔记删除成功: userId={}, questionBankId={}", userId, questionBankId);
    }

    private QuestionBankDTO toDTO(QuestionBankEntity entity) {
        return new QuestionBankDTO(
            entity.getId(),
            entity.getUserId(),
            entity.getSessionId(),
            entity.getQuestionIndex(),
            entity.getQuestion(),
            entity.getQuestionType(),
            entity.getCategory(),
            entity.getScore(),
            entity.getFeedback(),
            entity.getTags(),
            entity.getNote(),
            entity.getCreatedAt(),
            entity.getUpdatedAt()
        );
    }
}