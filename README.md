# AI评测实录：从回答到验证

《AI评测实录：从回答到验证》EP00—EP19的配套入口。提供可离线运行的合成教学示例、轻量评测记录器、规则检查器与研究核验工具，适合先手算、再运行、再查限制。

仅需 **Python 3.9及以上**，使用标准库，无需安装依赖、API key或下载模型。在仓库根目录运行：

```bash
python3 tools/check_examples.py
python3 -m unittest discover -s tests -v
python3 -m eval_examples analyze examples/analysis.json
python3 tools/scale_and_support.py
python3 tools/ledger_demo.py
python3 -m eval_examples table examples/records.csv
```

第一条命令应显示12项PASS，包括预期被拒绝的输入。分析示例应得到：条件阳性率1/2、共同二元一致率1/1（准确率仍为null）、记录均值1.4与题目等权均值3、有限集合错误比例界0.1—0.3。输出详情见[固定预期输出](examples/expected/analysis.json)。

可用功能：

|入口|能做什么|限制|
|---|---|---|
|`analyze`|分母与覆盖、配对一致、重复权重、未知错误界|不产生独立真值或总体推断|
|`assessment`|检查教学版字段、类型、状态、null和反馈|格式通过不认证内容或任务成功|
|`schedule`|检查正时长及同资源时段重叠|不求解、不检查完整需求或最优性|
|`audit`|核对声明的尝试身份、响应缺口和字段修订依据|不认证请求真实性、权重身份或准确率|
|[记录器](docs/LEDGER.md)|追加任务、尝试、原始评分与修订；事务与幂等登记|只记录本地声明，不发送请求、不认证材料真实性|
|`table`|严格CSV身份连接、分层、条件与评分共同集合|不自动导入历史数据库、不认证语义配对|
|`audit-batch`、`human`、`study`|批量缺口、人工核验结构、方案反证与隔离检查|证据真实性和研究执行状态不由结构检查认证|
|量尺与支持示例|展示单调重编码及差值三项分解|均值依赖量尺；恒等式不识别因果|
|[模板](templates/README.md)|评测记录、人工核验、可证伪研究设计|模板和候选设计均未执行|

进一步阅读：[快速开始](docs/QUICKSTART.md)、[20集对应入口](docs/EPISODES.md)、[实现盘点](docs/IMPLEMENTATION_INVENTORY.md)、[来源与边界](docs/SOURCES_AND_LIMITS.md)、[许可清单](docs/LICENSE_INVENTORY.md)、[后续发布事项](docs/PUBLISHING.md)、[记录器](docs/LEDGER.md)、[表格与核验](docs/TABLES_AND_REVIEW.md)、[贡献说明](CONTRIBUTING.md)。

所有`examples/`数据均为合成教学数据。首批没有复制历史回答、原始API信封、私人聊天、音视频或科研数据集。历史材料只登记相对位置、版本摘要和使用范围。**12600是记录位**，对应保存稿区分21条生成错误、1个空占位和12578份非排除回答文本；这些是来源版本信息，不是本仓库重跑的结果。

一致率不是准确率；条件分母不可偷换；未知不当阴性；原始值、派生值与人工／程序修订应分开。小型化与同源配对仍是候选研究设计，没有已认证的能力保留比例，技术复核也不等于期刊录用。

已发布至[GitHub公开仓库](https://github.com/sunhighy-oss/ai-evaluation-open-source)；当前配套版本为`v0.2.1-offline`，旧版`v0.1.0-offline`保留；新版本细节见[版本记录](docs/CHANGELOG.md)。各集固定版本链接见下列索引；发布链接与状态在main分支维护，原内容标签保持不变。协作状态见[OPEN_SOURCE_STATUS.json](OPEN_SOURCE_STATUS.json)，各集本地入口及版本见[EPISODE_LINKS.json](EPISODE_LINKS.json)。新写代码、文档、合成数据与模板采用Apache-2.0，适用范围及未纳入材料见许可清单。
