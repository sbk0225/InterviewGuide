# SDD 环境自检报告模板

输出最终报告时按以下结构组织。

```markdown
## 🔍 SDD AI Coding 环境自检报告

| # | 检查项 | 严重级别 | 状态 | 说明 |
|---|--------|---------|------|------|
| C0 | 基础工具（Node/Python/Git） | ERROR | ✅/⚠️/❌ | node X / python3 X / git X |
| C1 | SDD 目录结构 | ERROR | ✅/⚠️/❌ | ... |
| C2 | OpenSpec CLI + init | ERROR | ✅/⚠️/❌ | 版本：X.X.X，已 init: 是/否 |
| C3 | GitNexus CLI | WARNING | ✅/⚠️/❌ | 版本：X.X.X |
| C4 | GitNexus 索引 | WARNING | ✅/⚠️/❌ | 按实际仓库输出，例如：`<repo>: ✅/⚠️/❌` |
| C5 | config.yaml | ERROR/WARNING | ✅/⚠️/❌ | slug 残留: N 处 |
| C6 | AGENTS.md / CLAUDE.md | ERROR/WARNING | ✅/⚠️/❌ | slug 残留: N 处 |
| C7 | context 索引 | WARNING | ✅/⚠️/❌ | N 条记录，N 项问题 |
| C8 | GitNexus MCP | ERROR | ✅/❌ | ... |
| C9 | API Registry MCP | INFO | ✅/❌/未启用 | ... |
| C10 | Skills 完整性 | ERROR/WARNING | ✅/⚠️/❌ | M/N 通用技能就绪（N = 运行时期望集合大小） |
| C11 | OpenSpec 外部依赖技能 | INFO/WARNING | ✅/⚠️/未安装 | M/N 外部技能就绪 |
| C12 | project-profile.yaml | ERROR/WARNING | ✅/⚠️/❌ | 字段完整性 + slug 残留 |
| C13 | MCP 配置（按工具） | ERROR/WARNING | ✅/⚠️/❌ | 启用工具：copilot/cursor/... |
| C14 | Git 管理范围 | WARNING | ✅/⚠️/❌ | 代码/.ai-sdd/openspec 是否纳入 git |
| C15 | aispec CLI 与工作区 SDD 版本一致性 | WARNING | ✅/⚠️/❌ | CLI X vs 工作区 sdd_version Y |

**总体状态**：🟢 就绪 / 🟡 部分就绪（有警告）/ 🔴 未就绪（有错误）
```

## 问题明细模板

```markdown
## ⚠️ 警告（不阻断，但建议修复）
- [C4] `<repo>` 索引已超过 7 天未更新（最后分析：YYYY-MM-DD）
- [C7] context-index.yaml 中 3 条记录缺少 summary 字段

## ❌ 错误（需修复后才能正常使用）
- [C2] openspec 命令不存在
- [C8] GitNexus MCP server 连接失败
```

## 下一步动作模板

```markdown
## 🚀 下一步动作

### 必须处理（❌ 错误项）

1. **安装 OpenSpec CLI**

   ```bash
   npm install -g openspec
   # 或
   npx openspec --version  # 验证 npx 方式可用
   ```

2. **启动 GitNexus MCP Server**
   - 检查 MCP server 配置（`.vscode/mcp.json` 或 Claude Desktop 配置）
   - 确认 gitnexus MCP server 进程已运行

### 建议处理（⚠️ 警告项）

3. **刷新某个过期仓库索引**

   ```bash
   cd <repo-path> && npx gitnexus analyze
   ```

4. **补全 context-index.yaml 缺失字段**
   - 文件路径：`.ai-sdd/context/context-index.yaml`
   - 需补全 summary 字段的条目：第 N 行、第 M 行

### 环境就绪后

- 开始新需求：使用 `/ai-new-change` 技能
- 继续已有变更：使用 `/openspec-continue-change` 或 `/ai-proposal-change`（proposal 完成后自动接 specs；specs 已并入该 skill）
- 全流程快速推进：使用 `/openspec-ff-change`
```
