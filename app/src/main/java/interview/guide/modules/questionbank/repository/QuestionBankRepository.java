package interview.guide.modules.questionbank.repository;

import interview.guide.modules.questionbank.entity.QuestionBankEntity;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

/**
 * 收藏题目 Repository
 * 提供 question_bank 表的数据访问方法
 */
@Repository
public interface QuestionBankRepository extends JpaRepository<QuestionBankEntity, Long>, JpaSpecificationExecutor<QuestionBankEntity> {

    /**
     * 幂等判断：根据用户、会话和题目MD5查找收藏记录
     */
    Optional<QuestionBankEntity> findByUserIdAndSessionIdAndQuestionMd5(
        Long userId, String sessionId, String questionMd5);

    /**
     * 分页查询用户收藏列表
     */
    Page<QuestionBankEntity> findByUserId(Long userId, Pageable pageable);

    /**
     * 按分类筛选
     */
    Page<QuestionBankEntity> findByUserIdAndCategory(Long userId, String category, Pageable pageable);

    /**
     * 按评分区间筛选
     */
    @Query("SELECT q FROM QuestionBankEntity q WHERE q.userId = :userId AND q.score BETWEEN :minScore AND :maxScore")
    Page<QuestionBankEntity> findByUserIdAndScoreBetween(
        @Param("userId") Long userId,
        @Param("minScore") Integer minScore,
        @Param("maxScore") Integer maxScore,
        Pageable pageable);

    /**
     * 按标签筛选（使用 PostgreSQL ANY 数组查询）
     */
    @Query(value = "SELECT * FROM question_bank WHERE user_id = :userId AND :tag = ANY(tags)",
           countQuery = "SELECT count(*) FROM question_bank WHERE user_id = :userId AND :tag = ANY(tags)",
           nativeQuery = true)
    Page<QuestionBankEntity> findByUserIdAndTag(
        @Param("userId") Long userId,
        @Param("tag") String tag,
        Pageable pageable);

    /**
     * 级联删除：删除某会话关联的所有收藏
     */
    void deleteBySessionId(String sessionId);

    /**
     * 查询某题是否已收藏（按会话ID和题目索引）
     */
    Optional<QuestionBankEntity> findByUserIdAndSessionIdAndQuestionIndex(
        Long userId, String sessionId, Integer questionIndex);

    /**
     * 批量查询用户的收藏题目ID列表（用于防重复收藏校验）
     */
    @Query("SELECT q.questionMd5 FROM QuestionBankEntity q WHERE q.userId = :userId AND q.sessionId = :sessionId")
    List<String> findQuestionMd5ByUserIdAndSessionId(
        @Param("userId") Long userId,
        @Param("sessionId") String sessionId);

    /**
     * 查询用户的收藏题目数量
     */
    long countByUserId(Long userId);

    /**
     * 统计包含指定标签的收藏题目数
     */
    @Query(value = "SELECT count(*) FROM question_bank WHERE user_id = :userId AND :tagName = ANY(tags)",
           nativeQuery = true)
    long countByUserIdAndTagName(@Param("userId") Long userId, @Param("tagName") String tagName);

    /**
     * 按标签更新：标签重命名时批量更新 tags 数组中的值
     */
    @Query(value = "UPDATE question_bank SET tags = array_replace(tags, :oldName, :newName), " +
           "updated_at = CURRENT_TIMESTAMP WHERE user_id = :userId AND :oldName = ANY(tags)",
           nativeQuery = true)
    void updateTagNameInQuestions(
        @Param("userId") Long userId,
        @Param("oldName") String oldName,
        @Param("newName") String newName);

    /**
     * 按标签删除：标签删除时从 tags 数组中移除该值
     */
    @Query(value = "UPDATE question_bank SET tags = array_remove(tags, :tagName), " +
           "updated_at = CURRENT_TIMESTAMP WHERE user_id = :userId AND :tagName = ANY(tags)",
           nativeQuery = true)
    void removeTagFromQuestions(
        @Param("userId") Long userId,
        @Param("tagName") String tagName);

    /**
     * 从题库出题：按收藏时间倒序获取用户的收藏题目
     */
    @Query("SELECT q FROM QuestionBankEntity q WHERE q.userId = :userId ORDER BY q.createdAt DESC")
    List<QuestionBankEntity> findByUserIdOrderByCreatedAtDesc(@Param("userId") Long userId);
}