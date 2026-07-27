# 个人数学建模知识库

本目录用于存放专属于我的数学建模知识、规则和历史赛题经验。

## 当前内容

### data-types

用于记录不同数据类型的识别与处理方法。

已建立：

- `data-types/compositional-data.md`
  - 成分数据识别
  - 零值和缺失值处理
  - CLR、ILR 变换
  - 分类、聚类、预测和相关分析规则
  - 模型门控与敏感性分析

### method-gates

用于检查模型和统计方法的适用条件，防止因数据条件不满足而误用方法。

已建立：

- [模型使用条件门控索引](./method-gates/README.md)
- [统计检验适用条件门控](./method-gates/statistical-test-gates.md)
- [监督学习标签条件门控](./method-gates/supervised-label-gate.md)
- [多波束覆盖几何与重叠率门控](./method-gates/multibeam-geometry-gate.md)
- [多波束航向与坡度分解门控](./method-gates/multibeam-direction-gate.md)
- [规则坡面测线规划与优化声明门控](./method-gates/multibeam-planning-gate.md)
- [网格海底审计、局部平面与鞍点门控](./method-gates/multibeam-terrain-gate.md)

## 使用原则

Agent 在分析赛题时，应先判断题目涉及的数据类型，再按需加载对应知识文件。

不得一次加载全部个人知识库，避免无关内容干扰模型判断。

## 后续计划

后续将逐步加入：

- 小样本数据
- 时间序列数据
- 面板数据
- 空间数据
- 网络与图数据
- 评价类问题
- 预测类问题
- 优化类问题
- 分类与聚类问题
- 模型适用条件检查
- 历史赛题案例
