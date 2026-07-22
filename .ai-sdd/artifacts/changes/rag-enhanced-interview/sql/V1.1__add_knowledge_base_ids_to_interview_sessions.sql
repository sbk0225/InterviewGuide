-- V1.1: Add knowledge_base_ids column to interview_sessions table
-- Trace: D-DB-001
-- Design: rag-enhanced-interview design.md § 数据库表 DDL 草案

ALTER TABLE interview_sessions ADD COLUMN IF NOT EXISTS knowledge_base_ids TEXT;
COMMENT ON COLUMN interview_sessions.knowledge_base_ids IS '关联知识库ID列表，JSON数组格式，如 "[1,2,3]"';