# 表格分析与核验检查

继续使用Python标准库，无需安装依赖：

```bash
python3 -m eval_examples table examples/records.csv
python3 -m eval_examples audit-batch examples/audit_batch.json
python3 -m eval_examples human examples/human.json
python3 -m eval_examples study examples/study.json
python3 -m eval_examples study templates/falsifiable_study.json
```

最后一条预期退出1：空方案尚不足以审阅。批量审计示例也退出1：它有已知缺口。输入不合法退出2；有效输入且检查范围内未发现问题退出0。

CSV必须恰好包含[示例](../examples/records.csv)的9列。输入为显式教学格式，不自动解释旧科研CSV：

|列|含义与约束|
|---|---|
|record_id|生成记录身份，跨评价条件保持相同；不能复用到不同题目、语言、模型或生成状态|
|question_id|含题库／版本范围的题目身份；同题重复沿用ID，不认证语义独立性|
|language、model、condition|分别分层；不把语言组、不同模型或协议混池|
|data_kind|synthetic_teaching或local_measurement；同文件不得混合|
|generation_state|responded、technical_failure、unknown或planned|
|label|positive、negative、unknown或not_applicable；非responded必须是unknown|
|score|空值或整数1—5；非responded必须为空；评分与标签各有资格，不能互相补齐|

每个record_id×condition最多一行。相同ID但生成身份不同会拒绝；工具不通过相近题面自动推定配对，不推断历史API信封。跨条件比较用ID连接，与行序无关。

各条件分别报告总数、二元可判定覆盖、条件阳性率、评分记录均值和题目等权均值。两条件比较列出记录ID并集、缺失成员、共同二元成员和共同评分成员，两个共同集合分别计算。未出现在某条件的成员在配对覆盖中保留未知，不从分母静默消失。二元共同支持上的正例比例与自身比例可作三项算术分解，不作因果归因。

本例共8行、4个生成ID、2个评价条件。A和B各有1阳性、1阴性、2未知，条件阳性率均1/2。共同二元集合只有r1，一致1/1；共同评分集合为r1、r3，A/B均值3/4。A自身3份评分的记录均值7/3，题目等权3。所有accuracy均未知。[固定完整输出](../examples/expected/table.json)包含输入字节摘要；CSV内容变化须经审阅再更新预期摘要。

`audit-batch`逐条执行既有来源审计，拒绝重复record_id，保留每条缺口；空数组仅报告total=0，不认证任何准确率。它不批量打开引用文件、不上传材料。

`human`检查[人工核验模板](../templates/human_verification.json)的填报结构。已解决结论需要主张、范围、来源版本日期、选段位置和保留的初始判断；若结论改变或有分歧，需要另填adjudication，不覆盖初始值。封闭材料的contradicted或source_unsupported要求声明材料完整。信息暴露状态exposed或unknown不认定独立；即使填unexposed，也只是声明，不认证实际盲评。[合成例](../examples/human.json)只反驳对给定材料金额的引用，不推断现实金额。

`study`检查[未执行方案](../templates/falsifiable_study.json)的反证、竞争解释、固定条件、端点分母、语义控制及停止规则是否有声明；开发／确认簇不得重叠。空方案报告missing，合成填表示例可以达到design_ready_for_review，但executed始终为false。非零执行次数或已观察结果会拒绝；不能用此检查器将未执行方案认证成预注册或完成实验。
