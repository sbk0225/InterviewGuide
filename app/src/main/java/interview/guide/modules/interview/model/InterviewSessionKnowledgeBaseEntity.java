package interview.guide.modules.interview.model;

import jakarta.persistence.*;
import java.time.LocalDateTime;

/**
 * 面试会话与知识库关联实体
 */
@Entity
@Table(name = "interview_session_knowledge_bases", uniqueConstraints = {
    @UniqueConstraint(name = "uk_session_kb", columnNames = {"session_id", "knowledge_base_id"})
}, indexes = {
    @Index(name = "idx_iskb_session_id", columnList = "session_id"),
    @Index(name = "idx_iskb_knowledge_base_id", columnList = "knowledge_base_id")
})
public class InterviewSessionKnowledgeBaseEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "session_id", nullable = false, length = 36)
    private String sessionId;

    @Column(name = "knowledge_base_id", nullable = false)
    private Long knowledgeBaseId;

    @Column(nullable = false)
    private LocalDateTime createdAt;

    @PrePersist
    protected void onCreate() {
        createdAt = LocalDateTime.now();
    }

    // Getters and Setters

    public Long getId() {
        return id;
    }

    public void setId(Long id) {
        this.id = id;
    }

    public String getSessionId() {
        return sessionId;
    }

    public void setSessionId(String sessionId) {
        this.sessionId = sessionId;
    }

    public Long getKnowledgeBaseId() {
        return knowledgeBaseId;
    }

    public void setKnowledgeBaseId(Long knowledgeBaseId) {
        this.knowledgeBaseId = knowledgeBaseId;
    }

    public LocalDateTime getCreatedAt() {
        return createdAt;
    }

    public void setCreatedAt(LocalDateTime createdAt) {
        this.createdAt = createdAt;
    }
}