# Context 骨架分发补充规则处理

`aispec render --all` 完成骨架下发之后，按 `templates/context/_meta/context-distributed-rules.yaml` 逐条评估，决定是否从 `.ai-sdd/context/` 中清理某些骨架文件。与 `profile-aware-context-rendering` 互补：前者处理占位符替换，后者处理整文件取舍。

## 调用位置

- `ai-sdd-init`：Phase 4 渲染后、最终检查前。
- `ai-sdd-update`：Phase 6 profile-aware 占位符处理之后、基线更新之前。

## 输入

1. 规则文件 `<skills>/.templates/context/_meta/context-distributed-rules.yaml`（**只读，不下发到 `.ai-sdd/context/`**）。文件不存在即跳过本流程，不报错。
2. `project-profile.yaml`（仅读 `repositories[]`、`architecture`、`tools`）。
3. `.ai-sdd/context/`。

## 处理步骤

```bash
RULES_FILE="<skills>/.templates/context/_meta/context-distributed-rules.yaml"
[ -f "$RULES_FILE" ] || { echo "[SKIP] 规则文件不存在"; exit 0; }
python3 -c "import yaml,sys; yaml.safe_load(open(sys.argv[1]))" "$RULES_FILE" \
  || { echo "[ERROR] 规则 YAML 语法错误，已跳过"; exit 0; }
```

1. **逐条评估** - 对每条规则：
   - 按 `match.path_glob` 在 `.ai-sdd/context/` 下 glob 展开，得到候选文件列表。`path_glob` 命中 0 文件 -> 配置异常，记 WARN 跳过该规则。
   - 从 `project-profile.yaml` 读取 `match.fields` 列出的字段（**禁止**从 `AGENTS.md` 反推）。
   - 按 `rule` 判定：**满足条件** -> 命中规则，标记该文件"建议删除"；**不满足** -> 保留。
   - **保守策略**：`match.fields` 在 profile 缺失或为空、或 `rule` 提到的枚举值不在 schema 内 -> 一律视为"不满足"，**保留该文件**并记 WARN。宁可漏删不可误删。
   - 对每个"建议删除"的候选，与 `<skills>/.templates/context/` 下的同名模板做 byte 比较：已被用户/AI 改写 -> 转为"跳删除"并记 WARN；与模板一致才进入最终删除清单。

2. **dry-run 打印（用户视角）** - 必须先输出以下结构再请求确认：

```text
=== Context 分发规则处理 ===

建议删除以下文件：
  1. system/xxx/WADE框架使用指南.md
     原因：项目无 WADE 框架仓库，文档不适用
  2. engineering/xxx/WADE组件开发.md
     原因：项目无 WADE 框架仓库，文档不适用

跳过删除（已被改写，需手动处理）：
  - engineering/yyy/WADE前端规范.md

跳过删除（配置异常）：
  - （无）

--- 技术详情（供排查） ---
规则: skip-wade-if-no-wade-repo
  判定字段: repositories[].framework = ["CSF/AppFrame"]
           repositories[].frontend_framework = []
  判定结论: 项目不含 WADE 框架仓库
```

3. **用户确认** - 提示语必须简单明了：

```text
是否删除以上 N 个文件？[y/N]
```

- `y` 才执行删除；`n` 或回车 = 跳过，在最终摘要记"用户取消"。
- 命中 0 个建议删除文件时，不询问、直接输出"无需删除"并结束本环节。

4. **执行（仅在用户显式确认后）** - 对删除清单中每个文件**再次**做改写校验（防止 dry-run 与执行之间被改动）：

```bash
is_modified() {  # 返回 0 = 已改写（跳过），非 0 = 一致（可删）
  local ws="$1" tpl="$2"
  [ ! -f "$tpl" ] && return 0   # 模板源缺失，保守视为已改写
  ! cmp -s "$ws" "$tpl"
}
# 调用：if is_modified "$ws" "$tpl"; then 跳过+WARN; else rm -v -- "$ws"; fi
```

二次校验失败的文件（dry-run 后被改写）转入"跳删除"并 WARN，不执行 rm。

5. **摘要（必出）** - 命中规则数、命中文件数、dry-run 用户视角清单、用户选择、实际删除数、跳删除数（含原因分类：已改写 / 配置异常 / 二次校验失败）、WARN。

## 硬约束

- **严禁自动 `rm`** - 必须先 dry-run + 用户 `y` 确认。
- **严禁删除**：`project-profile.yaml`、`AGENTS.md`、`CLAUDE.md`、`openspec/config.yaml`、`openspec/changes/`、`.ai-sdd/raw/`、`.ai-sdd/requirements/`、`<skills>` 受管资产、`context-index.yaml`、模板根目录 `templates/context/` 下的任何文件。
- **严禁删除** 含 `{{to-be-ai-rendered:...}}` 或 legacy profile 占位符的文件（应由 profile-aware 处理）。
- **`skip_if_modified=true` 是默认值** - 未声明时按 true 处理；对已改写文件跳过删除并 WARN，不静默丢弃。
- **禁止级联** - 命中目录下多个文件时逐文件评估，不整体 `rm -rf`。

## 降级

| 场景 | 行为 |
| --- | --- |
| 规则文件不存在 | 跳过，不报错 |
| 规则 YAML 语法错误 | 跳过 + WARN，不阻断 |
| `path_glob` 命中 0 文件 | 该规则 WARN 跳过 |
| `match.fields` 在 profile 缺失 | 保留文件 + WARN（保守不删） |
| 用户拒绝 | 不删，摘要记"用户取消" |
| `rm` 执行失败 | 立即停止，已删不恢复，摘要列失败原因 |
