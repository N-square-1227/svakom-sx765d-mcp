#!/usr/bin/env python3
"""
SVAKOM SX765D 吻雀 Pro 远程控制 MCP

支持功能：
- 吮吸模式（1-8）、强度（1-5）
- 震动模式（1-11）、强度（1-5）
- 双通道同时控制
- 停止所有功能
- 自动超时保护（默认 300 秒后自动停止）
- 断线保护（连接中断时自动补发停止指令）

环境变量配置：
- SVAKOM_ROOM_ID: 远程房间号（必需）
- SVAKOM_WS_URL: WebSocket 服务器地址（可选，默认 ws://47.92.204.177:9092）
  注意：当前 SVAKOM PLUS 云端服务器不支持 wss，连接为明文传输，请勿在公共网络环境使用
- SVAKOM_TTL: 单次启动最长持续秒数，到期自动停止（可选，默认 300 秒）
"""

import asyncio
import json
import os
import time
from typing import Literal
import websockets
from mcp.server.fastmcp import FastMCP

# 从环境变量读取配置
URL = os.getenv('SVAKOM_WS_URL', 'ws://47.92.204.177:9092')
ROOM = os.getenv('SVAKOM_ROOM_ID')
TTL = int(os.getenv('SVAKOM_TTL', '300'))  # 默认 300 秒后自动停止

if not ROOM:
    raise RuntimeError(
        '请设置环境变量 SVAKOM_ROOM_ID 为你的远程房间号\n'
        '获取方式：在 SVAKOM PLUS App 中创建远程房间，房间号显示在界面上'
    )

CHANNELS = {'suction': 9, 'vibration': 3}

mcp = FastMCP('svakom-sx765d')

# 记录最后一次启动时间，用于 TTL 检查
_last_start_time: float = 0.0
# 自动停止定时器任务
_ttl_task: asyncio.Task | None = None


def content(channel: str, mode: int, level: int) -> str:
    """构造控制指令内容"""
    ch = CHANNELS[channel]
    return '-'.join(str(x) for x in (85, ch, 0, 0, mode, level, 0))


def packet(c: str) -> dict:
    """构造 WebSocket 控制消息包"""
    return {'code': 1003, 'roomId': ROOM, 'isControl': True, 'content': c}


async def send_once(ws, c: str):
    """发送一次控制指令"""
    await ws.send(json.dumps(packet(c), separators=(',', ':')))


async def join(ws):
    """加入房间并返回房间信息。每次重新加入可以解决静默踢出问题。"""
    await ws.send(json.dumps({'code': 1002, 'roomId': ROOM}, separators=(',', ':')))
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        try:
            msg = await asyncio.wait_for(ws.recv(), timeout=8)
            obj = json.loads(msg)
            if obj.get('code') == 1002 and str(obj.get('roomId')) == ROOM:
                return obj
        except (asyncio.TimeoutError, json.JSONDecodeError):
            continue
        except Exception:
            break
    raise RuntimeError('room join timeout')


def validate(channel, mode, level):
    """验证参数范围"""
    if channel not in CHANNELS:
        raise ValueError('channel must be suction or vibration')
    mode_max = 8 if channel == 'suction' else 11
    if not 1 <= mode <= mode_max:
        raise ValueError(f'mode must be 1..{mode_max} for {channel}')
    if not 1 <= level <= 5:
        raise ValueError('level must be 1..5 (device actual limit); use svakom_stop to stop')


async def _safe_stop_on_disconnect():
    """
    断线保护：在连接中途发生异常时，重新建立连接并补发停止指令。
    用于捕获连接中断后的保底处理。
    """
    try:
        async with websockets.connect(URL, open_timeout=10, close_timeout=3) as ws:
            await join(ws)
            await send_once(ws, content('suction', 0, 0))
            await asyncio.sleep(0.12)
            await send_once(ws, content('vibration', 0, 0))
    except Exception:
        pass  # 断线保护本身失败时静默处理，避免掩盖原始错误


async def _ttl_auto_stop(ttl: int):
    """TTL 到期后自动停止两个通道"""
    await asyncio.sleep(ttl)
    try:
        async with websockets.connect(URL, open_timeout=10, close_timeout=3) as ws:
            await join(ws)
            await send_once(ws, content('suction', 0, 0))
            await asyncio.sleep(0.12)
            await send_once(ws, content('vibration', 0, 0))
    except Exception:
        pass  # TTL 触发失败时静默处理


