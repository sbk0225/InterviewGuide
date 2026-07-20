---
name: git-sdd-rollback
description: 根据普通提交或 merge commit 规划并创建符合分支规范的 AI-SDD 回滚分支，使用 git revert 保留历史并提示继续走 PR。用于“回滚上下文”“撤销 SDD 合并”“恢复配置或技能版本”等请求。
---

# 回滚 SDD 变更

1. 定位本技能同级的 `_shared/git_sdd.py`，先预览：

```bash
python3 <skills-root>/_shared/git_sdd.py rollback --repo <workspace> <commit>
```

2. 核对自动推断的类型和回滚分支。OpenSpec 与上下文的合法混合提交归为 `openspec`；其他混合类型必须显式传入 `--type`。
3. 用户明确执行回滚后追加 `--apply`。工具要求工作区干净且位于 `main`，先 fast-forward 同步远端，再使用 `git revert`；merge commit 自动使用主线父提交。
4. 执行后使用 `git-sdd-scope-check` 自检，再 push 分支并使用 `git-sdd-pr-pack` 创建回滚 PR。
5. 不使用 reset、强制推送或改写已共享历史。
