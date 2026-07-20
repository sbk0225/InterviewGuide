# AI Verify 综合报告模板

Phase 7 按以下结构合并 base_findings + enhanced_findings 输出。

```markdown
# 🧪 AI 增强 Verify 报告：<change-name>

## 1. 综合状态

| 维度 | 来源 | CRITICAL | WARNING | SUGGESTION | 状态 |
|---|---|---|---|---|---|
| Completeness | OpenSpec | N | N | N | 🟢/🟡/🔴 |
| Correctness | OpenSpec | N | N | N | 🟢/🟡/🔴 |
| Coherence | OpenSpec | N | N | N | 🟢/🟡/🔴 |
| E1 GitNexus 影响范围 | 增强 | N | N | N | 🟢/🟡/🔴 |
| E2 API 契约对齐 | 增强 | N | N | N | 🟢/🟡/🔴 |
| E3 Git 待提交扫描 | 增强 | N | N | N | 🟢/🟡/🔴 |
| E4 SDD Artifacts 闭环 | 增强 | N | N | N | 🟢/🟡/🔴 |
| E5 测试报告核对 | 增强 | N | N | N | 🟢/🟡/🔴 |

**Archive 准入**：✅ 可以归档 / ⚠️ 建议修复后归档 / ❌ 必须修复后才能归档

## 2. CRITICAL 问题（必须修复）
- [来源] 描述 — 修复建议（含文件/命令）

## 3. WARNING 问题（建议修复）
- [来源] 描述 — 修复建议

## 4. SUGGESTION（可选改进）
- [来源] 描述

## 5. 下一步
- 若 ❌：列出阻断项与修复入口
- 若 ⚠️：可继续 archive，但建议先处理 WARNING
- 若 ✅：调用 `ai-archive-change` 进入归档
```

**Archive 准入规则**：
- 任何 CRITICAL → ❌ 必须修复
- 仅 WARNING/SUGGESTION → ⚠️ 建议修复但允许归档
- 全清 → ✅ 可以归档
