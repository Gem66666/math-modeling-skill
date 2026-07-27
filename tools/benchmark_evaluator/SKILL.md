---
name: 数学建模方案评分器
description: 根据 YAML 评分规则，对数学建模方案进行统一评分，并输出总分、等级、风险与改进建议。
---

# 数学建模方案评分器

## 使用场景

当需要执行以下任务时，加载本工具：

- 对数学建模方案或论文进行量化评分
- 检查方案是否存在严重方法错误
- 比较优化前后的评分变化
- 汇总主要优点、风险和改进建议
- 将评分结果统一输出为 JSON

本工具负责读取评分规则和评分输入，并完成分数计算。

本工具不会自动理解论文内容。Agent 必须先依据评分规则逐项审查方案，再生成评分输入文件。

## 输入文件

### 评分规则

评分规则使用 YAML 格式，主要包含：

- 评分维度
- 各维度权重
- 检查项目
- 否决条件
- 等级区间

当前评分规则示例：

```text
benchmarks/CUMCM2022C-rubric.yaml
```

### 评分数据

评分数据使用 JSON 格式，主要包含：

- 各维度得分
- 已触发的否决条件
- 主要优点
- 主要风险
- 改进建议

当前输入示例：

```text
benchmarks/examples/CUMCM2022C-assessment-example.json
```

## 使用命令

在项目根目录执行：

```powershell
& .\.venv\Scripts\python.exe .\tools\benchmark_evaluator\evaluator.py `
  --rubric .\benchmarks\CUMCM2022C-rubric.yaml `
  --assessment .\benchmarks\examples\CUMCM2022C-assessment-example.json
```

将评分结果保存为 JSON 文件：

```powershell
& .\.venv\Scripts\python.exe .\tools\benchmark_evaluator\evaluator.py `
  --rubric .\benchmarks\CUMCM2022C-rubric.yaml `
  --assessment .\benchmarks\examples\CUMCM2022C-assessment-example.json `
  --output .\results\CUMCM2022C-evaluation.json
```

## 评分逻辑

评分器按以下顺序工作：

1. 读取 YAML 评分规则
2. 读取 JSON 评分输入
3. 检查各项得分是否合法
4. 对缺失评分项按 0 分处理
5. 计算总分
6. 根据总分确定原始等级
7. 检查是否触发否决条件
8. 触发任意否决条件时，将最终等级设为“不合格”
9. 输出统一 JSON 结果

## 输出内容

评分结果包括：

- `benchmark_id`
- `benchmark_name`
- `total_score`
- `criterion_scores`
- `veto_conditions_triggered`
- `raw_level`
- `final_level`
- `major_strengths`
- `major_risks`
- `recommended_improvements`

其中：

- `raw_level` 只根据总分确定
- `final_level` 同时考虑否决条件

## 评分要求

Agent 在生成评分输入前必须：

1. 阅读评分规则中的全部检查项
2. 根据实际证据确定每项得分
3. 不得仅因模型复杂、公式多或篇幅长而提高得分
4. 不得忽略已经触发的否决条件
5. 对证据不足的评分项降低得分
6. 在风险与改进建议中指出具体问题
7. 不得把模型判断描述为专家结论

## 测试

运行评分器专项测试：

```powershell
& .\.venv\Scripts\python.exe -m pytest .\tests\test_benchmark_evaluator.py -q
```

运行项目全部测试：

```powershell
& .\.venv\Scripts\python.exe -m pytest -q
```

当前全部测试预期结果：

```text
49 passed
```

## 依赖

开发和测试依赖记录在：

```text
requirements-dev.txt
```

安装依赖：

```powershell
& .\.venv\Scripts\python.exe -m pip install -r .\requirements-dev.txt
```