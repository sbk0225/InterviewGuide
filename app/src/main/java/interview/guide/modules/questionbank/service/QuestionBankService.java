package interview.guide.modules.questionbank.service;

import interview.guide.common.exception.BusinessException;
import interview.guide.common.exception.ErrorCode;
import interview.guide.modules.interview.model.InterviewSessionDTO;
import interview.guide.modules.interview.service.InterviewPersistenceService;
import interview.guide.modules.interview.service.InterviewSessionService;
import interview.guide.modules.questionbank.entity.QuestionBankEntity;
import interview.guide.modules.questionbank.model.QuestionBankDTO;
import interview.guide.modules.questionbank.repository.QuestionBankRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;

import jakarta.persistence.criteria.Predicate;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.List;

/**
 * 收藏管理服务
 * 提供收藏、取消收藏、分页查询、详情查看等功能
 */
@Service
public class QuestionBankService {

    private static final Logger log = LoggerFactory.getLogger(QuestionBankService.class);

    private static final int MAX_TAGS_PER_QUESTION = 10;
    private static final int MAX_NOTE_LENGTH = 10000;
    private static final int DEFAULT_PAGE_SIZE = 20;

    private final QuestionBankRepository questionBankRepository;
    private final InterviewSessionService interviewSessionService;
    private final InterviewPersistenceService persistenceService;

    public QuestionBankService(QuestionBankRepository questionBankRepository,
                                InterviewSessionService interviewSessionService,
                                InterviewPersistenceService persistenceService) {
        this.questionBankRepository = questionBankRepository;
        this.interviewSessionService = interviewSessionService;
        this.persistenceService = persistenceService;
    }

    /**
     * 收藏题目
     * 幂等：同一 user_id + session_id + question_md5 重复收藏时更新 tags/note/updated_at
     */
    @Transactional
    public QuestionBankDTO collectQuestion(Long userId, String sessionId, int questionIndex,
                                            List<String> tags, String note) {
        // 1. 校验 session 存在性
        InterviewSessionDTO session;
        try {
            session = interviewSessionService.getSession(sessionId);
        } catch (BusinessException e) {
            throw new BusinessException(ErrorCode.INTERVIEW_SESSION_NOT_FOUND, "面试会话不存在: " + sessionId);
        }
        if (session == null) {
            throw new BusinessException(ErrorCode.INTERVIEW_SESSION_NOT_FOUND, "面试会话不存在: " + sessionId);
        }

        // 2. 获取题目详情
        var questions = session.questions();
        if (questions == null || questionIndex < 0 || questionIndex >= questions.size()) {
            throw new BusinessException(ErrorCode.INTERVIEW_QUESTION_NOT_FOUND, "题目索引无效: " + questionIndex);
        }
        var questionDTO = questions.get(questionIndex);

        // 3. 计算 question_md5
        String questionMd5 = md5(questionDTO.question());

        // 4. 校验 tags 和 note
        if (tags != null && tags.size() > MAX_TAGS_PER_QUESTION) {
            throw new BusinessException(ErrorCode.BAD_REQUEST, "标签数量不能超过" + MAX_TAGS_PER_QUESTION + "个");
        }
        if (note != null && note.length() > MAX_NOTE_LENGTH) {
            throw new BusinessException(ErrorCode.BAD_REQUEST, "笔记长度不能超过" + MAX_NOTE_LENGTH + "字符");
        }

        // 5. 查询是否存在已有记录（幂等）
        var existingOpt = questionBankRepository.findByUserIdAndSessionIdAndQuestionMd5(
            userId, sessionId, questionMd5);

        QuestionBankEntity entity;
        if (existingOpt.isPresent()) {
            // 更新已有记录
            entity = existingOpt.get();
            if (tags != null) {
                entity.setTags(tags);
            }
            if (note != null) {
                entity.setNote(note);
            }
        } else {
            // 新建记录
            entity = new QuestionBankEntity();
            entity.setUserId(userId);
            entity.setSessionId(sessionId);
            entity.setQuestionIndex(questionIndex);
            entity.setQuestion(questionDTO.question());
            entity.setQuestionMd5(questionMd5);
            entity.setQuestionType(questionDTO.type() != null ? questionDTO.type() : "GENERAL");
            entity.setCategory(questionDTO.category());
            entity.setScore(questionDTO.score());
            entity.setFeedback(questionDTO.feedback());
            entity.setTags(tags != null ? tags : new ArrayList<>());
            entity.setNote(note);
        }

        entity = questionBankRepository.save(entity);
        log.info("题目收藏成功: userId={}, sessionId={}, questionIndex={}, questionBankId={}",
            userId, sessionId, questionIndex, entity.getId());

        return toDTO(entity);
    }

