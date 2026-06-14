"""
Streamlit 前端界面 - 智能办公助手 Agent
"""
import sys
from pathlib import Path

# 将项目根目录添加到 Python 路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
from src.config import Config
from src.agent.core import OfficeAgent, get_agent
from src.utils.logger import get_logger

logger = get_logger(__name__)

# ========== 页面配置 ==========
st.set_page_config(
    page_title="智能办公助手",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ========== 自定义 CSS ==========
st.markdown("""
<style>
    .main-header {
        text-align: center;
        padding: 1rem 0;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 10px;
        color: white;
        margin-bottom: 1rem;
    }
    .stChatMessage {
        border-radius: 10px;
    }
    .tool-call {
        background-color: #f0f2f6;
        border-left: 4px solid #667eea;
        padding: 8px 12px;
        margin: 5px 0;
        border-radius: 4px;
        font-size: 0.9em;
    }
    .status-badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 10px;
        font-size: 0.8em;
        font-weight: bold;
    }
    .status-ready {
        background-color: #d4edda;
        color: #155724;
    }
    .status-warning {
        background-color: #fff3cd;
        color: #856404;
    }
</style>
""", unsafe_allow_html=True)


# ========== 初始化 Session State ==========
def init_session():
    """初始化会话状态"""
    if "agent" not in st.session_state:
        st.session_state.agent = None
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "agent_initialized" not in st.session_state:
        st.session_state.agent_initialized = False
    if "config_errors" not in st.session_state:
        st.session_state.config_errors = []


# ========== 侧边栏 ==========
def render_sidebar():
    """渲染侧边栏"""
    with st.sidebar:
        st.image("https://img.icons8.com/fluency/96/artificial-intelligence.png", width=80)
        st.title("🤖 智能办公助手")

        # 配置状态
        st.subheader("📋 系统状态")

        errors = Config.validate()
        if not errors:
            st.success("✅ LLM 配置正常")
        else:
            st.error("❌ LLM 未配置")
            for e in errors:
                st.warning(f"  - {e}")

        if Config.is_email_configured():
            st.success("✅ 邮件功能已就绪")
        else:
            st.info("ℹ️ 邮件功能未配置（可选）")

        st.divider()

        # 模型信息
        st.subheader("⚙️ 模型配置")
        st.text(f"模型: {Config.LLM_MODEL}")

        # 初始化按钮
        if not st.session_state.agent_initialized:
            if st.button("🚀 初始化 Agent", type="primary", use_container_width=True):
                with st.spinner("正在初始化 Agent..."):
                    try:
                        st.session_state.agent = OfficeAgent()
                        st.session_state.agent_initialized = True
                        st.session_state.messages = []
                        st.success("Agent 初始化成功！")
                        st.rerun()
                    except Exception as e:
                        st.error(f"初始化失败: {str(e)}")
        else:
            st.success("🟢 Agent 运行中")

            # 工具数量
            tool_count = st.session_state.agent.get_tool_count()
            st.metric("可用工具", tool_count)

            # 清空对话
            if st.button("🗑️ 清空对话", use_container_width=True):
                st.session_state.agent.clear_history()
                st.session_state.messages = []
                st.rerun()

        st.divider()

        # 工具列表
        if st.session_state.agent_initialized:
            st.subheader("🔧 可用工具")
            with st.expander("查看工具列表"):
                tool_names = st.session_state.agent.get_tool_names()
                for name in tool_names:
                    st.text(f"  • {name}")

        st.divider()
        st.caption("© 2025 智能办公助手 | 基于 LangChain + GPT")


# ========== 主界面 ==========
def render_main():
    """渲染主界面"""
    st.markdown('<div class="main-header"><h1>🤖 智能办公助手 Agent</h1><p>用自然语言完成邮件处理、文档分析、网页采集、报告生成等办公任务</p></div>', unsafe_allow_html=True)

    # 未初始化状态
    if not st.session_state.agent_initialized:
        st.info("👈 请先在左侧边栏点击 **「初始化 Agent」** 按钮启动服务")

        # 配置提示
        errors = Config.validate()
        if errors:
            st.error("### ⚠️ 配置缺失")
            st.markdown("请在项目根目录创建 `.env` 文件并配置以下内容：")
            st.code("""
# 创建 .env 文件，并填入以下内容：
OPENAI_API_KEY=sk-your-api-key-here
# 可选：配置邮件
EMAIL_ADDRESS=your_email@qq.com
EMAIL_PASSWORD=your_authorization_code
            """, language="bash")
            st.markdown("[如何获取 OpenAI API Key？](https://platform.openai.com/api-keys)")

        # 示例指令
        st.markdown("### 💡 你可以这样使用我：")
        examples = [
            "📧 查看我的未读邮件",
            "📄 读取 D:\\文档\\报告.docx 的内容",
            "🌐 搜索最新的 AI 技术新闻",
            "📊 帮我生成一份项目周报",
            "📝 总结这篇文章的关键信息",
            "⏰ 现在几点了？"
        ]
        for ex in examples:
            st.markdown(f"- {ex}")
        return

    # 聊天界面
    st.subheader("💬 对话")

    # 显示历史消息
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # 输入框
    if prompt := st.chat_input("输入你的指令，例如：帮我查看今天的邮件..."):
        # 添加用户消息
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # 执行 Agent
        with st.chat_message("assistant"):
            with st.spinner("思考中..."):
                try:
                    response = st.session_state.agent.run(prompt)
                    st.markdown(response)
                    st.session_state.messages.append({"role": "assistant", "content": response})
                except Exception as e:
                    error_msg = f"❌ 执行出错: {str(e)}"
                    st.error(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})


# ========== 主入口 ==========
def main():
    init_session()
    render_sidebar()
    render_main()


if __name__ == "__main__":
    main()