---
name: git-sdd-init-repo
description: 初始化或重新审计 AI-SDD Git 治理根仓库，识别独立业务代码仓库，生成治理用 .gitignore，按范围暂存 SDD 资产并阻断 gitlink。用于“初始化 SDD 管理仓库”“纳管 SDD 环境”“检查初始 Git 管理范围”等请求。
---

# 初始化 SDD 治理仓库

1. 在目标工作区根目录定位本技能同级的 `_shared/git_sdd.py`。
2. 先运行预览，不修改文件：

```bash
python3 <skills-root>/_shared/git_sdd.py init-repo --repo <workspace>
```

3. 向用户报告 profile 与磁盘检测到的独立业务仓库、`requirements` 和 `changes` 策略，以及已跟踪的排除目录或 gitlink；发现阻断项时停止。
4. 仅在用户要求执行初始化时添加 `--apply`。团队启用可选目录时追加 `--include-requirements` 或 `--include-changes`。
5. 工具要求有效的 `project-profile.yaml`，并拒绝在另一个 Git 仓库内部隐式初始化。
6. 执行后检查 `git status --short` 与 `git ls-files --stage`，确认没有 `160000` gitlink；不要自动提交或推送。
