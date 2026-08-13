-- =============================================================================
-- V2__create_question_bank_tags.sql
-- 创建标签元信息表 question_bank_tags
-- 功能：存储用户标签元信息（预设标签 + 自定义标签）
-- Trace: D-DB-02
-- =============================================================================

CREATE TABLE question_bank_tags (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL,
    name VARCHAR(64) NOT NULL,
    is_preset BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_question_bank_tags_user_name
        UNIQUE (user_id, name)
);

CREATE INDEX idx_question_bank_tags_user_id ON question_bank_tags(user_id);