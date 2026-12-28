---
title: Archipelago 多世界
---
<a id="firered--leafgreen-archipelago-multiworld"></a>
# 《火红／叶绿》Archipelago 多世界

pokeldn 通过 RFU/LDN 本地无线通信，把运行《火红／叶绿》的 Switch 连接到 Archipelago MultiServer。支持 12 个地区版本。在神秘礼物中安装的常驻模组负责在地图上运行 RFU 客户端。bin/frlg_ap_host.py 同时充当无线主机（PKAP）和 WebSocket 客户端。

<a id="components"></a>
## 组件

- 常驻模组：examples/mods/archipelago/mod.c 编译为 pokeldn/frlg/data/mods/archipelago.pokemod，占用 3 个 ROM 块，提供 13 个选项。搜索 PKAP，同步 120 个检查点，接收道具、治疗、陷阱和联动倒下事件，支持便利功能与种子随机化。
- 目录和协议：pokeldn/frlg/archipelago 下的 catalog.py 和 protocol.py 定义 120 个地点、63 个物品（BASE_ID = 0x46520000）和 14 字节的 UNI 帧格式。
- ws_client.py 提供后台 asyncio 客户端和进程内模拟服务器 MockAPServer。bridge.py、tracker.py 和 bin/frlg_ap_host.py 将 HostSession 接到 WebSocket 客户端，可通过终端交互，或用 --web-port 启用 HTTP 实时追踪器。
- web/ 中的 art.js 提供城镇地图、训练家卡片、背包和无线通信页面的像素图，按整数倍缩放。scripts/gen_tracker_font.py 生成 pixel.woff2。
- apworld/ 下的 pokeldn_frlg.apworld 是独立的世界包，游戏名为 Pokemon FRLG (pokeldn)。

<a id="console-memory-map"></a>
## 游戏机内存布局

- 持久状态位于 SaveBlock2 + 0xE00，占用 48 字节，使用 12 个版本中闲置的 filler_B20 区域。保存 PAP1（0x31504150）、seed_hash、recv_idx、death_seq、my_death_seq、item_checks、hidden_checks、goal_sent 和 256 位的 checked[32] 标记。
- EWRAM 末端 0x0203FC80 至 0x0203FCFF 存放主机 UNI 接收缓冲区 rx（70 字节）、子机发送缓冲区 tx（14 字节）和通知标签 label、label_mask（30 字节）。

<a id="rfu-link--wire-protocol"></a>
## RFU 连接与通信协议

模组使用卡带的 rfu_LMAN 协议栈，调用 swi 0x40 为适配器供电。TYPE_UNI 为 0x10，MSC 回调调用 rfu_LMAN_REQ_sendData，槽位 0 使用 rfu_UNI_readySendData(0)。在 RFU_CONNECT 阶段、CHILD_NI 结束前设置接收缓冲区，避免首帧引发 ERR_RECV_BUFF_OVER（0x701）。主机使用 RFULeader(skip_parent_ni=True)。

每帧含两个 14 字节槽位，子机 UNI 的标识为 0xA901，主机第 0 行为 0xA902。

