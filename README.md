# SVAKOM SX765D 吻雀 Pro - Operit MCP 插件

一个简单易用的 Operit MCP 插件，让 AI 能够远程控制 SVAKOM SX765D 吻雀 Pro 玩具设备。支持吮吸、震动、双通道同时控制。

## 🎯 功能特性

- ✅ **吮吸通道**：8 种模式，5 级强度
- ✅ **震动通道**：11 种模式，5 级强度  
- ✅ **双通道**：同时控制吮吸和震动
- ✅ **停止**：一键停止所有功能
- ✅ **傻瓜式配置**：只需要设置一个房间号

## 📋 前置条件

1. **SVAKOM PLUS App**
   - 手机或平板上已安装 SVAKOM PLUS
   - 玩具已连接蓝牙
   - 创建一个远程房间（获取房间号）

2. **Operit 和 AI**
   - Operit 应用已安装
   - MCP 插件市场可用

## 🚀 快速开始

### 方法 1：从 Operit 市场一键安装（最简单）

1. 打开 Operit → 插件市场
2. 搜索"svakom"或"吻雀"
3. 找到「SVAKOM SX765D 吻雀 Pro」
4. 点击「安装」
5. 等待安装完成

### 方法 2：手动安装（如果市场里还没有）

1. **下载插件包**
   - 从 GitHub 下载 `svakom-sx765d-mcp.zip`

2. **解压到指定目录**
   ```bash
   # Android 设备（用文件管理器）
   /sdcard/Download/Operit/mcp_plugins/svakom-sx765d-mcp/
   
   # 或者通过终端
   unzip svakom-sx765d-mcp.zip -d /sdcard/Download/Operit/mcp_plugins/
   ```

3. **设置环境变量（配置房间号）**
   
   在 Operit 中找到 MCP 插件配置，编辑 `mcp_config.json`：
   ```json
   "svakom-sx765d": {
     "command": "~/mcp_plugins/ac/venv/bin/python",
     "args": ["-m", "svakom_mcp"],
     "disabled": false,
     "env": {
       "SVAKOM_ROOM_ID": "你的房间号"
     }
   }
   ```

4. **重载 MCP**
   - Operit → 设置 → MCP 管理 → 重载

## 🔑 获取房间号

### 在 SVAKOM PLUS App 中

1. 打开 SVAKOM PLUS
2. 点击左上角用户头像
3. 选择「远程房间」
4. 创建一个新房间或进入已有房间
5. **房间号会显示在房间界面上**（通常在标题栏或底部）

## 💬 使用示例

### 单通道控制

```
你：让我的吻雀用吮吸模式 1，强度 3
AI 会调用：svakom_start(channel="suction", mode=1, level=3)
结果：设备开始吮吸，强度为 3
```

### 双通道组合

```
你：同时开启吮吸和震动，各来最强档
AI 会调用：svakom_start_both(
  suction_mode=8, suction_level=5,
  vibration_mode=11, vibration_level=5
)
结果：双通道全速运行
```

### 停止

```
你：停止
AI 会调用：svakom_stop()
结果：所有功能立即停止
```

## 📊 参数范围

| 参数 | 吮吸通道 | 震动通道 |
|------|----------|----------|
| **模式（mode）** | 1-8 | 1-11 |
| **强度（level）** | 1-5 | 1-5 |

**强度参考**（实测）
- 强度 1-2：非常轻，不容易察觉，适合前戏
- 强度 3：能明确感觉到，推荐作为默认
- 强度 4-5：明显强烈，适合高潮段

## ⚙️ 环境变量配置

| 变量名 | 必需 | 默认值 | 说明 |
|---------|------|--------|------|
| `SVAKOM_ROOM_ID` | ✅ 是 | 无 | 你在 SVAKOM PLUS 中创建的远程房间号 |
| `SVAKOM_WS_URL` | ❌ 否 | `ws://47.92.204.177:9092` | WebSocket 服务器地址（通常不需要改） |

## 🔧 MCP 工具说明

### `svakom_start`
启动单个通道并持续运行，直到调用 `svakom_stop`。

**参数**：
- `channel`: 'suction' 或 'vibration'
- `mode`: 模式编号
- `level`: 强度 1-5

**返回**：
```json
{
  "ok": true,
  "room": {"roomId": "248570759", "num": 2, ...},
  "commands": [{"channel": "suction", "mode": 1, "level": 3}]
}
```

### `svakom_start_both`
同时启动吮吸和震动两个通道。

**参数**：
- `suction_mode`: 1-8
- `suction_level`: 1-5
- `vibration_mode`: 1-11
- `vibration_level`: 1-5

### `svakom_stop`
立即停止所有通道。

**参数**：无

## 🐛 常见问题

### Q: 安装后 Operit 看不到这个插件
**A**: 检查以下几点：
1. 插件目录是否正确：`/sdcard/Download/Operit/mcp_plugins/svakom-sx765d-mcp/`
2. 环境变量是否设置了 `SVAKOM_ROOM_ID`
3. 尝试重启 Operit 或重载 MCP

### Q: 工具返回成功但设备没反应
**A**: 可能的原因：
1. **平板 App 是否还在房间内？** 查看 App 界面上是否显示"已连接"
2. **蓝牙是否还连接？** App 和玩具之间的蓝牙连接可能断开，重新连接即可
3. **强度是否超过 5？** 设备真实上限是 5，超过会被忽略

### Q: 为什么强度设到 8 没反应？
**A**: 通过抓包发现，这款设备的真实强度上限是 1-5，不是 8。超过 5 的指令会被整条丢弃。

### Q: 玩具有时候需要手动拖动滑块才有反应
**A**: 这是 App → 蓝牙链路的睡眠机制，不是 MCP 的问题。在 App 上手动操作一次（拖动强度滑块或点播放按钮），可以把链路唤醒。

## 📚 技术细节

### 协议

此插件使用 SVAKOM PLUS App 的**云端远程房间协议**：

**控制指令格式**：
```
85-{通道}-0-0-{模式}-{强度}-0
```

其中：
- 通道：吮吸=9，震动=3
- 模式：见参数范围表
- 强度：1-5

**已知问题（已修复）**：
- 房间会把长时间无活动的成员"静默踢出"，但 TCP 还连着，导致指令进黑洞
- **解决方案**：每次调用 MCP 工具时都重新加入房间

## 📖 参考资料

- [daningzi50-hub/svakom-sl278h-ble](https://github.com/daningzi50-hub/svakom-sl278h-ble) - Svakom BLE 逆向教程
- [daningzi50-hub/ai-toy-bridge](https://github.com/daningzi50-hub/ai-toy-bridge) - 云端房间协议文档

## 📄 许可

MIT。随便用，不强制署名。

## 🙏 致谢

感谢小红书社区的各位技术博主，特别是吱吱、Veille 等的 Svakom 开源教程和协议文档。