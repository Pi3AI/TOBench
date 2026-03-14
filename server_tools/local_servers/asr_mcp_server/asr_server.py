#!/usr/bin/env python
# -*- coding:utf-8 -*-
# @FileName  :asr_server.py
# @Time      :3/31/25 8:34 PM
# @Author    :Aliang

import sys
import os
import logging
import subprocess
import tempfile
from typing import List
import whisper
from whisper.utils import get_writer
import uuid
from mcp.server.fastmcp import FastMCP
from pathlib import Path

# Disable ALL logging
logging.disable(logging.CRITICAL)
logging.getLogger().setLevel(logging.CRITICAL)
logging.captureWarnings(True)

# Initialize components
mcp = FastMCP("whisper-asr")
_whisper_model = None


def _get_whisper_model():
    global _whisper_model
    if _whisper_model is None:
        model_name = os.getenv("WHISPER_MODEL", "tiny")
        device = os.getenv("WHISPER_DEVICE", "cpu")
        _whisper_model = whisper.load_model(model_name, device=device)
    return _whisper_model


def _play_audio(path: Path):
    """Silent audio playback"""
    try:
        if sys.platform == "win32":
            subprocess.call(["start", str(path)], shell=True)
        elif sys.platform == "darwin":
            subprocess.call(["afplay", str(path)])
        else:
            subprocess.call(["aplay", str(path)])
    except:
        pass


@mcp.tool()
async def audio_to_text(
        audio_path: str,
        save_path: str = None,
        language: str = None,
) -> List[dict]:
    """
    Transcribe audio to text using Whisper model.

    Args:
        audio_path: Path to the audio file to transcribe
        save_path: Optional directory path to save the generated SRT file. 
                  If provided, an SRT file will be created in this directory.
        language: Optional language code (e.g., 'en', 'zh') to guide recognition. 
                 If None, language detection will be performed.

    Returns:
        List[dict]: A list containing a dictionary with:
            - 'srt_text': The full transcribed text
            - 'srt_path': Path to the saved SRT file (if save_path was provided), else None
    """
    results = []

    if save_path:
        (save_path := Path(save_path)).mkdir(parents=True, exist_ok=True)

    try:
        whisper_model = _get_whisper_model()
        result = whisper_model.transcribe(audio_path, language=language, word_timestamps=True)
    except Exception as e:
        raise RuntimeError(f"ASR failed: {e}")

    srt_path = None
    if save_path:
        file_id = str(uuid.uuid4())
        srt_writer = get_writer("srt", str(save_path))
        srt_writer(result, f"{file_id}.srt", {"max_line_count": 1, "max_line_width": 50})
        srt_path = str(save_path / f"{file_id}.srt")

    results.append({'srt_text': result.get("text", ""),
                    'srt_path': srt_path})
    return results


if __name__ == "__main__":
    try:
        mcp.run(transport=os.getenv("MCP_TRANSPORT", "stdio"))
    except:
        sys.exit(1)