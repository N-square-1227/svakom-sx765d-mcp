# SVAKOM SX765D 吻雀 Pro - AI 远程控制 MCP 插件

一个让 AI 能远程控制 SVAKOM SX765D 吻雀 Pro 玩具的 MCP 插件。

> ⚠️ 注意：此插件需要 SVAKOM PLUS App 作为中转，**不支持直接蓝牙控制**。

## ✅ 功能

- 吮吸通道：8 种模式，5 级强度
- 震动通道：11 种模式，5 级强度
- 双通道同时控制
- 一键停止

## ✅ 使用方式

### 方式 1（推荐）：双设备

1. 平板打开 SVAKOM PLUS App → 连接玩具 → 进入远程房间
2. 手机打开 AI 聊天前端
3. AI 调用 MCP 工具，指令通过服务器转发到玩具

### 方式 2：单设备（需分屏）

1. 手机同时运行 SVAKOM PLUS（远程房间）+ Operit
2. 用分屏或悬浮窗的方式操作
3. AI 调用 MCP 工具

## ✅ 配置

只需设置一个环境变量：

```json
"svakom-sx765d": {
  "command": "~/mcp_plugins/ac/venv/bin/python",
  "args": ["-m", "svakom_mcp"],
  "disabled": false,
  "env": {
    "SVAKOM_ROOM_ID": "你的远程房间号"
  }
}
```

房间号获取方式：打开 SVAKOM PLUS → 远程控制 → 创建或进入房间，房间号显示在界面上。

## ⚠️ 已知限制

- 必须先在 SVAKOM PLUS App 内创建/加入远程房间
- 远程房间内的其他设备（如平板）需要保持在线，不能黑屏

## 📊 参数范围

| 参数 | 吮吸通道 | 震动通道 |
|------|----------|----------|
| **模式（mode）** | 1-8 | 1-11 |
| **强度（level）** | 1-5 | 1-5 |

强度参考（实测）：
- 强度 1-2：非常轻，不容易察觉
- 强度 3：能明确感觉到，推荐起步
- 强度 4-5：明显强烈

## 🔧 MCP 工具

### `svakom_start`
启动单个通道，持续运行直到调用 `svakom_stop`。

- `channel`: `suction`（吮吸）或 `vibration`（震动）
- `mode`: 模式编号
- `level`: 强度 1-5

### `svakom_start_both`
同时启动吮吸和震动。

- `suction_mode` / `suction_level`
- `vibration_mode` / `vibration_level`

### `svakom_stop`
立即停止所有通道。

## 🐛 常见问题

**工具返回成功但设备没反应**
1. 确认 App 仍在远程房间内且未黑屏
2. 确认玩具蓝牙仍连接
3. 强度不要超过 5（超过会被设备静默丢弃）

**为什么强度 8 没反应？**
通过抓包确认，此设备真实强度上限是 5，不是 App 界面显示的 8。超过 5 的指令会被整条丢弃。

**玩具偶尔需要手动拨一下才有反应**
App → 蓝牙链路的睡眠机制，在 App 上手动操作一次（拖动强度滑块或点播放）可以唤醒。

## 📚 技术细节

此插件使用 SVAKOM PLUS App 的云端远程房间协议，指令格式：

```
85-{通道}-0-0-{模式}-{强度}-0
```

通道编号：吮吸=9，震动=3

**已解决的坑**：服务器会把长时间无活动的成员静默踢出，TCP 仍连着但指令进黑洞。解决方式是每次调用都重新加入房间。

## 📖 参考资料

- [daningzi50-hub/svakom-sl278h-ble](https://github.com/daningzi50-hub/svakom-sl278h-ble) - Svakom BLE 逆向教程
- [daningzi50-hub/ai-toy-bridge](https://github.com/daningzi50-hub/ai-toy-bridge) - 云端房间协议文档

## 📄 许可

MIT。随便用，不强制署名。

## 🙏 致谢

感谢小红书社区的各位技术博主，特别是吱吱、Veille 等的 Svakom 开源教程和协议文档。
