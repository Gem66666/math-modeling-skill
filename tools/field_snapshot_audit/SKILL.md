---
name: field-snapshot-audit
description: 审计 PDE 或仿真导出的二维场文本，检查时间块缺失、网格不一致、重复坐标、非有限值和可选非负约束。
---

# 时空场快照审计器

## 何时使用

当热传导、扩散、流场、地下水或环境仿真把每个时刻的二维场导出为文本时使用。

本工具不判断 PDE 机理是否正确，也不把仿真结果当成实验数据。它只验证输出契约和基础数据质量。

## 输入格式

每个快照由时间标记开始：

```text
The time is 60 s
```

随后每行包含三个有限数值：

```text
x y value
```

同一文件中的每个时间块应使用相同坐标网格。

## 运行

```powershell
python tools/field_snapshot_audit/audit.py output.dat
```

检查固定时间间隔和非负状态：

```powershell
python tools/field_snapshot_audit/audit.py output.dat `
  --expected-step 60 `
  --require-nonnegative
```

保存报告：

```powershell
python tools/field_snapshot_audit/audit.py output.dat `
  --expected-step 60 `
  --output results/field-snapshot-audit.json
```

## 输出

- 时间块数量、起止时间和实际时间差；
- 缺失的期望时间；
- 参考网格的行数、横纵坐标数量和范围；
- 每个时间块的最小值、最大值、总和和非零数量；
- 网格不一致、重复坐标、畸形行、非有限值和负值违规。

数值总和不是连续积分，也不能自动代表质量或能量。若网格间距不为 1，应由正式模型根据单元面积和边界通量计算守恒。

## 与建模门控的关系

完成本工具审计后，继续加载：

- `references/personal/method-gates/mechanistic-pde-modeling-gate.md`
- `references/personal/method-gates/pde-discretization-verification-gate.md`

输出完整只说明文件结构可复核，不证明边界条件、离散格式或物理参数正确。
