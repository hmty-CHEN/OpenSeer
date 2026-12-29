# 数据与发行范围

[来源与致谢](SOURCES.md)列出官方、社区和技术资料的作者、出处及使用位置。

源码包包含引擎和训练实现、回归测试、规则编号、特征映射、训练配置和文档。模型参数作为单独的 NPZ 文件提供。两者均不需要个人配置、原始对局、开发记录、运行日志、客户端文件或完整训练检查点。

## 外部输入

准备脚本在 `refs/` 下按下表查找三个 Git 工作树。下载前请自行核对各来源的授权及适用条款。未提供明确许可的材料请先取得使用权限。Apache-2.0 仅适用于本项目有权许可的部分。

| 本地目录与上游 | 固定提交 | 用途 |
| --- | --- | --- |
| [SeerAPI__config-sources](https://github.com/SeerAPI/config-sources/tree/c7a4b0b74afe69c342004e6db39cda0afedd3b2a) | `c7a4b0b` | Unity 和 HTML5 配置、技能石、装备、竞技限制 |
| [SeerAPI__patch-sources](https://github.com/SeerAPI/patch-sources/tree/c6477623288e3fb7a310a0cc8fe4b83f2f913f31) | `c647762` | 效果描述和参数修订，遵循上游 MIT 许可 |
| [Yozakur4__seer-pvp-ai](https://github.com/Yozakur4/seer-pvp-ai/tree/a1a55f81da8cfe057d17ce876b12851ef59fd92f) | `a1a55f8` | 仅读取巅峰榜单下的全段位双榜合并 CSV |

`tools/prepare.sh --fetch` 仅在目录缺失时下载，不覆盖已有工作树。遇到版本不符或已跟踪的改动会停止。准备过程只解析上述数据文件，不运行上游程序。固定版本不可用时，可将已获授权的对应 Git 工作树放到表中路径。

## 随源码保留的数值

- `training/data/cores.json` 只含模拟资格赛筛选出的 342 个六人组合，每行六个精灵编号，用于初始阵容采样。
- `tier.json` 是依据社区强度榜整理的索引和新增精灵集合，用来估计抽样热度。没有用榜单名次直接定义胜负。
- `fx_sort.json` 和 `hidden_counters.json` 是训练代码使用的特征类别和屏蔽规则。
- `pp_shift.json` 保存模拟自博弈中按技能和魂印编号汇总的 PP 变化估计，不含单局记录。
- 注释里的 cv、opus、rpid 等数字指向公开机制资料。文中引用的游戏名称、术语及资料均归各自权利人所有。

## 本地生成

`data/`、`engine/gen/`、`engine/build/`、`training/data/*.pt` 和 `runs/` 均在本地生成并默认忽略。公开实现使用通用培养规则。请勿上传第三方原始配置、生成表、个人配装、检查点、日志、截图或未经检查的压缩包。

发布前执行 `git add` 指定文件，再运行 `python tools/audit.py`。脚本扫描索引中的路径、模式、大小和常见敏感字段，不检查历史和发行附件。请人工复核变更、提交署名与模型卡中的 SHA-256。只从审核后的提交执行 `git archive` 导出源码。
