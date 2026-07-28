---
name: 接收抽样方案计算器
description: 在明确好坏质量边界及双方风险后，计算二项一次接收抽样方案或 SPRT 近似边界。
---

# 接收抽样方案计算器

## 使用前提

先读取：

`references/personal/method-gates/acceptance-sampling-gate.md`

本工具只实现二项模型。有限总体不放回抽样若不能忽略抽样比例，应改用超几何模型，不能为了调用脚本而强行使用二项近似。

## 一次抽样方案

```powershell
python tools/acceptance_sampling/plan.py single `
  --p0 0.05 `
  --p1 0.10 `
  --alpha 0.05 `
  --beta 0.10
```

输出包括：

- 最小样本量；
- 最大接收不合格数；
- 最小拒收不合格数；
- 两个质量边界处的接收概率；
- 实际生产方和使用方风险。

## SPRT 边界

```powershell
python tools/acceptance_sampling/plan.py sprt `
  --p0 0.05 `
  --p1 0.10 `
  --alpha 0.05 `
  --beta 0.10
```

SPRT 边界只是序贯方案的一部分。正式方案还必须给出最大样本量、未决状态兜底和不同真实不合格率下的平均样本数。

## 完成要求

- 参数满足 \(0<p_0<p_1<1\)；
- 风险参数位于 \((0,1)\)；
- 输出方案经过 OC 曲线或独立计算复核；
- 抽样成本继续进入下游决策；
- 不把该工具的二项结果用于不满足近似条件的有限总体。
