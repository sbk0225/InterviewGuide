---
name: git-sdd-guest-clone
description: 为 SDD维护者克隆团队 GitHub 治理仓库，并验证 project profile、Agent 指令、AI-SDD、OpenSpec 与 GitHub Skills 已同步且未带入独立业务代码仓库。用于“创建维护者工作区”“clone 团队 SDD 环境”等请求。
---

# 克隆维护者 SDD 工作区

1. 定位本技能同级的 `_shared/git_sdd.py`，先预览 URL 和目标目录：

```bash
python3 <skills-root>/_shared/git_sdd.py guest-clone <repo-url> <destination>
```

2. 用户确认克隆后追加 `--apply`。目标目录必须不存在或为空。
3. 工具验证 profile、Agent 指令、MCP、`.ai-sdd`、OpenSpec 和 GitHub Skills 存在；同时检查工作区干净、业务代码路径与固定排除目录未被跟踪、没有 gitlink。
4. 验证通过后提示维护者先运行 `git-sdd-sync`，再通过规范分支和 PR 开展工作。
