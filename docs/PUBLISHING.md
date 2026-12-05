# GitHub发布记录与后续事项

2026-12-05：用户创建公开仓库后，已通过SSH上传main及`v0.1.0-offline`。公开API核对仓库可访问、标签提交及20个逐集入口通过。仓库：https://github.com/sunhighy-oss/ai-evaluation-open-source 。原内容标签保留，真实链接与发布状态在main维护。下列清单作为后续维护流程保留。

1. 已确认公开仓库为`sunhighy-oss/ai-evaluation-open-source`。新增内容采用根Apache-2.0；维护者可补充偏好的贡献署名。未来提取源代码逐文件核对版权、NOTICE和依赖许可。
2. 审阅`git ls-files`、来源清单及20集入口，确认允许公开的路径名称与简述。原始交接文件留本地，数据、稿件、音视频、密钥、私聊和虚拟环境不入库。
3. 运行`python3 tools/verify_repository.py`、`python3 tools/check_examples.py`及`python3 -m unittest discover -s tests -v`；审阅固定预期输出与工具限制。另在干净环境核验支持的Python版本；当前仅声明实际本机测试结果。
4. 后续如增加历史案例，先取得每项公开授权，制作脱敏最小片段并绑定来源版本、选段和许可；授权不清时保留索引。不把合成数据当历史结果。
5. 已推送本地审阅版本并核验真实URL与commit/tag对应关系；`OPEN_SOURCE_STATUS.json`、`EPISODE_LINKS.json`已回填真实链接。节目制作会话读取main上的这两个文件，自行改节目说明。后续版本同样须先核验再更新链接。
6. 发布后确定问题反馈方式、贡献规则和持续集成安排。v0.2已增加轻量记录器和三项辅助函数提取；历史数据自动导入、联网执行和全套研究统计包仍未实现，也不作为当前版本的已完成功能。

v0.2增加GitHub Actions自动测试矩阵：Ubuntu24.04 Python 3.9／3.11／3.14，Windows与macOS Python 3.14。使用官方[checkout](https://github.com/actions/checkout)与[setup-python](https://github.com/actions/setup-python)文档中的v7，权限仅contents:read；测试阶段不调用模型服务。CI本身需要GitHub网络及Python环境准备，不把其环境下载计作模型下载，也不称本地离线。运行结果另记验证记录。

第二批完成轻量本地记录器、严格CSV分析、批量来源审计、人工核验与研究方案检查、贡献指南及CI。最终补丁v0.2.2的版本链接见main上的协作索引；五组跨平台运行的证据见[验证记录](VALIDATION_V020.md)。旧标签保留，未经授权的真实材料、联网评测及历史数据库自动导入继续不启用。
