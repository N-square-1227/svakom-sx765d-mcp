#!/usr/bin/env python3
"""
SVAKOM SX765D 吻雀 Pro 远程控制 MCP

支持功能：
- 吮吸模式（1-8）、强度（1-5）
- 震动模式（1-11）、强度（1-5）
- 双通道同时控制
- 停止所有功能

环境变量配置：
- SVAKOM_ROOM_ID: 远程房间号（必需）
- SVAKOM_WS_URL: WebSocket 服务器地址（可选，默认 ws://47.92.204.177:9092）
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

if not ROOM:
    raise RuntimeError(
        '请设置环境变量 SVAKOM_ROOM_ID 为你的远程房间号\n'
        '获取方式：在 SVAKOM PLUS App 中创建远程房间，房间号显示在界面上'
    )

CHANNELS = {'suction': 9, 'vibration': 3}

mcp = FastMCP('svakom-sx765d')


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


async def send_commands(commands):
    """发送控制指令。每次调用都重新加入房间，解决静默踢出问题。"""
    async with websockets.connect(URL, open_timeout=10, close_timeout=3) as ws:
        room = await join(ws)
        for index, (channel, mode, level) in enumerate(commands):
            validate(channel, mode, level)
            await send_once(ws, content(channel, mode, level))
            # 给房间转发留出时间，分别传递每个通道状态
            if index < len(commands) - 1:
                await asyncio.sleep(0.35)
        return {
            'ok': True,
            'room': room,
            'commands': [{'channel': c, 'mode': m, 'level': l} for c, m, l in commands]
        }


async def send_stop():
    """停止所有通道。每次调用都重新加入房间，解决静默踢出问题。"""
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


@mcp.tool()
async def svakom_start(
    channel: Literal['suction', 'vibration'],
    mode: int = 1,
    level: int = 2
) -> dict:
    """
    启动单个通道并持续运行，直到调用 svakom_stop 停止。
    
    参数：
    - channel: 通道类型，'suction'（吮吸）或 'vibration'（震动）
    - mode: 模式编号，吮吸 1-8，震动 1-11
    - level: 强度等级，1-5（设备真实上限，建议 3 起步）
    
    使用建议：
    - 强度 1-2 非常轻，不容易察觉
    - 强度 3 起能明确感觉到
    - 强度 4-5 明显强烈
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
    同时启动吮吸和震动两个通道，持续运行直到调用 svakom_stop 停止。
    
    参数：
    - suction_mode: 吮吸模式，1-8
    - suction_level: 吮吸强度，1-5
    - vibration_mode: 震动模式，1-11
    - vibration_level: 震动强度，1-5
    
    使用建议：
    - 双通道组合可以产生更丰富的体验
    - 建议强度都从 3 起步
    """
    return await send_commands([
        ('suction', suction_mode, suction_level),
        ('vibration', vibration_mode, vibration_level),
    ])


@mcp.tool()
async def svakom_stop() -> dict:
    """
    立即停止吮吸和震动两个通道。
    """
    result = await send_stop()
    result['stopped'] = True
    return result


def main():
    """MCP 服务入口"""
    mcp.run(transport='stdio')


if __name__ == '__main__':
    main()
