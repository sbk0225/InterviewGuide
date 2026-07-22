-- V1.2: Create interview_session_knowledge_bases association table
-- Trace: D-DB-002
-- Design: rag-enhanced-interview design.md § D2, § 数据库表 DDL 草案

CREATE TABLE IF NOT EXISTS interview_session_knowledge_bases (
    id BIGSERIAL PRIMARY KEY,
    session_id VARCHAR(36) NOT NULL,
    knowledge_base_id BIGINT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT uk_session_kb UNIQUE (session_id, knowledge_base_id)
);

CREATE INDEX IF NOT EXISTS idx_iskb_session_id ON interview_session_knowledge_bases(session_id);
CREATE INDEX IF NOT EXISTS idx_iskb_knowledge_base_id ON interview_session_knowledge_bases(knowledge_base_id);

COMMENT ON TABLE interview_session_knowledge_bases IS '面试会话与知识库关联表';
COMMENT ON COLUMN interview_session_knowledge_bases.session_id IS '面试会话ID（对应 interview_sessions.session_id）';
COMMENT ON COLUMN interview_session_knowledge_bases.knowledge_base_id IS '知识库ID（对应 knowledge_bases.id）';
COMMENT ON COLUMN interview_session_knowledge_bases.created_at IS '创建时间';