"""
Minimal OpenAI Agents MCP test for the Whisper ASR server.

Usage (run from repo root):
    python utils/mcp/mcp_test.py \\
        --audio tasks/test/asr/initial_workspace/jessica_review_raw_audio.mp3 \\
        --server-dir server_tools/local_servers/asr_mcp_server \\
        --command uv \\
        --save-dir tmp/asr_outputs \\
        --whisper-model small \\
        --client-session-timeout 120

Notes:
- `--command` is resolved with shutil.which, so you can pass either `uv`
  or an absolute path. Use `python` if you prefer invoking the server via
  the system interpreter (ensure dependencies are installed in that env).
- `--client-session-timeout` controls how long the MCP client waits for a tool
  response. Keep this larger than the expected Whisper transcription time.
- On GPUs with limited memory, prefer `--whisper-model base`, `tiny`, or set
  `CUDA_VISIBLE_DEVICES=` to force CPU inference (slower but avoids CUDA OOM).
- Transcriptions are returned as tool output JSON. When `--save-dir` is
  provided, SRT files are also generated inside that directory.
"""

import argparse
import asyncio
import json
import shutil
from pathlib import Path
from typing import Optional

from agents.mcp import MCPServerStdio


async def run_asr_demo(
    server_dir: Path,
    command: str,
    audio_path: Path,
    save_dir: Optional[Path],
    whisper_model: str,
    client_session_timeout: float,
) -> None:
    """
    Launch the local ASR MCP server with OpenAI Agents' MCP server helper and
    call its `audio_to_text` tool once to verify everything works.
    """

    env = {"WHISPER_MODEL": whisper_model}
    command_path = command
    if not Path(command).exists():
        located = shutil.which(command)
        if not located:
            raise FileNotFoundError(
                f"Command '{command}' not found. Provide an absolute path via --command."
            )
        command_path = located

    params = {
        "command": command_path,
        "args": [
            "--directory",
            str(server_dir),
            "run",
            "asr_server.py",
        ],
        "env": env,
    }

    server_kwargs = {
        "name": "asr_mcp_server",
        "params": params,
        "cache_tools_list": True,
    }
    if client_session_timeout:
        server_kwargs["client_session_timeout_seconds"] = client_session_timeout

    server = MCPServerStdio(**server_kwargs)

    async with server:
        tools = await server.list_tools()
        print("Available MCP tools:")
        print(json.dumps([t.name for t in tools], indent=2))

        payload = {"audio_path": str(audio_path)}
        if save_dir:
            save_dir.mkdir(parents=True, exist_ok=True)
            payload["save_path"] = str(save_dir)

        print("\nInvoking audio_to_text...")
        result = await server.call_tool("audio_to_text", payload)
        print(json.dumps(result.model_dump(), indent=2, ensure_ascii=False))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Minimal OpenAI Agents MCP test for the ASR server."
    )
    parser.add_argument(
        "--server-dir",
        type=Path,
        default=Path("server_tools/local_servers/asr_mcp_server"),
        help="Directory containing asr_server.py",
    )
    parser.add_argument(
        "--command",
        type=str,
        default="uv",
        help="Executable used to run the server (e.g., uv or /path/to/uv)",
    )
    parser.add_argument(
        "--audio",
        type=Path,
        required=True,
        help="Path to the audio file you want to transcribe",
    )
    parser.add_argument(
        "--save-dir",
        type=Path,
        default=None,
        help="Optional directory to store generated SRT files",
    )
    parser.add_argument(
        "--whisper-model",
        type=str,
        default="small",
        help="WHISPER_MODEL environment value passed to the server",
    )
    parser.add_argument(
        "--client-session-timeout",
        type=float,
        default=30.0,
        help="Seconds to allow the MCP client session to wait for tool responses",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    asyncio.run(
        run_asr_demo(
            server_dir=args.server_dir.resolve(),
            command=args.command,
            audio_path=args.audio.resolve(),
            save_dir=args.save_dir.resolve() if args.save_dir else None,
            whisper_model=args.whisper_model,
            client_session_timeout=args.client_session_timeout,
        )
    )


if __name__ == "__main__":
    main()
