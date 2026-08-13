package interview.guide.modules.questionbank.entity;

import jakarta.persistence.*;

import java.time.LocalDateTime;

/**
 * 标签元信息实体
 * 映射 question_bank_tags 表，存储用户标签元信息（预设标签 + 自定义标签）
 */
@Entity
@Table(name = "question_bank_tags", indexes = {
    @Index(name = "idx_question_bank_tags_user_id", columnList = "user_id")
})
public class QuestionBankTagEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "user_id", nullable = false)
    private Long userId;

    @Column(nullable = false, length = 64)
    private String name;

    @Column(name = "is_preset", nullable = false)
    private Boolean isPreset = false;

    @Column(name = "created_at", nullable = false, updatable = false)
    private LocalDateTime createdAt;

    public Long getId() {
        return id;
    }

    public void setId(Long id) {
        this.id = id;
    }

    public Long getUserId() {
        return userId;
    }

    public void setUserId(Long userId) {
        this.userId = userId;
    }

    public String getName() {
        return name;
    }

    public void setName(String name) {
        this.name = name;
    }

    public Boolean getIsPreset() {
        return isPreset;
    }

    public void setIsPreset(Boolean isPreset) {
        this.isPreset = isPreset;
    }

    public LocalDateTime getCreatedAt() {
        return createdAt;
    }

    public void setCreatedAt(LocalDateTime createdAt) {
        this.createdAt = createdAt;
    }

    @PrePersist
    protected void onCreate() {
        createdAt = LocalDateTime.now();
    }
}