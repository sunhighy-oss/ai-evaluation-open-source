# 合成教学数据

本目录的输入全部是新建的合成数据，没有历史API调用、真实回答或人工金标。
`expected/` 是评审用的固定输出。完整执行：`python3 tools/check_examples.py`。

|输入|命令|预期退出码|含义|
|---|---|---:|---|
|analysis.json|analyze|0|条件阳性率1/2；共同二元一致率1/1，准确率未知；记录均值1.4，题目等权3；有限集合错误界0.1—0.3|
|assessment.json|assessment|0|结构通过，未知仍是null，任务成功与事实准确率未知|
|assessment_invalid.json|assessment|2|未知标签却给false，拒绝接受|
|schedule.json|schedule|0|半开区间[0,1)、[1,2)可相接；未检查任务是否齐全、依赖或最优性|
|schedule_conflict.json|schedule|1|同资源时段重叠|
|audit.json|audit|1|响应缺失、字段派生无修订依据；原始值保留|

`python3 tools/scale_and_support.py` 演示EP09/14/15：自身分母A=1/2、B=2/5，
共同分母A=0/1、B=1/1；这是一组合成的嵌套支持集计数，展示排序变化。
量尺X=[1,5]、Y=[4,4]，原均值[3,4]，单调重编码后[5.5,4]。
三项分解为[0.5,-1,0.6]，相加等于自身差0.1（浮点显示可能有尾差）。
它们既不识别因果，也不证明任何真实模型排名。

第二批新增：

|输入／入口|命令|预期退出码|预期重点|
|---|---|---:|---|
|records.csv|table|0|8行／4记录ID；共同二元集合r1，共同评分集合r1/r3|
|study.json|study|0|可审阅结构完整，executed仍false|
|templates/falsifiable_study.json|study|1|空方案报告missing|
|human.json|human|0|封闭合成材料反证；factual_accuracy仍null|
|audit_batch.json|audit-batch|1|逐条保留缺口；不合并成准确率|
|tools/ledger_demo.py|单独运行|0|原标签negative、修订positive；总体1阳性／2未知|

`check_examples.py`合计检查12组固定输出，不创建长期数据库。人工核验与研究设计的填表示例均为合成；运行检查器不执行研究。
