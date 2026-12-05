# v0.2验证记录

本地环境：2026-12-05，Python 3.14.7。新功能与首批功能一起验证：

- `python3 -m unittest discover -s tests -v`：70项通过，包括并发重复事件仅写入一次、非法事件回滚、任务与事件身份冲突、unknown阻止下一尝试、明确结案、技术失败不进二元分母、原始值与修订分离、读取不建库及不迁移无关库。
- 表格测试验证按记录ID连接不依赖行序，拒绝重复行与身份冲突，按语言／模型分层，合成与测量不混池，标签与评分支持集合分开，非响应不得有阴性或评分。
- 人工核验与方案测试覆盖初始证据、分歧与仲裁分列、暴露状态、缺材料不自动作反证、开发／确认簇隔离、未执行方案不得含已观察结果。
- `python3 tools/check_examples.py`：12组独立写定的固定输出符合预期，包括合法、规则不通过及输入拒绝三种退出码；其中记录器演练使用临时库，退出清理。此项也被测试套件调用，不合并宣传为82项测试。
- `python3 tools/verify_repository.py`及`git diff --check`：链接、状态、来源与选定代码提取范围、跟踪文件结构及空白检查通过。

CI矩阵已经配置为Linux Python 3.9／3.11／3.14及Windows／macOS Python 3.14。实际远端结果在发布核验后追加；配置存在不等于运行通过。

本批提取仅涉及canonical、digest、file_hash三项标准库辅助函数；保存原根Apache-2.0许可与署名、源码字节摘要和修改说明。未复制其他源程序、历史回答、密钥、API信封、人工标签或节目材料。未执行新的模型请求、研究实验或历史数据库导入。

旧`v0.1.0-offline`标签保留；本批计划使用独立`v0.2.0-offline`标签，各集固定链接随版本更新，发布后的验证与CI状态在main维护。

补丁v0.2.1：初次[CI运行](https://github.com/sunhighy-oss/ai-evaluation-open-source/actions/runs/47482886224)中Linux3.11／3.14和macOS3.14通过，Python3.9在Ubuntu26.04找不到可用解释器，Windows在文件检查步骤失败。修复为Ubuntu24.04、显式UTF-8文本与子进程解码、UTF-8 JSON输出和LF检出；本地用EncodingWarning升级为异常复查，不再依赖默认文本编码。新增旧终端编码回归后，共71项测试和12组固定输出通过。补丁跨平台结果待下一次远端CI核验，不覆盖初次失败记录。

最终补丁v0.2.2：两处测试SQLite连接改为显式关闭后，[跨平台运行](https://github.com/sunhighy-oss/ai-evaluation-open-source/actions/runs/47484302821)五组任务全部通过，核验代码提交为`f0e476ee1024526c05f44cc4a227ceb8fa2f3a63`。Windows也通过全部71项测试与12组固定输出。新建不带本地附加文件的克隆再次验证通过，无需安装依赖。版本元数据和入口随后更新到v0.2.2；最终tag与对应提交在OPEN_SOURCE_STATUS.json中核验登记，不覆盖旧失败历史。

最终标签核验：`v0.2.2-offline`对应`3573c7363a96ae27db0438703dbc6e5f83e089d8`，公开API确认20集入口与配套文件在该版本存在；[该标签提交的CI](https://github.com/sunhighy-oss/ai-evaluation-open-source/actions/runs/47484512907)五组全部通过。main上的状态归档只补充验证事实，不移动标签。
