# 快速开始

使用系统已有的Python 3.9+，无需pip、虚拟环境、Ollama或任何账户。先进入本仓库根目录，执行README中的命令。示例与测试不会读取资料源、访问网络或发起模型调用。

分别运行检查器：

```bash
python3 -m eval_examples assessment examples/assessment.json
python3 -m eval_examples assessment examples/assessment_invalid.json
python3 -m eval_examples schedule examples/schedule_conflict.json
python3 -m eval_examples audit examples/audit.json
```

退出码0表示输入已处理且检查范围内未发现违规；1表示合法输入中发现规则或审计问题；2表示输入不符合契约或无法读取。第二条预期退出2，第三、四条预期退出1。错误JSON写入stderr，正常报告写入stdout。不会自动改写输入，也不会保存或补发请求。

可以用`> local/report.json`保存报告，先自行建立`local/`目录；该目录默认不进入Git。只向工具提供已经脱敏的教学数据。输入契约由固定示例展示，接口没有自动适配源科研数据库的能力。

分析输入的`labels`及`other_labels`必须按同一批对象、同一顺序配对。标签取`positive`、`negative`、`unknown`、`not_applicable`。二元比例只用positive和negative，覆盖率使用全部计划对象。空分母输出null，不能读成零。标签阳性是某规则下的标签，不自动表示独立确认的事实错误。

`scores`按一个模型、同一条件、同一端点提供。`record_id`必须唯一；`question_id`应包含题库、语言、版本等必要范围。工具不会判断同ID是否同义，也不会识别跨模型混池。题目等权先求题内重复均值，再对题目均值等权；ID个数不代表语义独立题数。

`evidence`的`confirmed_errors`要求使用者提供独立参照已经确认的错误数，不能直接填模型阳性数。逻辑上下界以预定有限集合及已解决参照正确为条件，没有抽样置信度或总体外推资格。

教学版`assessment`恰好接受6个字段：status、score_state、score、label、flag、feedback。它不是原工程评测协议的兼容实现。`accepted`可以保留unknown；`refused`和`unassessable`不得带分数或二元标签。分数用整数1—5，布尔值不当整数；unknown和not_applicable用null。它不核验反馈的真实性，也不要求总分和事实标签机械对应。

审计输入的`request`与`response`可以为null；否则只含attempt_id和model。`fields`逐项保留raw、derived和revision；变化需要actor、reason和rule_version。工具只检查声明是否完整，不能核实修订理由是否真实，也不保存不可篡改日志。没有变化不代表原始值正确。排程时间使用同一任意单位，区间按左闭右开解释。

第二批入口见[本地记录器](LEDGER.md)及[表格分析与核验](TABLES_AND_REVIEW.md)。`tools/check_examples.py`当前共12组固定输出；新增命令均只处理明确提供的本地文件，数据库初始化不会覆盖已有文件。
