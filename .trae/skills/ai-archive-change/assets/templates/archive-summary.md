# 归档总结模板

Phase 4 按以下结构输出。

```markdown
# 📦 AI 归档总结：<change-name>

## 1. 归档结果

- **Change**：<change-name>
- **归档路径**：openspec/changes/archive/<yyyy-mm>/YYYY-MM-DD-<name>/
- **Specs 同步**：✅ 已同步 / ⚪ 无 delta specs / ⚠️ 跳过同步
- **官方 archive 警告**：<列出 OpenSpec 报告的 warning，若有>

## 2. GitNexus 索引刷新

| 仓库 | 索引名 | 状态 | symbols | relationships | embeddings | 备注 |
|---|---|---|---|---|---|---|
| <repo.name> | <gitnexus_index> | ✅/⚠️/⏭️ | N | N | N | ... |

> 探测方式：git log / design 影响范围 / 全量保守
> 跳过原因（如有）：...

## 3. 后续建议

- ✅ 归档完成，索引已刷新
- ⚠️ 若部分仓库索引刷新失败，请手动执行：

  ```bash
  cd <repo.path> && npx gitnexus analyze [--embeddings]
  ```

- 💡 建议下一步：
  - 检查归档目录权限
  - 是否需要触发 CI 重新跑回归测试
  - 是否需要更新外部需求/任务系统中的状态
```
