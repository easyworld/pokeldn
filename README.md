# pokeldn 简体中文语言插件

独立数据插件，适用于上游保留的 **插件 API 1.9** 语言包格式。
版本 3.22.0 对应上游 `v0.82.0`（`29cc0f18`，主程序插件 API 1.15）。
本包只需要既有的 1.9 语言包能力，不需要 Babel 或额外的 Python 运行代码。

## 安装

从 [Release](https://github.com/easyworld/pokeldn/releases/tag/plugin-zh-hans-v3.22.0)
下载 `community-zh-hans-3.22.0.pokeplugin`，在程序的 Plugins 页面安装。
然后在 Settings → App language 选择“简体中文”，**重启 pokeldn 后生效**。

插件 ID 为 `community-zh-hans`，可覆盖安装此前使用同一 ID 的版本。
切回 English 后也需要重启。显示语言与生成宝可梦时使用的训练家语言分别设置。

## 资源

- `strings.toml`：全部 2,132 个当前界面文案键。
- `help.toml`：全部 3,303 条按工具和参数区分的高级说明，包含红宝石、蓝宝石和绿宝石存档恢复、ROM 传输和极巨大冒险大厅场景说明。
- `messages.toml`：3,466 条模块文案，包括礼物预设、增强功能和剑盾活动。
- `templates.toml`：334 条动态消息模板，保留命名参数。
- `terms.toml`：272 条界面术语和选项词语。
- `docs/`：42 篇中文文档，包含新版绿宝石交换、神秘礼物及操作指南，以及与上游 0.61.0 同步的
  《火红／叶绿》游戏机代码（`frlg_rom.md`）、Pia 层（`pia.md`）和太晶团体战（`sv_raid.md`）三篇研究文档。

本版适配 pokeldn v0.82.0，新增异色连锁、关闭野生遭遇及模组兼容性说明，介绍桌面版列表滚动到边界后的操作，补充 Survivors 模组的玩法、操作和奖励设置说明，新增模组直接写入存档及作者变更警告，补充 Windows USB 无线网卡选择器的窄窗口说明，新增会话面板的开发板固件更新提示，更新《火红／叶绿》模组、存档、手柄自动化和主持方设置，补充《朱／紫》太晶团体战全程主持、声援和太晶珠说明。独立的 sv-raid-battle 1.0.1 插件直接提供英文工具名、简介及两条操作提示，语言包已收录译文，实际显示取决于插件是否调用翻译接口。GTS 详情中的等待原因由主程序直接显示，可能保留英文。研究文档未逐段同步底层实现细节。助手确认框中的具体操作描述由主程序直接提供，仍为英文。宝可梦文件导入时的姓名修正提示由主程序直接显示，目前仍为英文。

本包直接匹配当前上游。开发板诊断日志按上游设计保留英文，测试网络名称 `POKELDN-TEST`、
串口名、发射功率数值和协议参数保持原值。未翻译研究页面按整篇回退英文；开发板屏幕保持固件原样。已入队的模拟礼物标题及剑／盾官方卡片的部分摘要由主程序直接显示，保留原文。

宝可梦、招式、特性、性格、属性、精灵球等游戏名称由上游 PKHeX 显示语言服务提供。
本包不携带实体名称数据库，也不修改实体 ID、游戏记录、文件路径、昵称或连接码。
界面中的第三方名称、品牌、协议标识及提供者诊断可能保留原文。

资源采用根目录的扁平 TOML 表，使用上游现有的 `strings`、`messages`、`templates`、`terms`、
`help`、`documents` 和 `font_family` 清单字段。英文复数后缀参数使用字符串精度 `.0`
抑制显示，例如 `{value1:.0}`；参数名称保持一致，不会在中文句尾产生英文 `s`。

## 校验和构建

检出最新上游应用代码，在应用仓库根目录执行，路径指向本插件目录：

```bash
python scripts/check_language_pack.py /path/to/zh-hans-plugin
python scripts/pack_plugin.py /path/to/zh-hans-plugin -o community-zh-hans-3.22.0.pokeplugin
```

缺失文案、未知文案、参数差异、缺失高级说明和未知高级说明均应为 0。
未来上游新增文案或参数后，用该检查脚本定位需要补充的翻译。

本插件的测试放在 `tests/`，打包时排除。将环境变量 `POKELDN_SOURCE` 设为上游应用仓库的
绝对路径后，在本插件目录执行：

```bash
python -m pytest tests -q
```

测试会在临时数据目录中安装本包，检查格式、完整性、动态参数、文档、礼物及活动文案，
并通过 PKHeX 验证中文游戏名称。`tests/upstream_sources.json` 保存已审核的英文文案和工具帮助，
使“键未变但英文说明已变化”也能被测试发现。活动选择测试同时核对语言变化前后的工具键、
选项值和协议参数保持一致。不访问开发板，也不修改正常使用的设置。

Source: [codex/zh-hans-pack](https://github.com/easyworld/pokeldn/tree/codex/zh-hans-pack).
License: AGPL-3.0, see LICENSE.
