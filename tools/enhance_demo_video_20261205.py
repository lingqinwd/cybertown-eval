"""Create the 2026-12-05 annotated deployment demonstration video.

The source recording is kept unchanged.  This script adds restrained overlays
that explain the role of the three visible pages while preserving the original
screen capture and audio.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "结课报告" / "赛博小镇.mp4"
OUTPUT = ROOT / "cybertown-eval" / "docs" / "video" / "赛博小镇_部署与运行演示_最终版_20261205.mp4"
FONT_BOLD = Path(r"C:\Windows\Fonts\msyhbd.ttc")
FONT_REGULAR = Path(r"C:\Windows\Fonts\msyh.ttc")


def escape_drawtext(text: str) -> str:
    """Escape characters that have meaning inside an FFmpeg drawtext value."""
    return text.replace("\\", r"\\\\").replace(":", r"\:").replace("'", r"\'")


def ffmpeg_filter() -> str:
    # FFmpeg filter expressions treat the Windows drive colon as a separator.
    # Escaping it keeps the font path intact inside drawtext.
    bold = FONT_BOLD.as_posix().replace(":", r"\:")
    regular = FONT_REGULAR.as_posix().replace(":", r"\:")
    parts = [
        "drawbox=x=0:y=0:w=iw:h=150:color=0x0B1220@0.84:t=fill",
        (
            "drawtext="
            f"fontfile='{bold}':text='赛博小镇｜AUP 远程部署与本地 Godot 联调':"
            "fontcolor=white:fontsize=38:x=60:y=34"
        ),
        (
            "drawtext="
            f"fontfile='{regular}':text='浏览器部署  →  PowerShell 代理  →  Godot 游戏联调':"
            "fontcolor=0xC8D5E7:fontsize=24:x=60:y=92"
        ),
        "drawbox=enable='between(t,0,5)':x=200:y=350:w=1520:h=320:color=0x07101D@0.88:t=fill",
        (
            "drawtext=enable='between(t,0,5)':"
            f"fontfile='{bold}':text='三端联调演示':fontcolor=white:fontsize=58:x=650:y=420"
        ),
        (
            "drawtext=enable='between(t,0,5)':"
            f"fontfile='{regular}':text='从远程部署到本地真实对话，完整展示可运行链路':"
            "fontcolor=0xD7E5F5:fontsize=30:x=470:y=520"
        ),
        "drawbox=x=0:y=1018:w=iw:h=62:color=0x0B1220@0.86:t=fill",
        (
            "drawtext=enable='between(t,0,145)':"
            f"fontfile='{regular}':text='① AUP 浏览器｜配置 ROCm、Qwen、MiniLM、Qdrant 与 FastAPI':"
            "fontcolor=white:fontsize=25:x=55:y=1035"
        ),
        (
            "drawtext=enable='between(t,145,158)':"
            f"fontfile='{regular}':text='② Windows PowerShell｜启动 18000 本地代理并验证接口':"
            "fontcolor=white:fontsize=25:x=55:y=1035"
        ),
        (
            "drawtext=enable='gte(t,158)':"
            f"fontfile='{regular}':text='③ Godot 游戏｜进入街区、发送真实消息、显示 NPC 回复':"
            "fontcolor=white:fontsize=25:x=55:y=1035"
        ),
        "drawbox=enable='gte(t,170)':x=1430:y=33:w=430:h=55:color=0x147D92@0.92:t=fill",
        (
            "drawtext=enable='gte(t,170)':"
            f"fontfile='{bold}':text='联调完成 · AUP → Proxy → Godot':"
            "fontcolor=white:fontsize=21:x=1453:y=49"
        ),
    ]

    # The recording is a continuous screen capture.  These short, time-bounded
    # cards make each operation legible without hiding the terminal or game
    # content.  Each card states the visible action and the check it supports.
    stages = [
        (0, 10, "AUP · 环境核验", "检查 Python、ROCm、PyTorch 与 GPU 可用"),
        (10, 25, "AUP · 模型准备", "确认本地缓存路径并启动下载与校验"),
        (25, 100, "AUP · 模型缓存", "校验 Qwen2.5-1.5B 与 MiniLM 文件完整"),
        (100, 120, "AUP · 后端探针", "准备真实 POST 对话并观察响应字段"),
        (120, 135, "AUP · Qdrant 准备", "启动隔离向量库并检查集合可用"),
        (135, 145, "AUP · 后端验收", "确认健康检查、200 状态与 trace_id"),
        (145, 150, "PowerShell · 代理配置", "设置 AUP 目标、Cookie、端口与超时"),
        (150, 153, "PowerShell · 代理启动", "监听 127.0.0.1:18000 转发请求"),
        (153, 156, "PowerShell · 接口验证", "请求 runtime/config 并核对返回 200"),
        (156, 159, "Godot · 项目启动", "打开游戏目录并连接本地代理入口"),
        (159, 166, "Godot · 真实对话", "进入街区发送消息并等待 NPC 回复"),
        (166, 172, "Godot · 场景切换", "切换街区观察角色、道具与交互提示"),
        (172, 178.69, "Godot · 联调验收", "展示最终画面并确认 AUP 到客户端链路"),
    ]
    for start, end, title, detail in stages:
        enable = f"between(t,{start},{end})"
        parts.extend([
            f"drawbox=enable='{enable}':x=1430:y=170:w=445:h=105:color=0x07101D@0.90:t=fill",
            (
                f"drawtext=enable='{enable}':"
                f"fontfile='{bold}':text='{escape_drawtext(title)}':fontcolor=white:fontsize=25:x=1450:y=190"
            ),
            (
                f"drawtext=enable='{enable}':"
                f"fontfile='{regular}':text='{escape_drawtext(detail)}':fontcolor=0xD7E5F5:fontsize=20:x=1450:y=235"
            ),
        ])
    return ",".join(parts)


def main() -> None:
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)
    if not FONT_BOLD.exists() or not FONT_REGULAR.exists():
        raise FileNotFoundError("Microsoft YaHei fonts are required for Chinese overlays")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    command = [
        ffmpeg,
        "-y",
        "-i",
        str(SOURCE),
        "-vf",
        ffmpeg_filter(),
        "-map",
        "0:v:0",
        "-map",
        "0:a?",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "21",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "copy",
        "-movflags",
        "+faststart",
        str(OUTPUT),
    ]
    print("[video] source:", SOURCE)
    print("[video] output:", OUTPUT)
    subprocess.run(command, check=True)
    print("[video] created:", OUTPUT, OUTPUT.stat().st_size)


if __name__ == "__main__":
    main()
