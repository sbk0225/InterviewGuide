# Design 阶段 ask-questions 模板

进入 Phase 5 交互式确认时按需读取本模板。`{n}` / `{...}` 为运行时填充值。

## 5.2 待确认项逐项确认

```
header: "确认项 #{n}"
question: "{待确认内容}（影响范围：{影响范围}）"
options:
  - label: "确认：{建议方案}"  # 如果可以从上下文推断合理默认值
  - label: "我来补充"
  - label: "暂不确定，保留待确认"
allowFreeformInput: true
```

将用户的确认结果更新到 design 的"待确认项"表格中（改为"解决方案"列），并同步更新 design 正文中受影响的段落。

## 5.3 决策确认

```
header: "决策确认 D{n}"
question: "关于{决策主题}，当前方案是{方案描述}。是否认可？"
options:
  - label: "认可当前方案"
    recommended: true
  - label: "选择替代方案"
    description: "{替代方案简述}"
  - label: "我有不同想法"
allowFreeformInput: true
```

## 5.4 整体审阅

```
header: "Design 审阅"
question: "请审阅以上系统设计。是否有需要修改的地方？"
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

## 5.5 迭代上限提示

```
⚠️ 已达到最大迭代次数（5 轮）。当前版本已落盘，请直接编辑文件进行调整：
→ {outputPath}
```
