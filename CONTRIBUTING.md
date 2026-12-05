# 贡献与问题反馈

在[GitHub Issues](https://github.com/sunhighy-oss/ai-evaluation-open-source/issues)报告问题，请附Python版本、操作系统、最小合成输入、实际输出和预期输出。不要附真实回答、私人聊天、密钥、设备编号、内部文件路径或未经授权的材料。

本项目优先维护少量离线可复用工具。新增规则请明确输入单位、判定范围、未知状态和分母；不要把格式通过、局部规则通过或多数一致写成事实准确率。演示数据必须标明合成；未来方案必须保持未执行状态，除非另有可追溯执行证据。

提交前运行：

```bash
python3 tools/verify_repository.py
python3 tools/check_examples.py
python3 -m unittest discover -s tests -v
git diff --check
```

为身份、状态转换、分母或持久化行为的变化增加能发现实际错误的测试；固定输出由评审者手算／核对后更新，不要直接用当前实现批量覆盖expected目录。

新代码采用Apache-2.0。复制或改编其他代码须保留适用版权和修改说明，更新NOTICE、许可清单及来源版本。原始资料许可不明时只列来源。提交拉取请求表示你有权按本项目许可提交相关内容；不要自行改写别人的版权归属。

发布时创建新版本tag，保留旧tag；各集链接须指向对应版本中的实际入口。`OPEN_SOURCE_STATUS.json`和`EPISODE_LINKS.json`供节目制作会话读取，本仓库不直接编辑节目材料。
