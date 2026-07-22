package interview.guide.modules.interview.repository;

import interview.guide.modules.interview.model.InterviewSessionKnowledgeBaseEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

/**
 * 面试会话与知识库关联Repository
 */
@Repository
public interface InterviewSessionKnowledgeBaseRepository extends JpaRepository<InterviewSessionKnowledgeBaseEntity, Long> {

    /**
     * 根据会话ID查找关联记录
     */
    List<InterviewSessionKnowledgeBaseEntity> findBySessionId(String sessionId);

    /**
     * 根据会话ID删除关联记录
     */
    void deleteBySessionId(String sessionId);
}