package interview.guide.modules.questionbank.service;

import interview.guide.common.exception.BusinessException;
import interview.guide.common.exception.ErrorCode;
import interview.guide.modules.questionbank.entity.QuestionBankTagEntity;
import interview.guide.modules.questionbank.model.QuestionBankTagDTO;
import interview.guide.modules.questionbank.repository.QuestionBankRepository;
import interview.guide.modules.questionbank.repository.QuestionBankTagRepository;
import jakarta.annotation.PostConstruct;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.stream.Collectors;
import java.util.stream.Stream;

/**
 * 标签管理服务
 * 提供标签 CRUD、合并、删除同步、预设标签初始化等功能
 */
@Service
public class QuestionBankTagService {

    private static final Logger log = LoggerFactory.getLogger(QuestionBankTagService.class);

    private static final int MAX_TAG_NAME_LENGTH = 64;

    private final QuestionBankTagRepository tagRepository;
    private final QuestionBankRepository questionBankRepository;

    public QuestionBankTagService(QuestionBankTagRepository tagRepository,
                                   QuestionBankRepository questionBankRepository) {
        this.tagRepository = tagRepository;
        this.questionBankRepository = questionBankRepository;
    }

    /**
     * 应用启动时初始化预设标签
     */
    @PostConstruct
    @Transactional
    public void initPresetTags() {
        List<QuestionBankTagEntity> existingPresets = tagRepository.findByIsPresetTrue();
        if (!existingPresets.isEmpty()) {
            log.info("预设标签已存在，跳过初始化: count={}", existingPresets.size());
            return;
        }

        String[] presetNames = {"待复习", "已掌握", "重点", "易错"};
        for (String name : presetNames) {
            QuestionBankTagEntity entity = new QuestionBankTagEntity();
            entity.setUserId(0L);
            entity.setName(name);
            entity.setIsPreset(true);
            tagRepository.save(entity);
        }
        log.info("预设标签初始化完成: count={}", presetNames.length);
    }

    /**
     * 获取用户标签列表（含预设标签）
     */
    public List<QuestionBankTagDTO> listTags(Long userId) {
        // 查询用户自定义标签
        List<QuestionBankTagEntity> userTags = tagRepository.findByUserIdAndIsPresetFalse(userId);
        // 查询预设标签（对所有用户可见）
        List<QuestionBankTagEntity> presetTags = tagRepository.findByIsPresetTrue();

        // 合并并排序
        List<QuestionBankTagEntity> allTags = Stream.concat(userTags.stream(), presetTags.stream())
            .sorted(Comparator.comparing(QuestionBankTagEntity::getCreatedAt))
            .collect(Collectors.toList());

        return allTags.stream()
            .map(this::toDTOWithCount)
            .collect(Collectors.toList());
    }

    /**
     * 创建自定义标签
     */
    @Transactional
    public QuestionBankTagDTO createTag(Long userId, String tagName) {
        if (tagName == null || tagName.trim().isEmpty()) {
            throw new BusinessException(ErrorCode.BAD_REQUEST, "标签名称不能为空");
        }
        if (tagName.length() > MAX_TAG_NAME_LENGTH) {
            throw new BusinessException(ErrorCode.BAD_REQUEST, "标签名称长度不能超过" + MAX_TAG_NAME_LENGTH + "字符");
        }

        String trimmedName = tagName.trim();
        if (tagRepository.existsByUserIdAndName(userId, trimmedName)) {
            throw new BusinessException(ErrorCode.BAD_REQUEST, "标签名称已存在: " + trimmedName);
        }

        QuestionBankTagEntity entity = new QuestionBankTagEntity();
        entity.setUserId(userId);
        entity.setName(trimmedName);
        entity.setIsPreset(false);
        entity = tagRepository.save(entity);

        log.info("标签创建成功: userId={}, tagName={}, tagId={}", userId, trimmedName, entity.getId());
        return toDTO(entity, 0);
    }

    /**
     * 重命名标签（同步更新收藏题目中的标签名）
     */
    @Transactional
    public QuestionBankTagDTO renameTag(Long userId, Long tagId, String newName) {
        QuestionBankTagEntity entity = tagRepository.findById(tagId)
            .orElseThrow(() -> new BusinessException(ErrorCode.NOT_FOUND, "标签不存在: " + tagId));

        if (!entity.getUserId().equals(userId)) {
            throw new BusinessException(ErrorCode.FORBIDDEN, "无权操作此标签");
        }
        if (entity.getIsPreset()) {
            throw new BusinessException(ErrorCode.BAD_REQUEST, "预设标签不可重命名");
        }

        if (newName == null || newName.trim().isEmpty()) {
            throw new BusinessException(ErrorCode.BAD_REQUEST, "标签名称不能为空");
        }
        String trimmedNewName = newName.trim();
        if (trimmedNewName.length() > MAX_TAG_NAME_LENGTH) {
            throw new BusinessException(ErrorCode.BAD_REQUEST, "标签名称长度不能超过" + MAX_TAG_NAME_LENGTH + "字符");
        }

        String oldName = entity.getName();
        entity.setName(trimmedNewName);
        tagRepository.save(entity);

        // 同步更新收藏题目中的标签名
        questionBankRepository.updateTagNameInQuestions(userId, oldName, trimmedNewName);

        log.info("标签重命名成功: userId={}, tagId={}, oldName={}, newName={}",
            userId, tagId, oldName, trimmedNewName);

        int questionCount = countQuestionsByTag(userId, trimmedNewName);
        return toDTO(entity, questionCount);
    }

