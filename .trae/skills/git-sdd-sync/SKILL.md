---
name: git-sdd-sync
description: 安全同步 AI-SDD 治理仓库的稳定 main 分支，先阻断未提交变更，再使用 fast-forward-only 更新并报告本地与远端 HEAD。用于“同步 SDD 环境”“更新团队上下文”“拉取最新治理资产”等请求。
---

# 同步 SDD 稳定环境

1. 定位本技能同级的 `_shared/git_sdd.py`。
2. 只检查同步状态时运行：

```bash
python3 <skills-root>/_shared/git_sdd.py sync --repo <workspace> --check-only
```

3. 用户要求同步时去掉 `--check-only`。工具会阻断脏工作区、切换 `main`，并执行 `git pull --ff-only origin main`。
4. 同步失败时报告具体原因；不要自动 stash、reset、rebase 或丢弃本地变更。

