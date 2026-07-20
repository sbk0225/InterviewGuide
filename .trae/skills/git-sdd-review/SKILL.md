---
name: git-sdd-review
description: 供 SDD管理员审核 GitHub Pull Request，拉取 base/head 后检查分支类型、修改路径、排除目录、可选策略、gitlink 和 GitHub mergeable 状态，输出可合并或需退回结论。用于“审核 SDD PR”“检查维护者 PR”等请求。
---

# 审核 SDD Pull Request

1. 确认当前身份是 SDD管理员，并定位本技能同级的 `_shared/git_sdd.py`。工具通过 GitHub `viewerPermission` 要求当前身份为 `ADMIN`。
2. 执行只读审核：

```bash
python3 <skills-root>/_shared/git_sdd.py review --repo <workspace> <pr-number>
```

3. 工具刷新全部远端引用，确认 base 为 `main`、远端主题分支 HEAD 与 PR 元数据一致，并检查 rename/copy、路径、排除项和 gitlink。
4. 工具只有在治理范围通过、PR 为 `OPEN` 且 GitHub 状态为 `MERGEABLE` 时输出“治理范围可合并”；管理员仍须人工审核上下文和 OpenSpec 内容质量。
5. 需要记录审核意见时追加 `--comment`。真实团队由不同账号执行 approval；同账号测试只能使用评论记录结论。
6. 报告所有阻断项，不自动修改 PR 分支或继续合并。
