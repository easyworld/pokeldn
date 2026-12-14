---
title: 硬件与设置
---
<a id="hardware-and-setup"></a>
# 硬件与设置

ESP32 开发板通过 USB 串口连接电脑，运行 `firmware/esp32` 固件。LDN、Pia 和各款游戏的通信逻辑都在电脑上用 Python 运行，无需 root 权限或 Wi-Fi 驱动程序。各款游戏都可以通过开发板交换宝可梦。Linux 也保留了直接使用支持 AP 模式的无线网卡的旧方式。

对于带屏幕的开发板，停止会话后再启动，屏幕会再次显示待交换的宝可梦。每次连接时，开发板收到握手命令（`HELLO`）都会重置画面。主程序现在只握手一次，从回复中读取固件版本，再发送连接前已准备好的显示指令。这样，即使宝可梦数据和图像已缓存，也不会因加载过快而丢失画面。在《剑／盾》《传说 Z-A》和《晶灿钻石／明亮珍珠》中主持交换时，如果待交换的宝可梦已确定，开发板屏幕会在会话开始时显示它，无需等待游戏机加入。“交换后送回”模式也支持此预览。会话结束后，应用“会话”面板中的开发板屏幕预览会回到就绪画面。

<a id="pages"></a>
## 相关页面

- [ESP32 无线收发设备](hardware_esp32.md)：开发板、固件、串口协议和测量。
- [Switch 密钥](hardware_switch_keys.md)：安全安装 `prod.keys`。
- [适配器](hardware_adapters.md)：Windows USB 无线网卡的 ldnd 设置，以及 Linux Wi-Fi 网卡配置与故障排查。
- [手柄开发板](hardware_pad.md)：通过蓝牙 LE 控制的 ESP32-S3 有线手柄，或通过 USB 串口控制、与 Switch 配对为 Pro 手柄的经典 ESP32。
- [Raspberry Pi 主机](hardware_raspberry_pi.md)：Linux 部署和受监督的神秘礼物运行程序。