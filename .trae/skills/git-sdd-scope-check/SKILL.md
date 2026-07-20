---
name: git-sdd-scope-check
description: 只读审计 AI-SDD 分支相对 main 的已提交变更，检查分支前缀、允许路径、业务代码仓库、固定排除目录、可选纳管策略和 160000 gitlink。用于提交 PR 前自检或管理员范围审核。
---

# 检查 SDD 变更范围

1. 定位本技能同级的 `_shared/git_sdd.py`。
2. 检查当前分支：

```bash
python3 <skills-root>/_shared/git_sdd.py scope-check --repo <workspace> --fetch
```

3. 检查指定远端分支时传入 `--branch <branch> --target origin/<branch>`；工具对 rename/copy 同时审计源路径和目标路径。
4. 将退出码 `0` 视为通过，`2` 视为阻断。无已提交变更也属于阻断；存在未提交文件时，明确说明报告只覆盖已提交 diff。
5. 不得替用户忽略阻断项；先修复路径、分支类型、可选目录策略或 gitlink。
