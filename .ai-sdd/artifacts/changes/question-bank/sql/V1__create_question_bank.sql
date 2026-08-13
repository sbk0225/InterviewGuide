-- =============================================================================
-- V1__create_question_bank.sql
-- 创建用户收藏题库表 question_bank
-- 功能：存储用户收藏的面试题目，支持多维度筛选和来源追溯
-- Trace: D-DB-01
-- =============================================================================

CREATE TABLE question_bank (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL,
    session_id VARCHAR(16) NOT NULL,
    question_index INT NOT NULL,
    question TEXT NOT NULL,
    question_md5 VARCHAR(32) NOT NULL,
    question_type VARCHAR(32) NOT NULL DEFAULT 'GENERAL',
    category VARCHAR(64),
    score INT,
    feedback TEXT,
    tags TEXT[] DEFAULT '{}',
    note TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_question_bank_session
        FOREIGN KEY (session_id) REFERENCES interview_session(session_id)
        ON DELETE CASCADE,
    CONSTRAINT uq_question_bank_user_session_q
        UNIQUE (user_id, session_id, question_md5)
);

CREATE INDEX idx_question_bank_user_id ON question_bank(user_id);
CREATE INDEX idx_question_bank_category ON question_bank(category);
CREATE INDEX idx_question_bank_tags ON question_bank USING GIN(tags);
CREATE INDEX idx_question_bank_score ON question_bank(score);