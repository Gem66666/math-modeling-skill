# 个人数学建模知识库

本目录用于存放专属于我的数学建模知识、规则和历史赛题经验。

## 当前内容

### workflow

用于把培训资料、论文和历史赛题转化为跨题可复用能力。

- [AI 辅助数学建模协作协议](./workflow/ai-collaboration-protocol.md)
  - 用输入契约替代万能长提示词
  - 分阶段传递事实、假设、证据和未知
  - 用 `READY`、`NEEDS_EVIDENCE`、`BLOCKED` 控制交接
  - 阻止补造数据、示例数字泄漏和无意义模型堆砌
- [从案例提炼可迁移建模能力](./workflow/case-knowledge-distillation.md)
  - 分离通用知识层与案例证据层
  - 提炼数据结构、方法前提、验证和反例
  - 防止题目常数进入通用规则
  - 生成用户可理解、可用于复试说明的知识迁移卡

### data-types

用于记录不同数据类型的识别与处理方法。

已建立：

- `data-types/compositional-data.md`
  - 成分数据识别
  - 零值和缺失值处理
  - CLR、ILR 变换
  - 分类、聚类、预测和相关分析规则
  - 模型门控与敏感性分析
- [空间网格数据](./data-types/spatial-grid-data.md)
  - 坐标、单位、符号和分辨率契约
  - 全局基线、局部化与插值边界
  - 空间验证与原始场复算

### method-gates

用于检查模型和统计方法的适用条件，防止因数据条件不满足而误用方法。

已建立：

- [模型使用条件门控索引](./method-gates/README.md)
- [统计检验适用条件门控](./method-gates/statistical-test-gates.md)
- [监督学习标签条件门控](./method-gates/supervised-label-gate.md)
- [覆盖路径规划门控](./method-gates/coverage-path-planning-gate.md)
- [抽样检验与接收决策门控](./method-gates/acceptance-sampling-gate.md)
  - 区分参数估计、假设检验和接收抽样
  - 选择超几何、二项及近似分布
  - 设计双方风险、OC 曲线和序贯停止规则
- [多阶段质量与回流决策门控](./method-gates/multi-stage-quality-decision-gate.md)
  - 先建立状态、动作、转移与收益闭环
  - 处理拆解、返工、回收和递归成本
  - 用枚举或动态规划约束智能优化声明
- [参数不确定性向决策传播门控](./method-gates/uncertainty-to-decision-gate.md)
  - 区分置信集、后验分布和鲁棒集合
  - 评价策略稳定性、后悔值和机会成本
  - 联合权衡信息价值与抽样成本
- [离散事件调度与可行性门控](./method-gates/discrete-event-scheduling-gate.md)
  - 用任务、工序、资源、事件和状态抽象动态系统
  - 独立检查资源冲突、期末在制品和目标口径
- [滚动时域优化与故障重调度门控](./method-gates/rolling-horizon-rescheduling-gate.md)
  - 定义观察、有限优化、执行和重算闭环
  - 阻止终端偏差、未来信息泄漏和无证据最优声明
- [随机仿真与策略比较门控](./method-gates/stochastic-simulation-validation-gate.md)
  - 审计随机过程、重复实验、共同随机数和置信区间
  - 分离优化情景与最终评价情景
- [可见性、遮挡与连续目标几何门控](./method-gates/visibility-occlusion-geometry-gate.md)
  - 区分中心点、有限采样和连续目标
  - 用最不利点、投影或视线判据检查完整覆盖
- [有效时间区间与并集目标门控](./method-gates/interval-union-objective-gate.md)
  - 寻找全部有效区间并计算并集长度
  - 分析多动作的互补、重叠和唯一贡献
- [离散分配与连续参数协同优化门控](./method-gates/mixed-discrete-continuous-coordination-gate.md)
  - 检查分层求解的独立性与贡献可加性
  - 用精确基线和联合复核约束元启发式结论
- [守恒律与多区域 PDE 机理建模门控](./method-gates/mechanistic-pde-modeling-gate.md)
  - 从储存、通量和源项建立完整定解问题
  - 审计维度约简、边界、界面、单位和守恒
- [机理模型参数反演与可辨识性门控](./method-gates/inverse-parameter-identifiability-gate.md)
  - 分离前向模型、观测算子、误差模型与参数约束
  - 区分拟合、可辨识性、独立验证和决策稳健性
- [PDE 离散化、稳定性与代码验证门控](./method-gates/pde-discretization-verification-gate.md)
  - 检查稳定条件、网格收敛、对流振荡和 ADI 分裂
  - 阻止陈旧注释、失效制造解和模型—代码边界不一致
- [仿真约束设计优化门控](./method-gates/simulation-constrained-design-gate.md)
  - 从轨迹提取峰值、斜率和阈值持续时间
  - 先利用单调性和可分解性，再选择优化器
  - 将参数重估、策略重优化和约束裕度连成稳健性闭环

以下文件保存多波束测线案例的领域实现细节，用于验证通用空间与覆盖规划规则，不作为其他题目的默认入口：

- [多波束覆盖几何与重叠率门控](./method-gates/multibeam-geometry-gate.md)
- [多波束航向与坡度分解门控](./method-gates/multibeam-direction-gate.md)
- [规则坡面测线规划与优化声明门控](./method-gates/multibeam-planning-gate.md)
- [网格海底审计、局部平面与鞍点门控](./method-gates/multibeam-terrain-gate.md)

## 使用原则

Agent 在分析赛题时，应先抽象任务和数据结构，再按需加载通用知识文件。题号案例只在需要核对具体公式、常数、运行证据或历史回归时读取。

不得一次加载全部个人知识库，避免无关内容干扰模型判断。

吸收赛题、培训讲解或论文时，执行 [案例知识提炼流程](./workflow/case-knowledge-distillation.md)。吸收 AI 提示词、协作模板或 Agent 工作流资料时，执行 [AI 协作协议](./workflow/ai-collaboration-protocol.md)，不得误建为题号案例。若某条知识删除题名与常数后不能迁移到至少两个不同场景，应保留在案例目录，不升级为通用规则。

## 后续计划

后续将逐步加入：

- 小样本数据
- 时间序列数据
- 面板数据
- 网络与图数据
- 评价类问题
- 预测类问题
- 优化类问题
- 分类与聚类问题
- 模型适用条件检查
- 历史赛题案例
- 接收抽样与多阶段质量决策的更多跨领域回归案例
- 动态调度工具的容量、空间冲突与任务守恒扩展
- 连续目标遮挡与区间并集的更多跨领域回归案例
- 反演参数的置信区间、制造解和守恒回归工具
