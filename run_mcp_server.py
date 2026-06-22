"""
MCP Server 启动入口
支持 stdio 和 SSE 两种运行模式

用法:
  # stdio 模式（用于 IDE 集成，如 Trae、Cursor、Claude Code）
  python run_mcp_server.py

  # SSE 模式（用于远程调用）
  python run_mcp_server.py --transport sse --port 8100
"""
import sys
import asyncio
import argparse
from pathlib import Path

# 确保项目根目录在 Python 路径中
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))


def main():
    parser = argparse.ArgumentParser(description="办公助手 MCP Server")
    parser.add_argument(
        "--transport", "-t",
        choices=["stdio", "sse"],
        default="stdio",
        help="传输方式：stdio（默认，用于 IDE 集成）或 sse（用于远程调用）",
    )
    parser.add_argument(
        "--port", "-p",
        type=int,
        default=8100,
        help="SSE 模式下的监听端口（默认 8100）",
    )
    parser.add_argument(
        "--host",
        type=str,
        default="0.0.0.0",
        help="SSE 模式下的监听地址（默认 0.0.0.0）",
    )
    args = parser.parse_args()

    if args.transport == "sse":
        from src.mcp.server import run_sse
        run_sse(host=args.host, port=args.port)
    else:
        from src.mcp.server import run_stdio
        asyncio.run(run_stdio())


if __name__ == "__main__":
    main()