    /**
     * 取消收藏
     */
    @Transactional
    public void uncollectQuestion(Long userId, Long questionBankId) {
        QuestionBankEntity entity = questionBankRepository.findById(questionBankId)
            .orElseThrow(() -> new BusinessException(ErrorCode.NOT_FOUND, "收藏记录不存在: " + questionBankId));

        if (!entity.getUserId().equals(userId)) {
            throw new BusinessException(ErrorCode.FORBIDDEN, "无权操作此收藏记录");
        }

        questionBankRepository.delete(entity);
        log.info("取消收藏成功: userId={}, questionBankId={}", userId, questionBankId);
    }

    /**
     * 分页查询收藏列表
     */
    public Page<QuestionBankDTO> listQuestions(Long userId, int page, int size,
                                                String category, List<String> tags,
                                                Integer scoreMin, Integer scoreMax) {
        if (size <= 0) {
            size = DEFAULT_PAGE_SIZE;
        }
        Pageable pageable = PageRequest.of(page, size, Sort.by(Sort.Direction.DESC, "createdAt"));

        Specification<QuestionBankEntity> spec = (root, query, cb) -> {
            List<Predicate> predicates = new ArrayList<>();
            predicates.add(cb.equal(root.get("userId"), userId));

            if (StringUtils.hasText(category)) {
                predicates.add(cb.equal(root.get("category"), category));
            }
            if (tags != null && !tags.isEmpty()) {
                // 使用 JPQL MEMBER OF 查询
                predicates.add(root.get("tags").in(tags));
            }
            if (scoreMin != null) {
                predicates.add(cb.greaterThanOrEqualTo(root.get("score"), scoreMin));
            }
            if (scoreMax != null) {
                predicates.add(cb.lessThanOrEqualTo(root.get("score"), scoreMax));
            }

            return cb.and(predicates.toArray(new Predicate[0]));
        };

        Page<QuestionBankEntity> entityPage = questionBankRepository.findAll(spec, pageable);
        return entityPage.map(this::toListDTO);
    }

    /**
     * 获取题目详情（含笔记）
     */
    public QuestionBankDTO getQuestionDetail(Long userId, Long questionBankId) {
        QuestionBankEntity entity = questionBankRepository.findById(questionBankId)
            .orElseThrow(() -> new BusinessException(ErrorCode.NOT_FOUND, "收藏记录不存在: " + questionBankId));

        if (!entity.getUserId().equals(userId)) {
            throw new BusinessException(ErrorCode.FORBIDDEN, "无权访问此收藏记录");
        }

        return toDTO(entity);
    }

    /**
     * 按会话和题目索引查询收藏状态
     */
    public QuestionBankDTO getQuestionBySession(Long userId, String sessionId, int questionIndex) {
        return questionBankRepository.findByUserIdAndSessionIdAndQuestionIndex(userId, sessionId, questionIndex)
            .map(this::toDTO)
            .orElse(null);
    }

    /**
     * 按会话ID删除收藏（审计/清理备用）
     */
    @Transactional
    public void deleteBySessionId(String sessionId) {
        questionBankRepository.deleteBySessionId(sessionId);
        log.info("按会话删除收藏记录: sessionId={}", sessionId);
    }

    // ========== 内部方法 ==========

    private String md5(String input) {
        try {
            MessageDigest md = MessageDigest.getInstance("MD5");
            byte[] digest = md.digest(input.getBytes());
            return HexFormat.of().formatHex(digest);
        } catch (NoSuchAlgorithmException e) {
            throw new RuntimeException("MD5算法不可用", e);
        }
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

    /**
     * 列表查询用的 DTO（不返回 note）
     */
    private QuestionBankDTO toListDTO(QuestionBankEntity entity) {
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
            null,  // 列表不返回笔记
            entity.getCreatedAt(),
            entity.getUpdatedAt()
        );
    }
}