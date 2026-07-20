---
name: git-sdd-merge
description: 供 SDD管理员在审核通过后通过 GitHub CLI 合并 AI-SDD Pull Request、删除远端主题分支并以 fast-forward-only 同步本地 main。用于“合并 SDD PR”“管理员通过并合并”等明确请求。
---

# 合并 SDD Pull Request

1. 先使用 `git-sdd-review`，确认同一 PR 的结论为“可合并”。
2. 检查本地工作区干净，定位本技能同级的 `_shared/git_sdd.py`。工具通过 GitHub `viewerPermission` 要求当前身份为 `ADMIN`。
3. 向用户确认要合并的 PR 编号；明确请求合并后执行：

```bash
python3 <skills-root>/_shared/git_sdd.py merge --repo <workspace> <pr-number> --confirm
```

4. 工具要求真实团队 PR 的 `reviewDecision=APPROVED`；单账号测试无法自审时，必须额外显式传入 `--allow-unapproved` 并保留审核评论。
5. 工具会重新刷新远端、检查 base、治理范围和 gitlink，确认 PR 仍为 `OPEN/MERGEABLE`，并用 `--match-head-commit` 锁定已复核的 HEAD。
6. 使用 merge commit 合并、删除远端分支并以 fast-forward-only 同步本地 `main`。不得绕过范围阻断或强制推送。