| 方向 | 命令 | 名称 | 载荷 |
|---|---|---|---|
| 子机 → 主机 | `0x01` | `C_HELLO` | `seed_hash(u32)`, `recv_idx(u16)`, `flags(u8)`, `death_seq(u8)` |
| 子机 → 主机 | `0x02` | `C_CHECK_PAGE` | `page(u8: 0..3)`, 8 字节（64 位）切片，来源为 `checked[32]` |
| 子机 → 主机 | `0x03` | `C_ACK_ITEM` | `recv_idx(u16)` （使用道具后） |
| 子机 → 主机 | `0x04` | `C_DEATH` | `my_death_seq(u8)` （全队倒下时） |
| 子机 → 主机 | `0x05` | `C_GOAL` | 达成目标 |
| 子机 → 主机 | `0x06` | `C_TELEMETRY` | `map_section(u8)`, `party_count(u8)`, `badges_mask(u8)`, `dex_caught(u8)`, `money(u32)`, `toast_seq(u8)` |
| 主机 → 子机 | `0x00` | `H_STATUS` | `flags(u8)` (第 0 位表示 AP 在线，第 1 至 2 位表示目标模式，第 3 位表示已达成目标), `total_recv(u16)`, `total_checked(u16)`, `death_seq(u8)`, `seed_hash_lo(u16)` |
| 主机 → 子机 | `0x01` | `H_GIVE_ITEM` | `wire_kind(u8)`, `index(u16)`, `pad(u8)`, `wire_id(u16)`, `wire_param(u16)` |
| 主机 → 子机 | `0x02` | `H_ITEM_TEXT` | `chunk(u8: 0..2)`, 《火红／叶绿》字符表编码的标签，每段 10 字节，共 30 字节 |
| 主机 → 子机 | `0x03` | `H_DEATH_LINK` | `death_seq(u8)` |
| 主机 → 子机 | `0x04` | `H_TOAST` | `toast_seq(u8)` 在游戏内显示 30 字节的 `H_ITEM_TEXT` 通知标签 |

主机循环发送当前 console_recv_idx 的三段标签和 H_GIVE_ITEM。游戏机应用物品后将 ApSave.recv_idx 加一，通过 C_ACK_ITEM 或 C_HELLO 报告新序号，重复发送不会重复发放。

<a id="locations-items-and-goals"></a>
## 地点、物品和目标

- 地点编号为 0x46520000 加位号。120 个检查点包括徽章（0–7）、剧情（8–15）、图鉴捕获数（16–20、112–114）、固定首领或传说宝可梦（21–26）、秘传学习器角色（27–31）、地面道具球（32–63）、重要角色赠礼（64–73）、道馆馆主赠送的招式学习器（74–81）、关都额外角色或固定事件（82–95）、隐藏道具（96–111）、七之岛及通关后事件（115–119）。事件标记见 pokefirered/include/constants/flags.h。
- 物品类型依次为背包道具、徽章、金钱、宝可梦、陷阱、关键标记和全队治疗（编号 1 至 7）。陷阱包括中毒、麻痹、火箭队征税、灼伤、睡眠和冰冻。关键标记包括跑步鞋、全国图鉴、神秘船票和极光船票。
- 四种目标：0 成为冠军（名人堂 0x82C），1 集齐八枚徽章（0x820–0x827），2 捕获 50 种宝可梦，3 击败超梦（0x2BC）。

<a id="usage"></a>
## 使用方法

先备份存档。通过“神秘礼物 → 神奇卡片 → 朋友”安装模组。以下示例在源码目录下运行，使用类 Unix 终端语法。

```bash
# 实体 Switch 通过 ESP32 连接:
POKELDN_RADIO=esp32:auto ./.venv/bin/python -u bin/frlg_mg_host.py \
    --live --keys prod.keys --mod pokeldn/frlg/data/mods/archipelago.pokemod

# 已打补丁的 Switch 模拟器通过局域网连接:
./.venv/bin/python -u bin/frlg_mg_host.py --over-ip auto --mod pokeldn/frlg/data/mods/archipelago.pokemod
```

运行 Archipelago 桥接程序：

```bash
# 本地模拟器、内置 MockAPServer 和实时网页追踪器:
./.venv/bin/python -u bin/frlg_ap_host.py --over-ip auto --mock-server --web-port 8765

# 实体 Switch 与 Archipelago 服务器:
POKELDN_RADIO=esp32:auto ./.venv/bin/python -u bin/frlg_ap_host.py \
    --live --keys prod.keys --server archipelago.gg:38281 --slot Red
```

生成玩家 YAML 配置或 `.apworld` 文件：

```bash
./.venv/bin/python bin/frlg_ap_host.py --write-yaml Red.yaml --slot Red --goal champion
./.venv/bin/python bin/frlg_ap_host.py --build-apworld pokeldn_frlg.apworld
```

桥接程序运行时可输入 `/status`、`/goal`、`/items`、`/checks`、`/missing`、`/give <item>`、`/toast <msg>`、`/death [cause]`、`/help`，也可发送 Archipelago 聊天消息或 `!hint <item>`。
