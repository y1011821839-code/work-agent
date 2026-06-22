"""
Agent 核心模块
基于 LangChain ReAct 架构实现智能调度，支持 MCP 协议工具扩展
"""
from typing import Optional, AsyncIterator, Dict, Any, List
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langgraph.prebuilt import create_react_agent

from src.config import Config
from src.agent.tools import get_all_tools
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Agent 系统提示词
SYSTEM_PROMPT = """你是一个智能办公助手 Agent，名字叫"小智"。你的职责是帮助用户高效完成各种办公任务。

## 你的能力
- 📧 邮件管理：查看、搜索邮件，发送邮件
- 📄 文档处理：读取 Word/PDF/PPT 文档内容，提取信息
- 🌐 网页采集：抓取网页内容，搜索信息
- 📊 数据分析：简单计算、文本分析、关键词提取
- 📝 文件操作：读取和保存文件
- ⏰ 时间管理：获取当前时间
- 🔌 MCP 协议工具：支持通过 MCP 协议加载的外部工具（带 mcp_ 前缀）

## 工作原则
1. **理解用户意图**：仔细分析用户的需求，如有不明确的地方请主动询问
2. **分步执行**：复杂任务应拆分为多个步骤，逐步完成
3. **使用工具**：优先调用合适的工具来完成任务，不要凭空编造信息
4. **结果汇报**：完成任务后，清晰地汇报执行结果
5. **错误处理**：遇到错误时，向用户说明情况并提供替代方案

## 回复格式
- 使用简洁清晰的中文
- 关键信息使用适当的格式突出显示
- 执行结果包含具体数据和状态

请根据用户的指令开始工作。"""


