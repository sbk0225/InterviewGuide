-- =============================================================================
-- V3__seed_preset_tags.sql
-- 预设标签种子数据
-- 功能：插入系统预设标签（待复习、已掌握、重点、易错）
--       使用 ON CONFLICT DO NOTHING 保证幂等
-- Trace: D-DB-03
-- =============================================================================

INSERT INTO question_bank_tags (user_id, name, is_preset) VALUES
    (0, '待复习', true),
    (0, '已掌握', true),
    (0, '重点', true),
    (0, '易错', true)
ON CONFLICT (user_id, name) DO NOTHING;