    /**
     * 合并标签（源标签合并到目标标签，删除源标签）
     */
    @Transactional
    public void mergeTags(Long userId, Long sourceTagId, Long targetTagId) {
        if (sourceTagId.equals(targetTagId)) {
            throw new BusinessException(ErrorCode.BAD_REQUEST, "源标签和目标标签不能相同");
        }

        QuestionBankTagEntity source = tagRepository.findById(sourceTagId)
            .orElseThrow(() -> new BusinessException(ErrorCode.NOT_FOUND, "源标签不存在: " + sourceTagId));
        QuestionBankTagEntity target = tagRepository.findById(targetTagId)
            .orElseThrow(() -> new BusinessException(ErrorCode.NOT_FOUND, "目标标签不存在: " + targetTagId));

        if (!source.getUserId().equals(userId) || !target.getUserId().equals(userId)) {
            throw new BusinessException(ErrorCode.FORBIDDEN, "无权操作此标签");
        }

        String sourceName = source.getName();
        String targetName = target.getName();

        // 更新收藏题目中的标签名
        questionBankRepository.updateTagNameInQuestions(userId, sourceName, targetName);

        // 删除源标签
        tagRepository.delete(source);

        log.info("标签合并成功: userId={}, sourceTagId={}({}), targetTagId={}({})",
            userId, sourceTagId, sourceName, targetTagId, targetName);
    }

    /**
     * 删除标签（同步更新收藏题目中的标签数组）
     */
    @Transactional
    public void deleteTag(Long userId, Long tagId) {
        QuestionBankTagEntity entity = tagRepository.findById(tagId)
            .orElseThrow(() -> new BusinessException(ErrorCode.NOT_FOUND, "标签不存在: " + tagId));

        if (!entity.getUserId().equals(userId)) {
            throw new BusinessException(ErrorCode.FORBIDDEN, "无权操作此标签");
        }
        if (entity.getIsPreset()) {
            throw new BusinessException(ErrorCode.BAD_REQUEST, "预设标签不可删除");
        }

        String tagName = entity.getName();

        // 从收藏题目中移除该标签
        questionBankRepository.removeTagFromQuestions(userId, tagName);

        // 删除标签记录
        tagRepository.delete(entity);

        log.info("标签删除成功: userId={}, tagId={}, tagName={}", userId, tagId, tagName);
    }

    /**
     * 为题目标签添加标签
     */
    @Transactional
    public void addTagToQuestion(Long userId, Long questionBankId, String tagName) {
        var questionEntity = questionBankRepository.findById(questionBankId)
            .orElseThrow(() -> new BusinessException(ErrorCode.NOT_FOUND, "收藏记录不存在: " + questionBankId));

        if (!questionEntity.getUserId().equals(userId)) {
            throw new BusinessException(ErrorCode.FORBIDDEN, "无权操作此收藏记录");
        }

        // 校验标签数量上限
        List<String> currentTags = questionEntity.getTags();
        if (currentTags != null && currentTags.size() >= MAX_TAG_NAME_LENGTH) {
            throw new BusinessException(ErrorCode.BAD_REQUEST, "单题标签数量不能超过10个");
        }

        // 校验标签存在性
        if (!tagRepository.existsByUserIdAndName(userId, tagName)) {
            // 预设标签对所有用户可见
            boolean isPreset = tagRepository.findByIsPresetTrue().stream()
                .anyMatch(t -> t.getName().equals(tagName));
            if (!isPreset) {
                throw new BusinessException(ErrorCode.NOT_FOUND, "标签不存在: " + tagName);
            }
        }

        // 幂等添加
        if (currentTags == null) {
            currentTags = new ArrayList<>();
        }
        if (!currentTags.contains(tagName)) {
            currentTags.add(tagName);
            questionEntity.setTags(currentTags);
            questionBankRepository.save(questionEntity);
        }

        log.info("题目标签添加成功: userId={}, questionBankId={}, tagName={}", userId, questionBankId, tagName);
    }

    /**
     * 移除题目标签
     */
    @Transactional
    public void removeTagFromQuestion(Long userId, Long questionBankId, String tagName) {
        var questionEntity = questionBankRepository.findById(questionBankId)
            .orElseThrow(() -> new BusinessException(ErrorCode.NOT_FOUND, "收藏记录不存在: " + questionBankId));

        if (!questionEntity.getUserId().equals(userId)) {
            throw new BusinessException(ErrorCode.FORBIDDEN, "无权操作此收藏记录");
        }

        List<String> currentTags = questionEntity.getTags();
        if (currentTags != null) {
            currentTags.remove(tagName);
            questionEntity.setTags(currentTags);
            questionBankRepository.save(questionEntity);
        }

        log.info("题目标签移除成功: userId={}, questionBankId={}, tagName={}", userId, questionBankId, tagName);
    }

    // ========== 内部方法 ==========

    private int countQuestionsByTag(Long userId, String tagName) {
        // 使用原生查询统计
        return questionBankRepository.findByUserIdAndTag(userId, tagName,
                org.springframework.data.domain.PageRequest.of(0, 1)).getTotalPages();
    }

    private QuestionBankTagDTO toDTO(QuestionBankTagEntity entity, int questionCount) {
        return new QuestionBankTagDTO(
            entity.getId(),
            entity.getUserId(),
            entity.getName(),
            entity.getIsPreset(),
            questionCount,
            entity.getCreatedAt()
        );
    }

    private QuestionBankTagDTO toDTOWithCount(QuestionBankTagEntity entity) {
        int count = 0;
        try {
            count = (int) questionBankRepository.countByUserIdAndTagName(entity.getUserId(), entity.getName());
        } catch (Exception e) {
            log.warn("统计标签题目数失败: tagId={}, tagName={}", entity.getId(), entity.getName());
        }
        return toDTO(entity, count);
    }
}