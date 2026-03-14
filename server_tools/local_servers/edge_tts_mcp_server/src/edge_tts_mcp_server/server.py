"""
edge-tts MCP server (no playback, user decides where to save)
"""
import asyncio
import json
import os
from typing import Sequence

import edge_tts
from edge_tts import VoicesManager
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# ---------- 工具名 ----------
class EdgeTTSTools:
    TEXT_TO_SPEECH = "text_to_speech"

# ---------- 入口 ----------
async def serve() -> None:
    server = Server("edge-tts")

    @server.list_tools()
    async def list_tools() -> list[Tool]:
        return [
            Tool(
                name=EdgeTTSTools.TEXT_TO_SPEECH,
                description="Convert text to speech and save to the given path",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "text": {
                            "type": "string",
                            "description": "Text to convert to speech",
                        },
                        "output_path": {
                            "type": "string",
                            "description": "Absolute or relative path where the .mp3 file will be saved (must end with .mp3)",
                        },
                        "voice": {
                            "type": "string",
                            "description": "Voice to use (default: ja-JP-NanamiNeural)",
                            "default": "ja-JP-NanamiNeural",
                        },
                        "rate": {
                            "type": "string",
                            "description": "Speech rate, e.g. '+10%', '-10%'",
                            "default": "0%",
                        },
                        "volume": {
                            "type": "string",
                            "description": "Speech volume, e.g. '+10%', '-10%'",
                            "default": "0%",
                        },
                        "pitch": {
                            "type": "string",
                            "description": "Speech pitch, e.g. '+10%', '-10%'",
                            "default": "0%",
                        },
                    },
                    "required": ["text", "output_path"],
                },
            )
        ]

    @server.call_tool()
    async def call_tool(name: str, arguments: dict) -> Sequence[TextContent]:
        if name != EdgeTTSTools.TEXT_TO_SPEECH:
            raise ValueError(f"Unknown tool: {name}")

        text: str = arguments.get("text")
        output_path: str = arguments.get("output_path")
        if not text or not output_path:
            raise ValueError("Both 'text' and 'output_path' are required.")
        if not output_path.lower().endswith(".mp3"):
            raise ValueError("output_path must end with .mp3")

        voice = arguments.get("voice", "ja-JP-NanamiNeural")
        rate = arguments.get("rate", "0%")
        volume = arguments.get("volume", "0%")
        pitch = arguments.get("pitch", "0%")

        # 确保目录存在
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        communicate = edge_tts.Communicate(text, voice)
        if rate != "0%":
            communicate.rate = rate
        if volume != "0%":
            communicate.volume = volume
        if pitch != "0%":
            communicate.pitch = pitch

        await communicate.save(output_path)

        return [TextContent(
            type="text",
            text=json.dumps({
                "saved_file": output_path,
                "text": text,
                "voice": voice
            }, indent=2, ensure_ascii=False)
        )]

    async with stdio_server() as (reader, writer):
        await server.run(reader, writer, server.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(serve())