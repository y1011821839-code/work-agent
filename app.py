"""
智能办公助手 Agent - 主入口
支持命令行模式和 Web 界面模式
"""
import sys
import argparse
from pathlib import Path

# 确保项目根目录在 Python 路径中
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.config import Config
from src.agent.core import OfficeAgent
from src.utils.logger import get_logger

logger = get_logger(__name__)


def run_cli():
    """命令行交互模式"""
    print("=" * 50)
    print("  🤖 智能办公助手 Agent - 命令行模式")
    print("=" * 50)

    # 检查配置
    errors = Config.validate()
    if errors:
        print("\n⚠️  配置缺失：")
        for e in errors:
            print(f"  - {e}")
        print("\n请在 .env 文件中配置 API Key 后重试。")
        print("  复制 .env.example 为 .env 并填入你的 OPENAI_API_KEY")
        return

    # 初始化 Agent
    print("\n正在初始化 Agent...")
    try:
        agent = OfficeAgent()
        print(f"✅ Agent 初始化成功！")
        print(f"   模型: {Config.LLM_MODEL}")
        print(f"   可用工具: {agent.get_tool_count()} 个")
    except Exception as e:
        print(f"❌ 初始化失败: {e}")
        return

    # 交互循环
    print("\n" + "-" * 50)
    print("输入你的指令，输入 'quit' 或 'exit' 退出")
    print("输入 'tools' 查看可用工具")
    print("输入 'clear' 清空对话历史")
    print("-" * 50 + "\n")

    while True:
        try:
            user_input = input("👤 你: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n👋 再见！")
            break

        if not user_input:
            continue

        if user_input.lower() in ["quit", "exit", "q"]:
            print("👋 再见！")
            break

        if user_input.lower() == "tools":
            print("\n🔧 可用工具：")
            for name in agent.get_tool_names():
                print(f"  • {name}")
            print()
            continue

        if user_input.lower() == "clear":
            agent.clear_history()
            print("✅ 对话历史已清空\n")
            continue

        print("\n🤖 小智: ", end="", flush=True)
        response = agent.run(user_input)
        print(response)
        print()


def run_web():
    """启动 Web 界面（Streamlit）"""
    import subprocess
    import os

    streamlit_path = PROJECT_ROOT / "frontend" / "streamlit_app.py"
    print(f"🚀 启动 Web 界面...")
    print(f"   访问地址: http://localhost:8501")

    subprocess.run([
        sys.executable, "-m", "streamlit", "run",
        str(streamlit_path),
        "--server.port", "8501",
        "--browser.serverAddress", "localhost",
    ])


def main():
    parser = argparse.ArgumentParser(description="智能办公助手 Agent")
    parser.add_argument(
        "--mode", "-m",
        choices=["cli", "web"],
        default="web",
        help="运行模式：cli（命令行）或 web（Web界面），默认 web"
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="指定 LLM 模型名称，默认使用 .env 中的配置"
    )
    args = parser.parse_args()

    if args.mode == "cli":
        run_cli()
    else:
        run_web()


if __name__ == "__main__":
    main()