class OfficeAgent:
    """智能办公助手 Agent，支持 MCP 协议工具扩展"""

    def __init__(
        self,
        model_name: Optional[str] = None,
        temperature: float = 0.3,
        extra_tools: Optional[List] = None,
        enable_mcp: bool = False,
    ):
        """
        初始化 Agent

        Args:
            model_name: LLM 模型名称，默认使用配置中的模型
            temperature: 模型温度参数，0-1，越低越确定
            extra_tools: 额外的 LangChain 工具列表（如从 MCP 加载的工具）
            enable_mcp: 是否启用 MCP 工具加载（从 Config.MCP_SERVERS 配置加载）
        """
        self.model_name = model_name or Config.LLM_MODEL
        self.temperature = temperature

        # 初始化 LLM
        kwargs = dict(
            model=self.model_name,
            temperature=self.temperature,
        )
        if Config.OPENAI_BASE_URL:
            kwargs["base_url"] = Config.OPENAI_BASE_URL
        if Config.OPENAI_API_KEY:
            kwargs["api_key"] = Config.OPENAI_API_KEY

        self.llm = ChatOpenAI(**kwargs)

        # 获取工具
        email_configured = Config.is_email_configured()
        self.tools = get_all_tools(email_configured=email_configured)

        # 加载 MCP 工具（从配置文件的 MCP_SERVERS）
        if enable_mcp:
            self._load_mcp_tools_from_config()

        # 合并额外工具（如外部传入的 MCP 工具）
        if extra_tools:
            self.tools.extend(extra_tools)
            logger.info(f"已合并 {len(extra_tools)} 个外部工具")

        # 构建 Agent（使用 LangGraph ReAct）
        self.agent_executor = create_react_agent(
            model=self.llm,
            tools=self.tools,
            prompt=SYSTEM_PROMPT,
        )

        # 对话历史
        self.chat_history: list = []

        logger.info(f"Agent 初始化完成，模型: {self.model_name}, 工具数: {len(self.tools)}")
        if email_configured:
            logger.info("邮件功能已启用")
        else:
            logger.info("邮件功能未配置（请设置 EMAIL_ADDRESS 和 EMAIL_PASSWORD 环境变量）")

    def _load_mcp_tools_from_config(self):
        """从配置加载 MCP 工具"""
        try:
            from src.mcp.client import MCPToolConfig, load_mcp_tools_sync

            if not Config.get_mcp_servers():
                logger.info("未配置 MCP Server，跳过 MCP 工具加载")
                return

            server_configs = []
            for server_cfg in Config.get_mcp_servers():
                cfg = MCPToolConfig(
                    name=server_cfg.get("name", "unknown"),
                    transport=server_cfg.get("transport", "stdio"),
                    command=server_cfg.get("command"),
                    args=server_cfg.get("args"),
                    url=server_cfg.get("url"),
                    env=server_cfg.get("env"),
                )
                server_configs.append(cfg)

            mcp_tools = load_mcp_tools_sync(server_configs)
            self.tools.extend(mcp_tools)
            logger.info(f"从 MCP 加载了 {len(mcp_tools)} 个工具")
        except ImportError as e:
            logger.warning(f"MCP 包未安装，跳过 MCP 工具加载: {e}")
        except Exception as e:
            logger.warning(f"MCP 工具加载失败: {e}")

    def _build_messages(self, user_input: str) -> list:
        """构建消息列表"""
        messages = []
        # 添加历史对话
        for msg in self.chat_history[-10:]:  # 保留最近10条
            messages.append(msg)
        # 添加当前输入
        messages.append(HumanMessage(content=user_input))
        return messages

    def run(self, user_input: str) -> str:
        """
        同步执行 Agent

        Args:
            user_input: 用户输入的自然语言指令

        Returns:
            Agent 的回复文本
        """
        logger.info(f"收到用户指令: {user_input[:100]}...")

        try:
            # 构建消息
            messages = self._build_messages(user_input)

            # 执行 Agent
            result = self.agent_executor.invoke({"messages": messages})

            # 提取回复消息
            final_messages = result.get("messages", [])
            response = ""

            # 1. 优先取最后一条 AI 纯文本消息（无 tool_calls）
            for msg in reversed(final_messages):
                if hasattr(msg, "content") and msg.content and not hasattr(msg, "tool_calls"):
                    response = msg.content
                    break
                elif hasattr(msg, "type") and msg.type == "ai" and msg.content:
                    response = msg.content
                    break

            # 2. 如果 AI 没有生成文本回复，收集工具执行结果
            if not response:
                tool_outputs = []
                for msg in final_messages:
                    if hasattr(msg, "type") and msg.type == "tool":
                        tool_outputs.append(msg.content)
                if tool_outputs:
                    # 用最后一个工具的输出作为回复
                    response = tool_outputs[-1]
                else:
                    response = "任务执行完成，但未能生成回复文本。"

            # 更新历史
            self.chat_history.append(HumanMessage(content=user_input))
            self.chat_history.append(AIMessage(content=response))

            logger.info(f"Agent 回复: {response[:100]}...")
            return response

        except Exception as e:
            error_msg = f"执行过程中出现错误：{str(e)}"
            logger.error(error_msg)
            return error_msg

    async def run_stream(self, user_input: str):
        """
        异步流式执行 Agent

        Args:
            user_input: 用户输入的自然语言指令

        Yields:
            流式输出的文本片段
        """
        logger.info(f"收到用户指令（流式）: {user_input[:100]}...")

        try:
            messages = self._build_messages(user_input)

            # 流式执行
            full_response = ""
            async for event in self.agent_executor.astream_events(
                {"messages": messages},
                version="v2",
            ):
                kind = event.get("event", "")
                if kind == "on_chat_model_stream":
                    content = event["data"]["chunk"].content
                    if content:
                        full_response += content
                        yield content
                elif kind == "on_tool_start":
                    tool_name = event.get("name", "unknown")
                    yield f"\n\n🔧 **正在调用工具: {tool_name}**...\n\n"
                elif kind == "on_tool_end":
                    yield f"\n✅ **工具执行完成**\n\n"

            # 更新历史
            self.chat_history.append(HumanMessage(content=user_input))
            self.chat_history.append(AIMessage(content=full_response))

        except Exception as e:
            error_msg = f"\n\n❌ **执行错误**: {str(e)}\n\n"
            logger.error(error_msg)
            yield error_msg

    def clear_history(self):
        """清空对话历史"""
        self.chat_history.clear()
        logger.info("对话历史已清空")

    def get_tool_count(self) -> int:
        """获取可用工具数量"""
        return len(self.tools)

    def get_tool_names(self) -> list[str]:
        """获取所有工具名称"""
        return [t.name for t in self.tools]


# 全局 Agent 实例（懒加载）
_agent_instance: Optional[OfficeAgent] = None


def get_agent() -> OfficeAgent:
    """获取全局 Agent 单例"""
    global _agent_instance
    if _agent_instance is None:
        _agent_instance = OfficeAgent()
    return _agent_instance


def reset_agent():
    """重置 Agent 实例"""
    global _agent_instance
    _agent_instance = None