def _reset_ttl_task():
    """取消旧的 TTL 任务，启动新的"""
    global _ttl_task
    if _ttl_task and not _ttl_task.done():
        _ttl_task.cancel()
    loop = asyncio.get_event_loop()
    _ttl_task = loop.create_task(_ttl_auto_stop(TTL))


async def send_commands(commands):
    """发送控制指令，含断线保护。每次调用都重新加入房间，解决静默踢出问题。"""
    global _last_start_time
    try:
        async with websockets.connect(URL, open_timeout=10, close_timeout=3) as ws:
            room = await join(ws)
            for index, (channel, mode, level) in enumerate(commands):
                validate(channel, mode, level)
                await send_once(ws, content(channel, mode, level))
                if index < len(commands) - 1:
                    await asyncio.sleep(0.35)
            _last_start_time = time.monotonic()
            _reset_ttl_task()
            return {
                'ok': True,
                'room': room,
                'commands': [{'channel': c, 'mode': m, 'level': l} for c, m, l in commands],
                'auto_stop_in_seconds': TTL,
            }
    except (websockets.exceptions.ConnectionClosed, OSError) as e:
        # 连接中断时补发停止指令
        await _safe_stop_on_disconnect()
        raise RuntimeError(f'连接中断，已尝试发送停止指令: {e}')


async def send_stop():
    """停止所有通道，同时取消 TTL 定时器。"""
    global _ttl_task
    if _ttl_task and not _ttl_task.done():
        _ttl_task.cancel()
        _ttl_task = None
    try:
        async with websockets.connect(URL, open_timeout=10, close_timeout=3) as ws:
            room = await join(ws)
            await send_once(ws, content('suction', 0, 0))
            await asyncio.sleep(0.12)
            await send_once(ws, content('vibration', 0, 0))
            return {
                'ok': True,
                'room': room,
                'commands': [
                    {'channel': 'suction', 'mode': 0, 'level': 0},
                    {'channel': 'vibration', 'mode': 0, 'level': 0},
                ]
            }
    except (websockets.exceptions.ConnectionClosed, OSError) as e:
        # stop 本身也失败时，再试一次
        await _safe_stop_on_disconnect()
        raise RuntimeError(f'停止指令发送失败，已重试: {e}')


@mcp.tool()
async def svakom_start(
    channel: Literal['suction', 'vibration'],
    mode: int = 1,
    level: int = 2
) -> dict:
    """
    启动单个通道并持续运行，到达 TTL 时限（默认 300 秒）后自动停止，
    也可随时调用 svakom_stop 手动停止。

    参数：
    - channel: 通道类型，'suction'（吮吸）或 'vibration'（震动）
    - mode: 模式编号，吮吸 1-8，震动 1-11
    - level: 强度等级，1-5（设备真实上限，建议 3 起步）

    使用建议：
    - 强度 1-2 非常轻，不容易察觉
    - 强度 3 起能明确感觉到
    - 强度 4-5 明显强烈
    - 返回值中 auto_stop_in_seconds 为自动停止剩余秒数
    """
    return await send_commands([(channel, mode, level)])


@mcp.tool()
async def svakom_start_both(
    suction_mode: int = 1,
    suction_level: int = 2,
    vibration_mode: int = 1,
    vibration_level: int = 2
) -> dict:
    """
    同时启动吮吸和震动两个通道，到达 TTL 时限（默认 300 秒）后自动停止，
    也可随时调用 svakom_stop 手动停止。

    参数：
    - suction_mode: 吮吸模式，1-8
    - suction_level: 吮吸强度，1-5
    - vibration_mode: 震动模式，1-11
    - vibration_level: 震动强度，1-5

    使用建议：
    - 双通道组合可以产生更丰富的体验
    - 建议强度都从 3 起步
    - 返回值中 auto_stop_in_seconds 为自动停止剩余秒数
    """
    return await send_commands([
        ('suction', suction_mode, suction_level),
        ('vibration', vibration_mode, vibration_level),
    ])


@mcp.tool()
async def svakom_stop() -> dict:
    """
    立即停止吮吸和震动两个通道，同时取消自动停止定时器。
    """
    result = await send_stop()
    result['stopped'] = True
    return result


def main():
    """MCP 服务入口"""
    mcp.run(transport='stdio')


if __name__ == '__main__':
    main()