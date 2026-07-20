# 知识回流报告模板

Phase 5.1 写入 `.ai-sdd/requirements/{change-name}/harvest-{date}.md` 时按本模板组织。

```markdown
# 知识回流报告 — {change-name}

> 回流日期：{YYYY-MM-DD}
> Change 状态：{已完成/进行中}
> 素材来源：proposal + specs + design + tasks + 代码差异 + 测试报告（如有）

---

## 一、回流概览

| 类别 | 新增 | 补充 | 重复（跳过） | 冲突 |
|------|------|------|------------|------|
| 术语与业务对象 | N | N | N | N |
| 业务规则 | ... | ... | ... | ... |
| API | ... | ... | ... | ... |
| 数据表/字段 | ... | ... | ... | ... |
| 枚举值 | ... | ... | ... | ... |
| 工程约束 | ... | ... | ... | ... |
| 设计决策 | ... | ... | ... | ... |

---

## 二、候选增量（新增 + 补充）

### 条目 1 — {简短标题}
- **类型**：术语 / 规则 / API / 数据 / 枚举 / 工程 / 设计决策
- **去重状态**：✅ 新增 / 🔄 补充
- **内容**：
  {具体知识描述}
- **来源**：{从哪个 artifact / 代码 / 测试报告中抽取}
- **归属**：通用上下文
- **目标文件**：`.ai-sdd/context/{分类}/{文件名}` — {操作：新增节/追加到§N/更新}
- **建议注入内容**：
  ```
  {可直接注入的格式化文本}
  ```

### 条目 2 — {简短标题}
...

---

## 三、冲突项

### 冲突 1 — {简短标题}
- **现有描述**：{引用现有上下文内容}（来源：{文件路径:行号}）
- **新发现**：{本次开发中的不同认知}
- **分析**：{可能原因}
- **建议**：更新现有 / 保留现有 / 共存

---

## 四、合并计划

> 以下为建议的合并操作，需确认后由 `context-update` 执行。

| # | 操作 | 目标文件 | 内容概要 | 优先级 |
|---|------|---------|---------|--------|
| 1 | 追加 | .ai-sdd/context/data/<枚举字典文件>.md §N | 新增 XX 枚举定义 | 高 |
| 2 | 更新 | .ai-sdd/context/business/<业务规则文件>.md §N | 补充 XX 规则细节 | 中 |
| 3 | 新建 | `project-profile.yaml -> context_overrides.api_drilldown_paths[0]` 下 `<module>/<FQCN>/<method>.md` | 新增 API 下钻文档（路径以 code-api-discover drilldown 子流程实际产物为准） | 中 |

---

## 五、索引更新建议

### context-index.yaml
- {需要新增/更新的索引条目}

### L2 索引（子目录 README.md）
- {需要更新的子目录索引}

---

## 六、下一步

- [ ] 确认"冲突项"的处理方式
- [ ] 使用 `/context-update` 执行合并计划
- [ ] 若有新增 api-drilldown 需求，运行 `/code-api-discover`（drilldown 子流程已并入该 skill）
```

## Phase 6：确认 ask-questions 模板

```
header: "回流合并计划确认"
question: "以上报告包含 N 个新增项、M 个补充项、K 个冲突项。请选择下一步操作："
options:
  - label: "确认报告，等待后续 context-update"
    description: "将报告标记为已确认，后续手动执行 context-update"
  - label: "立即执行 context-update"
    description: "直接将已确认的非冲突增量注入上下文"
  - label: "需要调整后再确认"
    description: "我会修改一些条目后再确认"
```
