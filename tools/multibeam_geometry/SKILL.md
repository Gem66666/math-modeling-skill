---
name: 多波束覆盖几何计算
description: 计算倾斜海底覆盖几何、规则坡面测线，并审计、分区和布线规则网格水深。用于 CUMCM 2023 B 题及类似多波束任务的公式复核、局部平面拟合、鞍点识别、具体测线生成、三项指标复算和回归测试。
---

# 多波束覆盖几何计算

先读取：

```text
references/personal/method-gates/multibeam-geometry-gate.md
references/personal/method-gates/multibeam-direction-gate.md
references/personal/method-gates/multibeam-planning-gate.md
references/personal/method-gates/multibeam-terrain-gate.md
```

再调用：

```text
tools/multibeam_geometry/geometry.py
tools/multibeam_geometry/planning.py
tools/multibeam_geometry/terrain.py
tools/multibeam_geometry/grid_planning.py
```

必须显式声明坡度符号、航向角参考方向、开角是全角还是半角、宽度度量方向，以及采用的重叠率口径。

方向性口径用于复现培训材料表 1；真实覆盖判断使用有符号区间交叠。不得把负重叠率截断为 0。

问题四先用 `terrain.py` 审计地形，再用 `grid_planning.py` 在原始双线性网格上求波束首次交点。固定分带只作为保守基线；必须报告线段数量、评价分辨率和未计入转向成本的局限。

运行问题四基线：

```powershell
python -m tools.multibeam_geometry.scripts.run_cumcm2023b_q4 `
  --input "<附件.xlsx 的本地路径>" `
  --output-dir "<结果目录>" `
  --band-height-cells 10 `
  --phase-candidates 5
```

运行专项测试：

```powershell
python -m pytest tests/test_multibeam_geometry.py tests/test_multibeam_planning.py tests/test_multibeam_terrain.py tests/test_multibeam_grid_planning.py -q
```
