"""
MCP Server 模块
将办公助手工具通过 MCP 协议暴露，支持 stdio 和 SSE 两种传输方式
"""
import sys
import asyncio
import argparse
from pathlib import Path
from typing import Any

# 确保项目根目录在 Python 路径中
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.server.sse import SseServerTransport
from mcp.types import Tool, TextContent
from starlette.applications import Starlette
from starlette.routing import Route
import uvicorn

from src.config import Config
from src.agent.tools import BASE_TOOLS
from src.utils.logger import get_logger

logger = get_logger(__name__)


def _get_all_tool_definitions() -> list:
    """获取所有工具定义（不包含实际执行函数）"""
    tool_list = list(BASE_TOOLS)

    if Config.is_email_configured():
        try:
            from src.modules.email_module import get_email_tools
            tool_list.extend(get_email_tools())
        except Exception as e:
            logger.warning(f"加载邮件工具失败: {e}")

    try:
        from src.modules.document_module import get_document_tools
        tool_list.extend(get_document_tools())
    except Exception as e:
        logger.warning(f"加载文档工具失败: {e}")

    try:
        from src.modules.web_module import get_web_tools
        tool_list.extend(get_web_tools())
    except Exception as e:
        logger.warning(f"加载网页工具失败: {e}")

    try:
        from src.modules.report_module import get_report_tools
        tool_list.extend(get_report_tools())
    except Exception as e:
        logger.warning(f"加载报告工具失败: {e}")

    return tool_list


def _create_mcp_server() -> Server:
    """创建 MCP Server 实例"""
    app = Server("office-assistant")

    # 获取所有工具
    tools = _get_all_tool_definitions()
    logger.info(f"已加载 {len(tools)} 个工具用于 MCP Server")

    # 构建工具名称到工具对象的映射
    tool_map = {t.name: t for t in tools if hasattr(t, "name")}

    @app.list_tools()
    async def list_tools() -> list[Tool]:
        """列出所有可用工具"""
        result = []
        for t in tools:
            if not hasattr(t, "name"):
                continue
            # 构建参数 schema
            input_schema = {
                "type": "object",
                "properties": {},
                "required": [],
            }
            if hasattr(t, "args_schema") and t.args_schema:
                schema = t.args_schema.model_json_schema()
                input_schema["properties"] = schema.get("properties", {})
                input_schema["required"] = schema.get("required", [])

            result.append(Tool(
                name=t.name,
                description=t.description or "",
                inputSchema=input_schema,
            ))
        return result

    @app.call_tool()
    async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
        """调用指定工具"""
        tool = tool_map.get(name)
        if not tool:
            return [TextContent(type="text", text=f"错误：未找到工具 '{name}'")]

        try:
            result = tool.invoke(arguments)
            # 将结果转为字符串
            if hasattr(result, "content"):
                text = result.content
            else:
                text = str(result)
            return [TextContent(type="text", text=text)]
        except Exception as e:
            logger.error(f"工具 '{name}' 执行失败: {e}")
            return [TextContent(type="text", text=f"工具执行失败：{str(e)}")]

    return app


async def run_stdio():
    """以 stdio 模式运行 MCP Server（用于 IDE 集成）"""
    server = _create_mcp_server()
    logger.info("MCP Server 以 stdio 模式启动")
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


def run_sse(host: str = "0.0.0.0", port: int = 8100):
    """以 SSE 模式运行 MCP Server（用于远程调用）"""
    server = _create_mcp_server()
    sse = SseServerTransport("/messages/")

    async def handle_sse(request):
        async with sse.connect_sse(
            request.scope, request.receive, request._send
        ) as streams:
            await server.run(
                streams[0], streams[1], server.create_initialization_options()
            )

    async def handle_messages(request):
        await sse.handle_post_message(request.scope, request.receive, request._send)

    starlette_app = Starlette(
        debug=True,
        routes=[
            Route("/sse", endpoint=handle_sse),
            Route("/messages/", endpoint=handle_messages, methods=["POST"]),
        ],
    )

    logger.info(f"MCP Server 以 SSE 模式启动: http://{host}:{port}/sse")
    print(f"\n{'='*50}")
    print(f"  🚀 MCP Server 已启动")
    print(f"  📡 SSE 端点: http://{host}:{port}/sse")
    print(f"  🔧 可用工具: {len(_get_all_tool_definitions())} 个")
    print(f"{'='*50}\n")
    uvicorn.run(starlette_app, host=host, port=port)