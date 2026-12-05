# 轻量本地评测记录器

`python3 -m eval_examples.ledger`管理一个新建的本地SQLite记录文件。它保存使用者已经发生的动作声明，不发送请求、不自动重试、不读取密钥。一个文件只对应一个固定run_id和data_kind，类型为`synthetic_teaching`或`local_measurement`。真实材料不因记录入库而取得公开资格。

先运行完整的临时目录演示：

```bash
python3 tools/ledger_demo.py
```

预期：3个任务中t1已返回、t2完成状态未知、t3尚未尝试；t1原始标签negative保留，另存修订后的positive；汇总为1阳性、2未知，条件阳性率1/1，覆盖1/3，accuracy仍为null。与[固定输出](../examples/expected/ledger.json)逐项比较。[全部输入动作](../examples/ledger_walkthrough.json)只含合成数据，演示退出后临时数据库自动清理。

手工使用时先建立忽略目录`local/`，将输入准备成独立JSON文件：

```bash
python3 -m eval_examples.ledger init local/run.sqlite local/run.json
python3 -m eval_examples.ledger task local/run.sqlite local/task.json
python3 -m eval_examples.ledger event local/run.sqlite local/event.json
python3 -m eval_examples.ledger report local/run.sqlite
```

输入对象形状可以逐项参照演示文件中的metadata、tasks数组元素和events数组元素。命令每次接收一个对象，不将完整演示JSON直接传给init。所有成功命令退出0，输入或数据库错误退出2；报告只写stdout，保存报告由使用者决定。

任务恰好包含task_id、question_id、model、condition四个非空字符串。模型和条件不同的任务分别汇总；同题重复应使用不同task_id，question_id仍保持相同并包含版本范围。任务身份不能覆盖；重复登记相同内容无新增记录，ID相同但内容不同则拒绝。

每个事件含event_id、task_id、kind和payload。event_id在整库唯一，同内容重复提交幂等，内容冲突则拒绝。事件类型及payload如下：

|kind|payload字段|前提|
|---|---|---|
|attempt_started|attempt_id、request_ref|同任务不得复用attempt_id；当前没有started／unknown尝试|
|attempt_finished|attempt_id、state、response_ref、actor、reason|只能结束当前started尝试；state取responded、technical_failure或unknown|
|attempt_resolved|同上|只能将当前unknown结案为responded或technical_failure；须填操作者与依据|
|assessment_recorded|attempt_id、assessment|只能为当前responded尝试登记一次；assessment沿用教学6字段契约|
|assessment_revised|assessment_event_id、replacement、actor、reason、rule_version|指向原始评分事件；另存修订，原文不改|

request_ref可为null，表示没有对应请求材料；responded必须有非空response_ref。引用只是使用者声明，工具不打开其指向材料，也不认证实际发送、服务身份或证据真实。未知尝试通过明确结案后才能记下一次尝试；这是本地登记限制，不是供应商的远端幂等保证。

报告包含所有事件、原始评分、历次修订和当前有效值。新尝试不继承旧尝试标签。技术失败、缺评分或未接受的评分保持unknown，不能因“已结案”变成阴性。报告的摘要哈希只标记当前导出内容，不证明材料在远端真实发生。

初始化采用排他创建，已有文件一律拒绝；后续写入只打开已存在且应用标记及版本相符的记录库，不迁移原科研数据库。报告用SQLite只读连接和一致快照。写操作使用事务，同event_id并发提交只入库一次，失败不留下半条事件。

UPDATE／DELETE触发器防止误覆盖。**数据库文件所有者仍能移除触发器或直接修改文件，这不是防篡改存证系统**。首版不做数据库加密、多人服务、历史导入或自动恢复；不应把未经脱敏的数据库、报告直接上传GitHub。
