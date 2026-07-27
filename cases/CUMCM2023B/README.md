# CUMCM 2023 B 题案例

## 题目

多波束测线问题。

## 本案例的用途

本案例不是一套只能解决多波束测线题的独立 Skill，而是空间网格建模与覆盖路径规划能力的验证案例，重点检查 AI 是否能够：

- 从平面海底推广到有坡度海底，正确建立多波束覆盖几何
- 区分沿测线坡度与垂直测线坡度
- 给出在倾斜海底上仍有明确物理意义的重叠率定义
- 在覆盖、重叠率与测线总长度之间建立约束优化问题
- 由规则网格水深数据完成地形分区、局部建模与全域验证
- 谨慎区分“算法得到的较优方案”与“已证明的全局最优方案”

## 从本题升级出的通用资产

| 原题现象 | 跨题通用思想 | 通用入口 | 其他适用场景 |
|---|---|---|---|
| 规则网格水深数据 | 先建立坐标、单位、符号、空值和分辨率契约 | `references/personal/data-types/spatial-grid-data.md` | 高程、污染、气象、遥感与需求网格 |
| 全局坡面不能表达局部地形 | 先用简单全局模型作基线，再由残差和曲率决定局部化 | `references/personal/data-types/spatial-grid-data.md` | 分区回归、局部趋势、自适应网格 |
| 测线方向改变覆盖宽度 | 将环境梯度分解为沿路径与横跨路径的作用分量 | `references/personal/method-gates/coverage-path-planning-gate.md` | 无人机、机器人、风场与流场作业 |
| 要完全覆盖且控制重叠和长度 | 先保证硬约束，再优化遗漏、过度覆盖、作业与调度成本 | `references/personal/method-gates/coverage-path-planning-gate.md` | 喷洒、清扫、巡检、扫描与表面加工 |
| 在拟合地形上规划 | 代理模型用于求解，最终指标回到原始场或高保真环境复算 | 两个通用入口 | 所有代理模型优化 |
| 只枚举有限方案 | 启发式或有限搜索只能声明候选集内较优，不能声称全局最优 | 覆盖路径规划门控 | 路径、调度和组合优化 |

多波束开角、海里换算、重叠率范围、具体测线和数值回归仍保留在本案例及 `multibeam-*` 文件中，只作为领域实现和测试证据。

## 用户完成的任务拆解

以下四问概括由用户在阅读资料后独立完成，是本项目保留的真实参与记录：

1. 根据坡度、水深和开角计算左右覆盖宽度与总覆盖宽度，并为坡面情况下的相邻条带重叠率给出合理定义。
2. 计算沿测线方向的坡度以确定船舶移动后的水深，计算与测线垂直方向的坡度以确定波束覆盖宽度。
3. 完全覆盖矩形海域，将重叠率保持在 10% 至 20%，并使测线总长度尽可能短。
4. 根据规则网格水深数据设计具体测线，计算总长度、漏测面积百分比和重叠率超过 20% 部分的总长度。

## 资料使用优先级

1. 赛题原文、官方评阅要点和评分细则
2. 教师培训材料
3. 优秀论文及其可复现实验
4. AI 推断或未经验证的经验性结论

当资料之间存在冲突时，不因论文获奖而自动采纳其方法；应优先检查定义、模型条件、数值结果与官方要求是否一致。

## 渐进式加载

处理本案例时按需读取：

1. 先读取 [`spatial-grid-data.md`](../../references/personal/data-types/spatial-grid-data.md) 与 [`coverage-path-planning-gate.md`](../../references/personal/method-gates/coverage-path-planning-gate.md)，完成跨题结构判断。
2. 再读取本文件，确认原题任务链与证据层级。
3. 处理问题一的领域覆盖几何时读取 [`multibeam-geometry-gate.md`](../../references/personal/method-gates/multibeam-geometry-gate.md)。
4. 处理问题二的领域航向与坡度公式时读取 [`multibeam-direction-gate.md`](../../references/personal/method-gates/multibeam-direction-gate.md)。
5. 处理问题三的规则坡面布线时读取 [`multibeam-planning-gate.md`](../../references/personal/method-gates/multibeam-planning-gate.md)。
6. 处理问题四的原始网格、局部平面和鞍点时读取 [`multibeam-terrain-gate.md`](../../references/personal/method-gates/multibeam-terrain-gate.md) 与 [`terrain-audit.md`](./terrain-audit.md)。
7. 生成具体测线和三项指标时读取 [`problem4-baseline.md`](./problem4-baseline.md)。
8. 需要制定完整解题方案时读取 [`gold-workflow.md`](./gold-workflow.md)。
9. 需要准备项目介绍或复试问答时读取 [`oral-defense-card.md`](./oral-defense-card.md)。

问题一至问题三的几何、方向和规则坡面布线门控已经建立。问题四已完成原始网格审计、局部平面、鞍点识别、分带测线和三项指标复算。当前结果是可复现的保守基线；下一阶段继续接入局部等深线方向和调度成本。
