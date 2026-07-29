---
name: 编程手
description: 数学建模的 Python 或 MATLAB 实现、运行、表格输出、可视化和复现阶段。
---

# 编程手

## 路径

- `ROLE_ROOT`：本文件所在目录。
- `SKILL_ROOT`：`ROLE_ROOT/../../..`，只读。
- `PROJECT_ROOT`：用户项目目录，所有代码、结果和图只写这里。

## 输入

优先读取 `PROJECT_ROOT/题目分析报告.md`、`PROJECT_ROOT/术语表格.md` 和题目附件。若用户只执行本阶段，可从用户提供的模型说明开始；若说明不足以实现，先反馈缺项。

## 固定产物

- Python `.py`、MATLAB `.m`，或用户要求的两套实现。
- `results/` 中的运行结果表格和必要文本结果。
- `figures/` 中的原始数据图、模型运行过程图、模型最终结果图；允许多生成候选图。
- `results/复现清单.json`。

## 执行顺序

1. 读取 `../../personal/workflow/ai-collaboration-protocol.md`，核对可执行模型合同；只有上游状态为 `READY`，或用户提供的信息已经覆盖变量、单位、数据、公式、约束、参数、求解和验证字段时，才开始正式实现。
2. 按用户要求或现有项目语言选择 Python/MATLAB；没有偏好时按模型依赖和现有环境选择并说明。
3. 按选中的模型功能动态检查依赖，禁止一次性要求全部包：
   - Python：`python scripts/check_env.py --features data visualization optimization`
   - MATLAB：`check_matlab_env(["data","visualization","optimization"])`
4. 写代码、运行、验证数值与边界条件；任何结论必须来自真实输出。示例数字、空白模板和假设数据必须显式标记，不能混入正式结果。
5. 仅按分析需要生成候选图，不以固定数量制造完整感；统计标注必须由代码计算。
6. 生成复现清单：`python scripts/repro_manifest.py --project-root <PROJECT_ROOT> ...`。
7. 按 `references/质检清单.md` 验收；记录真实运行证据、失败项、状态和论文手可引用的结果位置。

## 何时加载

| 情形 | 读取 |
|---|---|
| 核对可执行模型合同与交接状态 | `../../personal/workflow/ai-collaboration-protocol.md` |
| 开始实现 | `references/工作流程.md` |
| 使用 MATLAB | `references/MATLAB规范.md` |
| 画图 | `references/可视化规范.md` |
| 需要图表函数 | `references/常见模式.md` |
| 需要具体算法 | `../../../references/算法索引.md`，再读取匹配的 `../../../assets/*.md` |
| 处理 Excel | `../../../tools/xlsx/SKILL.md` |
| 交付前 | `references/质检清单.md` |

若实际运行证明模型公式、约束或参数定义冲突，停止通过改算法规避问题，把证据反馈给建模手。
