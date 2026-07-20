---
name: git-sdd-branch
description: 根据变更范围创建规范的 sdd、openspec、config 或 skills 分支，并在创建前检查 main 和工作区状态。用于“创建 SDD 分支”“开始上下文修改”“为配置或技能更新开分支”等请求。
---

# 创建治理分支

1. 根据目标文件选择类型：`.ai-sdd` 用 `sdd`；`openspec` 用 `openspec`；工程配置用 `config`；技能目录用 `skills`。
2. 使用小写英文 topic；仅允许数字、点、下划线和连字符。
3. 定位本技能同级的 `_shared/git_sdd.py`，执行：

```bash
python3 <skills-root>/_shared/git_sdd.py branch --repo <workspace> --sync <type> <topic>
```

4. 工具先刷新远端引用；不带 `--sync` 时要求本地 `main` 已与 `origin/main` 完全一致，带 `--sync` 时只允许 fast-forward。
5. 工具只在干净且位于 `main` 的工作区创建符合 Git ref 规则的分支。创建后向用户说明该分支允许修改的资产范围。
