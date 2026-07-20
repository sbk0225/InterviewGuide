# Tasks 阶段 ask-questions 模板

`{n}` / `{...}` 为运行时填充值。

## 5.2 任务决策点确认

```
header: "任务决策 #{n}"
question: "{决策内容}"
options:
  - label: "{方案A}"
    recommended: true
  - label: "{方案B}"
  - label: "我有不同想法"
allowFreeformInput: true
```

## 5.3 整体审阅

```
header: "Tasks 审阅"
question: "请审阅以上开发任务清单。是否有需要修改的地方？"
options:
  - label: "确认通过"
    description: "内容无误，落盘最终版本"
    recommended: true
  - label: "需要修改"
    description: "我有补充或修正意见"
  - label: "重新生成"
    description: "整体不满意，重新生成"
allowFreeformInput: true
```

## 5.4 迭代上限提示

```
⚠️ 已达到最大迭代次数（5 轮）。当前版本已落盘，请直接编辑文件进行调整：
→ {outputPath}
```

## 6.4 触发 ai-pre-code-review

```
header: "执行 pre-code review"
question: "Tasks 已生成。建议立即运行 ai-pre-code-review 做代码现实校准，发现偏差后会展示草案并由你确认是否写入 artifacts。是否现在执行？"
options:
  - label: "立即执行（推荐）"
    description: "调用 ai-pre-code-review 校准 design/tasks，修正前会请你确认"
    recommended: true
  - label: "稍后执行"
    description: "保留当前 tasks，我会在 apply 前自行决定是否运行"
allowFreeformInput: false
```
