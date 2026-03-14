import json
import base64
from typing import Any, cast
from agents.mcp.util import MCPUtil
from agents._run_impl import RunImpl
from agents.items import ItemHelpers, ToolCallOutputItem
from agents.tool import FunctionToolResult
from agents import _debug
from agents.logger import logger
from agents.exceptions import AgentsException, ModelBehaviorError
from openai.types.chat import ChatCompletionContentPartParam

# -------------------------------------------------------------------------
# Patch 1: MCPUtil.invoke_mcp_tool
# 目的：当 MCP 返回图片时，构造成 OpenAI 兼容的 image_url 格式，而不是 JSON 字符串
# -------------------------------------------------------------------------
original_invoke_mcp_tool = MCPUtil.invoke_mcp_tool

async def patched_invoke_mcp_tool(cls, server, tool, context, input_json: str) -> Any:
    # 1. 调用原始逻辑获取结果（但我们不能直接调用 original，因为它是绑定的类方法，逻辑比较深）
    #    所以我们这里复制核心逻辑，主要为了修改返回值的处理
    
    try:
        json_data = json.loads(input_json) if input_json else {}
    except Exception as e:
        raise ModelBehaviorError(f"Invalid JSON input for tool {tool.name}: {input_json}") from e

    if not _debug.DONT_LOG_TOOL_DATA:
        logger.debug(f"Invoking MCP tool {tool.name} with input {input_json}")

    try:
        result = await server.call_tool(tool.name, json_data)
    except Exception as e:
        logger.error(f"Error invoking MCP tool {tool.name}: {e}")
        raise AgentsException(f"Error invoking MCP tool {tool.name}: {e}") from e

    if not _debug.DONT_LOG_TOOL_DATA:
        logger.debug(f"MCP tool {tool.name} returned result with {len(result.content)} items")

    # 调试：打印 MCP 返回的内容类型
    # print(f"[PATCH DEBUG] MCP tool '{tool.name}' returned {len(result.content)} items:")
    # for i, item in enumerate(result.content):
    #     print(f"  [{i}] type={item.type}")
    #     if item.type == "image":
    #         print(f"       mimeType={item.mimeType}, data_len={len(item.data) if item.data else 0}")

    # --- 关键修改开始 ---
    # 将 MCP 的 content 转换为 agents SDK 期望的 ToolOutput 格式
    from agents.tool import ToolOutputImage, ToolOutputText
    
    converted_content = []
    
    for item in result.content:
        if item.type == "text":
            converted_content.append(ToolOutputText(text=item.text))
        elif item.type == "image":
            # MCP image 是 base64 数据，转换为 ToolOutputImage 格式
            mime_type = item.mimeType
            data = item.data
            # ToolOutputImage 期望 image_url 是完整的 data URL
            converted_content.append(ToolOutputImage(
                image_url=f"data:{mime_type};base64,{data}",
                detail="high"
            ))
        elif item.type == "resource":
             converted_content.append(ToolOutputText(text=f"[Resource: {item.uri}]"))
        else:
             converted_content.append(ToolOutputText(text=str(item)))

    # 如果只有一个文本，为了兼容性，返回字符串
    if len(converted_content) == 1 and isinstance(converted_content[0], ToolOutputText):
        return converted_content[0].text
    
    return converted_content
    # --- 关键修改结束 ---

# -------------------------------------------------------------------------
# Patch 2: RunImpl.execute_function_tool_calls
# 目的：去掉 str(result) 的强制转换
# -------------------------------------------------------------------------
original_execute_function_tool_calls = RunImpl.execute_function_tool_calls

@classmethod
async def patched_execute_function_tool_calls(cls, *, agent, tool_runs, hooks, context_wrapper, config):
    # 我们不仅要 mock 这个方法，因为它的逻辑很长，
    # 既然不能方便地调用 super，我们只能通过 monkeypatch 替换掉 ItemHelpers.tool_call_output_item
    # 这是一个更巧妙的侵入点
    return await original_execute_function_tool_calls(
        agent=agent,
        tool_runs=tool_runs,
        hooks=hooks,
        context_wrapper=context_wrapper,
        config=config
    )

# -------------------------------------------------------------------------
# Patch 3: ItemHelpers.tool_call_output_item
# 目的：允许 output 参数不是 str
# -------------------------------------------------------------------------
def patched_tool_call_output_item(cls, tool_call, output) -> dict:
    return {
        "call_id": tool_call.call_id,
        "output": output, # 这里不再强制要求是 str，也不做转换
        "type": "function_call_output",
    }

# -------------------------------------------------------------------------
# Apply Patches
# -------------------------------------------------------------------------
def apply_patches():
    print("Applying Agent SDK patches for Multi-modal Tool Outputs...")
    # 只 patch MCPUtil.invoke_mcp_tool，让它返回 ToolOutputImage/ToolOutputText
    # SDK 的 ItemHelpers._convert_tool_output 已经能正确处理这些类型
    MCPUtil.invoke_mcp_tool = classmethod(patched_invoke_mcp_tool)
    print("Patches applied successfully.")

# 自动应用 patches
apply_patches()
