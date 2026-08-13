package interview.guide.modules.questionbank.repository;

import interview.guide.modules.questionbank.entity.QuestionBankTagEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

/**
 * 标签元信息 Repository
 * 提供 question_bank_tags 表的数据访问方法
 */
@Repository
public interface QuestionBankTagRepository extends JpaRepository<QuestionBankTagEntity, Long> {

    /**
     * 获取用户标签列表（含预设标签）
     */
    List<QuestionBankTagEntity> findByUserIdOrderByCreatedAtAsc(Long userId);

    /**
     * 按名称查找标签
     */
    Optional<QuestionBankTagEntity> findByUserIdAndName(Long userId, String name);

    /**
     * 检查标签名是否已存在
     */
    boolean existsByUserIdAndName(Long userId, String name);

    /**
     * 删除用户标签
     */
    void deleteByUserIdAndId(Long userId, Long id);

    /**
     * 获取预设标签列表
     */
    List<QuestionBankTagEntity> findByIsPresetTrue();

    /**
     * 获取用户自定义标签
     */
    List<QuestionBankTagEntity> findByUserIdAndIsPresetFalse(Long userId);

    /**
     * 统计用户标签数量
     */
    long countByUserId(Long userId);
}