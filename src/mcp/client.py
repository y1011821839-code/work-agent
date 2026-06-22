"""
MCP Client 模块
从外部 MCP Server 加载工具，转换为 LangChain 可用的工具格式
"""
import asyncio
import json
from dataclasses import dataclass, field
from typing import Any, Optional
from langchain_core.tools import BaseTool

from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class MCPToolConfig:
    """MCP 工具配置"""
    name: str = "unknown"
    transport: str = "stdio"  # "stdio" 或 "sse"
    command: Optional[str] = None
    args: Optional[list[str]] = None
    url: Optional[str] = None
    env: Optional[dict[str, str]] = None


def _build_mcp_tool(name: str, description: str, input_schema: dict, config: MCPToolConfig) -> BaseTool:
    """构建一个 LangChain 工具，该工具通过 MCP 协议调用远程服务"""

    from langchain_core.tools import tool
    import subprocess

    # 根据 transport 类型构建调用函数
    if config.transport == "stdio":
        @tool
        def _mcp_stdio_tool(**kwargs: Any) -> str:
            """通过 stdio 调用 MCP 工具"""
            try:
                # 构建 JSON-RPC 请求
                request = json.dumps({
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": name,
                        "arguments": kwargs,
                    }
                })

                cmd = [config.command] + (config.args or [])
                result = subprocess.run(
                    cmd,
                    input=request,
                    capture_output=True,
                    text=True,
                    timeout=60,
                    env={**__import__("os").environ, **(config.env or {})},
                )

                if result.returncode != 0:
                    return f"工具调用失败: {result.stderr}"

                # 解析 JSON-RPC 响应
                response = json.loads(result.stdout)
                if "error" in response:
                    return f"工具错误: {response['error']}"

                content = response.get("result", {}).get("content", [])
                if content:
                    return content[0].get("text", str(content))
                return str(response)

            except Exception as e:
                return f"工具调用异常: {str(e)}"

        _mcp_stdio_tool.name = f"mcp_{name}"
        _mcp_stdio_tool.description = f"[MCP: {config.name}] {description}"

        # 动态构建参数 schema
        if input_schema.get("properties"):
            from pydantic import create_model, Field
            properties = input_schema.get("properties", {})
            required = input_schema.get("required", [])

            fields = {}
            for prop_name, prop_info in properties.items():
                prop_type = str if prop_info.get("type") == "string" else Any
                is_required = prop_name in required
                if is_required:
                    fields[prop_name] = (prop_type, Field(description=prop_info.get("description", "")))
                else:
                    fields[prop_name] = (Optional[prop_type], Field(default=None, description=prop_info.get("description", "")))

            if fields:
                DynamicArgs = create_model(f"{name}_args", **fields)
                _mcp_stdio_tool.args_schema = DynamicArgs

        return _mcp_stdio_tool

    else:
        # SSE transport
        @tool
        async def _mcp_sse_tool(**kwargs: Any) -> str:
            """通过 SSE 调用 MCP 工具"""
            try:
                import httpx

                request_data = {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": name,
                        "arguments": kwargs,
                    }
                }

                async with httpx.AsyncClient(timeout=60.0) as client:
                    response = await client.post(
                        config.url,
                        json=request_data,
                        headers={"Content-Type": "application/json"},
                    )
                    response.raise_for_status()
                    data = response.json()

                if "error" in data:
                    return f"工具错误: {data['error']}"

                content = data.get("result", {}).get("content", [])
                if content:
                    return content[0].get("text", str(content))
                return str(data)

            except Exception as e:
                return f"工具调用异常: {str(e)}"

        _mcp_sse_tool.name = f"mcp_{name}"
        _mcp_sse_tool.description = f"[MCP: {config.name}] {description}"

        if input_schema.get("properties"):
            from pydantic import create_model, Field
            properties = input_schema.get("properties", {})
            required = input_schema.get("required", [])

            fields = {}
            for prop_name, prop_info in properties.items():
                prop_type = str if prop_info.get("type") == "string" else Any
                is_required = prop_name in required
                if is_required:
                    fields[prop_name] = (prop_type, Field(description=prop_info.get("description", "")))
                else:
                    fields[prop_name] = (Optional[prop_type], Field(default=None, description=prop_info.get("description", "")))

            if fields:
                DynamicArgs = create_model(f"{name}_args", **fields)
                _mcp_sse_tool.args_schema = DynamicArgs

        return _mcp_sse_tool


def load_mcp_tools_sync(configs: list[MCPToolConfig]) -> list[BaseTool]:
    """同步加载 MCP 工具"""
    return asyncio.run(_load_mcp_tools_async(configs))


async def _load_mcp_tools_async(configs: list[MCPToolConfig]) -> list[BaseTool]:
    """异步加载 MCP 工具"""
    tools = []
    for config in configs:
        try:
            if config.transport == "stdio":
                if not config.command:
                    logger.warning(f"MCP Server '{config.name}': 未配置 command，跳过")
                    continue
                loaded = await _load_stdio_tools(config)
            elif config.transport == "sse":
                if not config.url:
                    logger.warning(f"MCP Server '{config.name}': 未配置 url，跳过")
                    continue
                loaded = await _load_sse_tools(config)
            else:
                logger.warning(f"MCP Server '{config.name}': 不支持的传输方式 '{config.transport}'")
                continue

            tools.extend(loaded)
            logger.info(f"从 MCP Server '{config.name}' 加载了 {len(loaded)} 个工具")
        except Exception as e:
            logger.warning(f"加载 MCP Server '{config.name}' 失败: {e}")
    return tools


async def _load_stdio_tools(config: MCPToolConfig) -> list[BaseTool]:
    """通过 stdio 加载工具列表"""
    proc = await asyncio.create_subprocess_exec(
        config.command,
        *(config.args or []),
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env={**__import__("os").environ, **(config.env or {})},
    )

    # 发送 tools/list 请求
    request = json.dumps({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/list",
        "params": {},
    })

    try:
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(input=request.encode()),
            timeout=30,
        )
    except asyncio.TimeoutError:
        proc.kill()
        raise RuntimeError(f"MCP Server '{config.name}' 响应超时")

    if proc.returncode != 0 and proc.returncode is not None:
        raise RuntimeError(f"进程退出码 {proc.returncode}: {stderr.decode()}")

    response = json.loads(stdout.decode())
    tools_info = response.get("result", {}).get("tools", [])

    tools = []
    for tool_info in tools_info:
        t = _build_mcp_tool(
            name=tool_info["name"],
            description=tool_info.get("description", ""),
            input_schema=tool_info.get("inputSchema", {}),
            config=config,
        )
        tools.append(t)

    return tools


async def _load_sse_tools(config: MCPToolConfig) -> list[BaseTool]:
    """通过 SSE 加载工具列表"""
    import httpx

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            config.url,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/list",
                "params": {},
            },
            headers={"Content-Type": "application/json"},
        )
        response.raise_for_status()
        data = response.json()

    tools_info = data.get("result", {}).get("tools", [])

    tools = []
    for tool_info in tools_info:
        t = _build_mcp_tool(
            name=tool_info["name"],
            description=tool_info.get("description", ""),
            input_schema=tool_info.get("inputSchema", {}),
            config=config,
        )
        tools.append(t)

    return tools