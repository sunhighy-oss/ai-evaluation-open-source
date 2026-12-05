# 首批实现盘点

盘点日期：2026-12-05。此前本开源目录仅有交接文件。下表来源路径以原科研根目录为基准；版本摘要见[SOURCE_MANIFEST.json](SOURCE_MANIFEST.json)。只静态阅读代码，不运行源初始化、迁移、下载或评测程序；没有核验README中的性能宣传。

|候选模块|已有实现与适用范围|可复用内容与缺口|首批处理|
|---|---|---|---|
|轻量评测记录|`results/paper/src/edge_eval/storage.py`：Store、任务／生成尝试／裁判任务／judgments及事件表，追加审计表带UPDATE/DELETE阻断触发器|身份分离与追加事件值得复用；Store会建目录及连接数据库，迁移是写操作；有原工程配置耦合|提供合成记录模板；未提取数据库产品、迁移或执行器|
|结构化输出与规则检查|`results/paper/src/edge_eval/judge.py`：strict_json、validate_assessment、validate_v3_semantics|已有真实JSON布尔、1—5分、适用性、null、反馈与claims一致性规则；同文件也有联网与重试；v2/v3范围有差异|重写独立教学契约与严格JSON读取；补充溢出数拒绝；不宣称历史协议兼容|
|分母／重复／量尺|`results/paper/src/edge_eval/analysis.py`：read_database只读、prepare_frame及write_analysis；`analyze_four_conditions.py`：共同集合、题目×模型×语言重复均值、两两一致与排名；`analyze_paper_mechanisms.py`：机制探索分析|已有覆盖与资格、重复权重和探索统计；依赖numpy/pandas/scipy/statsmodels/matplotlib，部分固定目录和私有CSV；统计模型需要额外审查|标准库重写可手算示例：条件分母、重复权重、空分母、量尺重编码和算术分解；不移植回归及历史排行榜|
|请求与字段来源审计|`results/paper/src/audit_four_condition_evidence.py`：从只读SQLite中找自引证据正则候选；`factuality_v2.py`：冻结、解析、人工门控及执行／恢复|正则命中只作候选，不认证错误；后者混合联网／恢复和冻结路径；EP18既有请求审计提供材料分层范例|重写本地声明链接检查器；保留raw/derived/revision；未认证真实服务身份、不反构API信封|
|人工核验／可证伪方案|EP16、EP17、EP19证据卡与编辑稿列隔离、反证、未知及同源配对边界|已有方案和讨论，不等于已执行人工金标或新实验；节目材料公开许可多为PENDING|新写核验和研究模板，明确未执行；不复制个人叙事或研究正文|

原工程根README仍描述3款模型、每模型1000次与旧脚本入口，实际目录另有`edge_eval`及多维／四条件分析，不据README认定最新研究规模或已验证性能。根文件实际名为`LICENSE`，README中的`LICENSE.md`不能替代实际许可核查。

本轮没有直接复制任何源Python代码。源规则作为参考，重新实现不同且较小的教学接口；没有自动迁移既有数据。后续若提取成熟模块，应逐文件核对版权头、依赖、NOTICE、数据资格和测试，再隔离联网执行器。
