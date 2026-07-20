# addrepo 确认计划模板

Step 1.4 展示给用户的待处理摘要：

```
待处理仓库清单：
  1. [身份冲突]   repo_path=<path>  repo_name=<name>  → 先修正冲突，禁止继续注册
  2. [全新]       repo_path=<path>  repo_name=<name>  gitnexus_index=<alias，仅不同时展示>  type=<type>  language=<lang>  framework=<fw>
  3. [部分注册]   repo_path=<path>  repo_name=<name>  缺失：<实际缺失项>
  4. [已完整注册] repo_path=<path>  repo_name=<name>  → 跳过

公共文件（所有仓库处理完毕后统一更新一次，由 ai-sdd-update 重渲染）：
  - AGENTS.md / CLAUDE.md
  - openspec/config.yaml

新仓库引入的上下文补充（仅当改变架构事实时手动更新）：
  - .ai-sdd/context/system/、engineering/、business/ 下的相关文档

确认后开始执行，是否继续？
```

> 若所有仓库均为「已完整注册」，直接告知用户无需操作，结束执行。
