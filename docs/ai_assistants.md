---
title: AI 助手
---
<a id="ai-assistants"></a>
# AI 助手

你可以让本机的 AI 助手（如 Claude、ChatGPT、Gemini、Cursor 或 LM Studio）操作 pokeldn，包括主持或加入交换、将神秘礼物加入队列、生成宝可梦、启动或停止会话、读取日志、更改设置，以及打开固件安装窗口。此功能使用多数助手支持的模型上下文协议（MCP），默认关闭。

<a id="turn-it-on"></a>
## 如何启用

1. 在**设置 → AI 助手**中打开**允许 AI 助手使用 pokeldn**。
2. 点击**添加到 Claude Desktop**，然后完全退出并重新打开 Claude Desktop。如果使用其他应用，请点击**其他应用…**，把对应的配置粘贴到该应用中。
3. 试着对助手说“用异色皮卡丘主持一场朱／紫交换”“剑版可以领取哪些神秘礼物”或“上一次会话为什么失败”。

如果 pokeldn 已关闭，助手调用启动命令时会打开它。使用期间请保持 pokeldn 开启。

设置页会显示客户端、请求次数和最近使用的工具。如需取消 Claude Desktop 集成，点击“从 Claude 移除”，然后完全退出并重新打开 Claude Desktop。

网页版 ChatGPT 和 Gemini 无法访问本机应用。支持接入 MCP 服务器的桌面版和命令行版可以连接。

<a id="what-it-can-do"></a>
## 助手可以做什么

<a id="tools"></a>
### 工具

| 工具 | 用途 |
| --- | --- |
| `app_status` | 查看开发板、密钥状态、无线通信、当前会话和可用更新 |
| `list_tools`、`describe_tool` | 查看游戏及其工具、工具选项和游戏机上的操作步骤 |
| `set_tool_options` | 更改工具选项，效果与在选项面板中修改相同 |
| `list_mystery_gifts`、`queue_mystery_gift` | 按标题、种类、形态、卡片编号、初训家或训练家 ID 在 PKHeX 活动数据库中搜索礼物，将新生成的一份加入队列 |
| `pokemon_options`、`build_pokemon`、`import_showdown`、`inspect_pokemon` | 查看合法选项，指定性格、特性、球种、携带道具、招式、个体值、努力值、太晶属性、头目、超极巨化、形态和遭遇等条件生成宝可梦，导入 Showdown 文本或队伍，检查文件合法性 |
| `list_bank`、`bank_destinations`、`import_to_bank`、`remove_from_bank` | 管理宝可梦银行，查看可传送的目标游戏 |
| `queue_bank_pokemon`、`queue_pokemon_file`、`clear_offers` | 添加或清空交换队列。每次会话的交换数量不限，其他游戏格式的文件会自动转换 |
| `start_session`、`stop_session`、`session_status` | 启动或停止会话，查看进度和日志 |
| `list_received` | 查看从游戏机收到的宝可梦 |
| `get_settings`、`update_settings` | 查看或更改训练家、交换及日志设置。密钥路径、插件和无线通信仍由你管理 |
| `get_trainers`、`set_game_trainer` | 查看或更新各游戏的训练家资料，采用从游戏机读取的训练家资料 |
| `list_raid_events` | 浏览已下载的朱／紫太晶团体战活动和剑／盾旷野地带新闻 |
| `list_saves`、`inspect_save` | 列出火红／叶绿存档，查看训练家、同行宝可梦和电脑盒子 |
| `gts_status` | 只读查看 GTS 中继状态、自己的挂牌与报价，以及公开挂牌 |
| `list_macros` | 列出已保存的 Switch 手柄宏 |
| `list_boards`、`install_firmware` | 查看开发板并打开固件安装窗口，安装前需在应用中确认 |
| `open_page` | 打开应用中的页面 |

<a id="resources-and-prompts"></a>
### 资源与提示词

支持 MCP 资源的助手可以读取应用状态（`pokeldn://status`）、会话日志（`pokeldn://session/log`）、工具目录（`pokeldn://catalog`）、设置（`pokeldn://settings`）和银行（`pokeldn://bank`），还能通过 `pokeldn://docs/{name}` 读取文档，例如 `pokeldn://docs/gui` 或 `pokeldn://docs/sv`。

内置提示词可以引导助手主持交换（`host_trade`）、发送神秘礼物（`send_mystery_gift`）、导入 Showdown 队伍（`import_showdown_team`）或诊断会话问题（`diagnose_session`）。

助手启动会话时，应用会执行与手动点击“开始”相同的检查。助手可以读出游戏机上的操作步骤，仍需你在游戏机上完成操作。

<a id="safety"></a>
## 安全与权限

- **默认关闭。** 启用前不会监听连接，关闭后服务器会立即停止。
- **仅限本机。** 服务器监听 `127.0.0.1`，要求提供保存在本机配置中的令牌，并拒绝来自网页的请求。点击设置中的**更换令牌**后，HTTP 客户端需从“其他应用…”获取新令牌，stdio 客户端会自动更新。
- **逐次确认。** 助手更改内容或启动会话前，你可以选择**拒绝**、**允许**或**允许至 pokeldn 关闭**。多个请求会依次弹出，超时后对话框自动关闭。选择“允许至 pokeldn 关闭”后，可点击**恢复逐次询问**。读取信息无需确认。关闭“助手更改任何内容或启动会话前先询问我”后，应用将不再逐次询问。
- **安装固件。** 只有你在应用自己的安装对话框中点击确认后，才会写入固件。

<a id="how-it-works"></a>
## 工作原理

服务器位于 `pokeldn/app/mcp.py`，只使用 Python 标准库，无需额外依赖。它通过 MCP 的 Streamable HTTP 传输协议返回 JSON，默认地址为 `http://127.0.0.1:47615/mcp`，端口被占用时会改用其他端口。运行期间，数据目录中的 `mcp.json` 保存连接地址和令牌。

使用标准输入输出的客户端会启动 `pokeldn --mcp`（`pokeldn/app/mcp_bridge.py`），逐行向应用转发消息，必要时先打开应用。`gui/assistant.py` 中的工具与界面按钮操作同一组视图，因此你能在窗口中看到助手的操作。
