# GitHub发布记录与后续事项

2026-12-05：用户创建公开仓库后，已通过SSH上传main及`v0.1.0-offline`。公开API核对仓库可访问、标签提交及20个逐集入口通过。仓库：https://github.com/sunhighy-oss/ai-evaluation-open-source 。原内容标签保留，真实链接与发布状态在main维护。下列清单作为后续维护流程保留。

1. 已确认公开仓库为`sunhighy-oss/ai-evaluation-open-source`。新增内容采用根Apache-2.0；维护者可补充偏好的贡献署名。未来提取源代码逐文件核对版权、NOTICE和依赖许可。
2. 审阅`git ls-files`、来源清单及20集入口，确认允许公开的路径名称与简述。原始交接文件留本地，数据、稿件、音视频、密钥、私聊和虚拟环境不入库。
3. 运行`python3 tools/verify_repository.py`、`python3 tools/check_examples.py`及`python3 -m unittest discover -s tests -v`；审阅固定预期输出与工具限制。另在干净环境核验支持的Python版本；当前仅声明实际本机测试结果。
4. 后续如增加历史案例，先取得每项公开授权，制作脱敏最小片段并绑定来源版本、选段和许可；授权不清时保留索引。不把合成数据当历史结果。
5. 已推送本地审阅版本并核验真实URL与commit/tag对应关系；`OPEN_SOURCE_STATUS.json`、`EPISODE_LINKS.json`已回填真实链接。节目制作会话读取main上的这两个文件，自行改节目说明。后续版本同样须先核验再更新链接。
6. 发布后确定问题反馈方式、贡献规则和持续集成安排。轻量记录数据库、历史数据导入及成熟代码提取仍为后续工作，不在首批产品声明中列为完成。
