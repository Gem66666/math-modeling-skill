---
name: 调度事件日志验证器
description: 验证通用离散事件调度日志中的资源重叠、时间边界、工序先后和完成事件，并计算资源利用率。
---

# 调度事件日志验证器

## 何时使用

在动态调度、生产排程、运输协同、医疗排班或计算任务调度代码生成事件日志后使用。

本工具不求解某一道赛题，只对统一 JSON 事件日志做独立可行性复核。

## 输入结构

```json
{
  "horizon": 100,
  "events": [
    {
      "id": "job-1-step-1",
      "start": 0,
      "end": 10,
      "resources": ["server-1"]
    }
  ],
  "precedence": [
    {
      "before": "job-1-step-1",
      "after": "job-1-step-2"
    }
  ],
  "completion_event_ids": ["job-1-step-2"]
}
```

一个事件可以同时占用多个资源。时间区间按左闭右开理解，因此前一事件在时刻 10 结束、后一事件在时刻 10 开始不构成冲突。

## 运行

```powershell
python tools/schedule_validator/validator.py schedule.json
```

保存报告：

```powershell
python tools/schedule_validator/validator.py schedule.json --output results/schedule-validation.json
```

## 输出

- `valid`：是否通过；
- `violations`：重复编号、区间错误、资源重叠、前序冲突和未知完成事件；
- `completed_count`：由输入显式声明并能找到的完成事件数；
- `resource_metrics`：各资源忙碌时间、利用率和事件数。

工具只验证日志中已经表达的约束。容量大于一、空间冲突、缓冲区容量、任务守恒和故障处置等领域规则仍需由建模代码或扩展验证器检查。
