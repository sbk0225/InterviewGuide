---
name: git-sdd-pr-pack
description: 在范围检查通过后，根据当前 AI-SDD 分支生成 Pull Request 标题、文件清单、自检结论和回滚说明，并可通过 GitHub CLI 创建 PR。用于“准备 SDD PR”“生成 PR 描述”“提交上下文 PR”等请求。
---

# 准备 SDD Pull Request

1. 确认当前分支已提交并推送，定位本技能同级的 `_shared/git_sdd.py`。工具会刷新远端引用并阻断脏工作区或 `main`。
2. 先生成材料并人工核对：

```bash
python3 <skills-root>/_shared/git_sdd.py pr-pack --repo <workspace>
```

3. 范围检查未通过时停止，不创建 PR。
4. 用户要求直接创建 GitHub PR 时追加 `--create`；工具会确认 upstream 存在且与本地 HEAD 一致。需要自定义标题时使用 `--title`。
5. 返回 PR URL，并提醒 SDD维护者等待 SDD管理员审核，不直接 push `main`。
