import sys
import os
import asyncio

# Add the directory containing asr_server.py to sys.path
# sys.path.append("/storage/liuzq/TOBench/server_tools/local_servers/asr_mcp_server")

async def test():
    try:
        # Import the module
        import asr_server
        
        # Access the decorated function. 
        # FastMCP tool decorators typically register the function but might return the original wrapper or the function itself.
        # If it returns a Tool object, we might need to invoke it differently.
        # However, checking FastMCP source or common usage, often the decorated function is still callable or accessible.
        # Let's try calling it directly.
        
        print("Successfully imported asr_server")
        
        audio_path = "/storage/liuzq/TOBench/test_zh.mp3"
        if not os.path.exists(audio_path):
            print(f"Audio file not found: {audio_path}")
            return

        print(f"Transcribing {audio_path} with language='zh'...")
        
        # Calling the function. 
        # Note: asr_server.audio_to_text is the decorated function.
        # We await it because it's async.
        result = await asr_server.audio_to_text(audio_path=audio_path, language="zh")
        
        print("\n--- Transcription Result ---")
        print(result)
        print("----------------------------")
        
    except ImportError as e:
        print(f"ImportError: {e}")
        print("Please ensure 'mcp' and 'openai-whisper' are installed.")
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test())
