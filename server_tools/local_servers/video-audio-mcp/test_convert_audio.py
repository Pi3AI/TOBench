#!/usr/bin/env python3
"""
独立测试脚本 - 测试 convert_audio_properties 函数
用于诊断MCP工具超时问题
"""

import sys
import time
import ffmpeg
from pathlib import Path


def convert_audio_properties(input_audio_path: str, output_audio_path: str, target_format: str,
                            bitrate: str = None, sample_rate: int = None, channels: int = None) -> str:
    """Converts audio file format and ALL specified properties like bitrate, sample rate, and channels.

    Args:
        input_audio_path: Path to the source audio file.
        output_audio_path: Path to save the converted audio file.
        target_format: Desired output audio format (e.g., 'mp3', 'wav', 'aac').
        bitrate: Target audio bitrate (e.g., '128k', '192k'). Optional.
        sample_rate: Target audio sample rate in Hz (e.g., 44100, 48000). Optional.
        channels: Number of audio channels (1 for mono, 2 for stereo). Optional.
    Returns:
        A status message indicating success or failure.
    """
    try:
        print(f"[INFO] Starting audio conversion...")
        print(f"[INFO] Input: {input_audio_path}")
        print(f"[INFO] Output: {output_audio_path}")
        print(f"[INFO] Format: {target_format}, Bitrate: {bitrate}, Sample Rate: {sample_rate}, Channels: {channels}")

        start_time = time.time()
        
        stream = ffmpeg.input(input_audio_path)
        kwargs = {}
        if bitrate:
            kwargs['audio_bitrate'] = bitrate
        if sample_rate:
            kwargs['ar'] = sample_rate
        if channels:
            kwargs['ac'] = channels
        kwargs['format'] = target_format

        output_stream = stream.output(output_audio_path, **kwargs)
        
        print(f"[INFO] Running ffmpeg conversion...")
        output_stream.run(capture_stdout=True, capture_stderr=True)
        
        elapsed_time = time.time() - start_time
        print(f"[INFO] Conversion completed in {elapsed_time:.2f} seconds")
        
        # Verify output file exists
        if Path(output_audio_path).exists():
            file_size = Path(output_audio_path).stat().st_size
            print(f"[INFO] Output file created: {file_size} bytes")
        else:
            print(f"[WARNING] Output file not found!")
            
        return f"Audio converted successfully to {output_audio_path} with format {target_format} and specified properties."
    except ffmpeg.Error as e:
        error_message = e.stderr.decode('utf8') if e.stderr else str(e)
        print(f"[ERROR] FFmpeg error: {error_message}")
        return f"Error converting audio properties: {error_message}"
    except FileNotFoundError:
        print(f"[ERROR] Input file not found: {input_audio_path}")
        return f"Error: Input audio file not found at {input_audio_path}"
    except Exception as e:
        print(f"[ERROR] Unexpected error: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        return f"An unexpected error occurred: {str(e)}"


def main():
    """主测试函数"""
    print("=" * 60)
    print("convert_audio_properties 独立测试脚本")
    print("=" * 60)
    
    # 测试配置
    test_cases = [
        {
            "name": "测试1: 基础MP3转换",
            "input": "/storage/liuzq/TOBench/outputs/Customer_Service_LIU/Ecommence-Refregirator_Noise/workspace/record.mp4",
            "output": "/tmp/test_audio_1.mp3",
            "format": "mp3",
            "bitrate": None,
            "sample_rate": None,
            "channels": None
        },
        {
            "name": "测试2: 完整参数转换 (MP3, 44.1kHz, Mono)",
            "input": "/storage/liuzq/TOBench/outputs/Customer_Service_LIU/Ecommence-Refregirator_Noise/workspace/record.mp4",
            "output": "/tmp/test_audio_2.mp3",
            "format": "mp3",
            "bitrate": "128k",
            "sample_rate": 44100,
            "channels": 1
        },
        {
            "name": "测试3: WAV格式转换",
            "input": "/storage/liuzq/TOBench/outputs/Customer_Service_LIU/Ecommence-Refregirator_Noise/workspace/record.mp4",
            "output": "/tmp/test_audio_3.wav",
            "format": "wav",
            "bitrate": None,
            "sample_rate": 44100,
            "channels": 1
        }
    ]
    
    # 检查输入文件是否存在
    input_file = test_cases[0]["input"]
    if not Path(input_file).exists():
        print(f"\n[ERROR] 输入文件不存在: {input_file}")
        print(f"[INFO] 请确保文件路径正确")
        return
    
    print(f"\n[INFO] 输入文件存在: {input_file}")
    print(f"[INFO] 文件大小: {Path(input_file).stat().st_size} bytes\n")
    
    # 运行测试用例
    results = []
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n{'=' * 60}")
        print(f"{test_case['name']}")
        print(f"{'=' * 60}")
        
        try:
            start_time = time.time()
            result = convert_audio_properties(
                input_audio_path=test_case["input"],
                output_audio_path=test_case["output"],
                target_format=test_case["format"],
                bitrate=test_case["bitrate"],
                sample_rate=test_case["sample_rate"],
                channels=test_case["channels"]
            )
            elapsed_time = time.time() - start_time
            
            print(f"\n[RESULT] {result}")
            print(f"[TIME] 总耗时: {elapsed_time:.2f} 秒")
            
            results.append({
                "test": test_case["name"],
                "success": "successfully" in result.lower(),
                "time": elapsed_time,
                "result": result
            })
            
        except Exception as e:
            print(f"\n[ERROR] 测试异常: {e}")
            import traceback
            traceback.print_exc()
            results.append({
                "test": test_case["name"],
                "success": False,
                "time": 0,
                "result": f"Exception: {str(e)}"
            })
    
    # 打印总结
    print(f"\n{'=' * 60}")
    print("测试总结")
    print(f"{'=' * 60}")
    for r in results:
        status = "✓ PASS" if r["success"] else "✗ FAIL"
        print(f"{status} | {r['test']} | {r['time']:.2f}s")
    
    success_count = sum(1 for r in results if r["success"])
    print(f"\n总计: {success_count}/{len(results)} 测试通过")


if __name__ == "__main__":
    main()
