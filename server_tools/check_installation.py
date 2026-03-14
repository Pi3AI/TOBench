from utils.mcp.tool_servers import MCPServerManager, call_tool_with_retry
import asyncio
import os
import json
import yaml
from utils.general.helper import print_color
import datetime as dt

async def main():

    to_check_servers = []

    for server_file_path in os.listdir("server_tools/common"):
        with open(os.path.join("server_tools/common", server_file_path), "r") as f:
            server_config = yaml.safe_load(f)
        server_name = server_config["name"]
        # print(server_name)
        to_check_servers.append(server_name)
    
    
    # create a ./dumps/mcp_servers_check directory
    os.makedirs("./server_tools/mcp_servers_check", exist_ok=True)
    
    # 清空之前的结果
    open("./server_tools/mcp_details_summary.json", "w").close()

    xx_MCPServerManager = MCPServerManager(agent_workspace="./server_tools/mcp_servers_check",
                                           config_dir="./server_tools/common") # a pseudo server manager
    
    for server_name in to_check_servers:
        if server_name == "notion_official":
            # we do not verify this server
            continue
        server_x = xx_MCPServerManager.servers[server_name]
        
        try:
            print_color(f"Server {server_name} is checking ... ", "yellow")
            async with server_x as server:
                tools = await server.list_tools()

                # 构造详细文档
                record = {
                    "server_name": server_name,
                    "checked_at": dt.datetime.now().isoformat(),
                    "tools_count": len(tools),
                    "tools": [
                        {
                            "name": t.name,
                            "description": getattr(t, "description", ""),
                            "input_schema": getattr(t, "inputSchema", None) or getattr(t, "input_schema", None),
                        }
                        for t in tools
                    ],
                }

                with open("./server_tools/mcp_details_summary.json", "a", encoding="utf-8") as f:
                    f.write(json.dumps(record, ensure_ascii=False) + "\n")

            # if server_name == "github" and global_configs.podman_or_docker == "podman":
                # print_color("If you see `2025-08-30T11:10:04.982268: process not running: No such process` somthing like in checking github MCP server with podman, do not worry, this is just a expected behavior :)", "cyan")
            print_color(f"Server {server_name} is checked", "green")
        except Exception as e:
            print_color(f"Server {server_name} is checked with error: {e}", "red")
            continue
        
    
    

    # print_color("All servers are checked", "green")
if __name__ == "__main__":
    asyncio.run(main())