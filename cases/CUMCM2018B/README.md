# CUMCM 2018 B：动态调度案例证据

## 案例定位

本目录不是一套只能解决单 RGV 赛题的 Skill，而是通用动态调度知识的案例证据和回归入口。

处理本案例前先加载：

1. [离散事件调度与可行性门控](../../references/personal/method-gates/discrete-event-scheduling-gate.md)
2. [滚动时域优化与故障重调度门控](../../references/personal/method-gates/rolling-horizon-rescheduling-gate.md)
3. [随机仿真与策略比较门控](../../references/personal/method-gates/stochastic-simulation-validation-gate.md)
4. [调度事件日志验证器](../../tools/schedule_validator/SKILL.md)

再读取本目录中的题目约束、论文方法、培训评价和附件字段。

## 从本题升级出的通用能力

- 把连续生产过程压缩成离散事件和最小充分状态；
- 先证明时间表可行，再比较目标函数；
- 区分完工量、机器等待、搬运距离和资源利用率；
- 用容量上界、简单规则和小规模精确解约束近似算法；
- 用有限展望执行一步再重算，处理实时请求和故障；
- 对随机故障执行重复仿真、配对比较和概率实现审计；
- 把期末在制品、报废品和未完成任务从成品中分离。

## 只留在案例层的内容

- 机器与搬运设备的具体数量和线性布局；
- 单班时长、移动、装卸、加工、清洗和维修参数；
- 奇偶编号设备的具体差异；
- 历史论文报告的产量、布局和故障次数；
- 官方附件表的具体列名。

这些信息可用于复现和回归，但不得写成所有动态调度题的默认常数。

## 当前文件

- [source-evidence.md](./source-evidence.md)：资料事实、方法比较和证据边界；
- [oral-defense-card.md](./oral-defense-card.md)：用户能够讲清的项目贡献与局限。
