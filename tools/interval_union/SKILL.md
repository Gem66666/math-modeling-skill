---
name: interval-union-validator
description: 合并多个动作的有效时间窗，计算总并集、最长连续区间、重复覆盖与各动作唯一贡献。
---

# 有效时间区间并集验证器

## 何时使用

当题目明确要求重复有效时间不能累计，或多个策略共同产生分段时间窗时使用。

本工具不判断某个时刻为什么有效；它只对建模程序输出的区间做独立合并和计量。

## 输入

```json
{
  "tolerance": 1e-9,
  "groups": {
    "action-1": [[0, 2], [4, 5]],
    "action-2": [[1, 3]]
  }
}
```

- 每个区间写成 `[start, end]`；
- 终点必须不早于起点；
- 零长度区间被忽略；
- 间隔不超过 `tolerance` 的区间会合并。

## 运行

```powershell
python tools/interval_union/intervals.py intervals.json
```

保存报告：

```powershell
python tools/interval_union/intervals.py intervals.json --output results/intervals.json
```

## 输出

- `merged_intervals`：全部动作的区间并集；
- `total_union_length`：总有效时长；
- `longest_continuous_length`：最长连续有效时长；
- `standalone_length`：各动作单独使用时的有效时长；
- `unique_contribution`：移除该动作后损失的并集时长；
- `overlap_redundancy`：单独时长之和减去并集时长。

## 使用边界

- 输入区间必须来自真实运行的几何、状态或业务判定；
- 工具不会发现时间扫描漏掉的短区间；
- 运行前应按 `interval-union-objective-gate.md` 做步长收敛和切换点定位；
- 唯一贡献不是因果贡献，也不等于动作的全部业务价值；
- 冗余在可靠性问题中可能是有意设计，不能机械删除。
