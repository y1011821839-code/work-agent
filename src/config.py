"""
配置管理模块
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 加载 .env 文件
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)


class Config:
    """全局配置"""

    # ========== LLM 配置 ==========
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-4o-mini")

    # ========== 邮件配置 ==========
    EMAIL_ADDRESS: str = os.getenv("EMAIL_ADDRESS", "")
    EMAIL_PASSWORD: str = os.getenv("EMAIL_PASSWORD", "")
    EMAIL_IMAP_SERVER: str = os.getenv("EMAIL_IMAP_SERVER", "imap.qq.com")
    EMAIL_SMTP_SERVER: str = os.getenv("EMAIL_SMTP_SERVER", "smtp.qq.com")
    EMAIL_SMTP_PORT: int = int(os.getenv("EMAIL_SMTP_PORT", "465"))

    # ========== MCP 协议配置 ==========
    # MCP_SERVERS 从环境变量加载 JSON 格式的服务器列表
    # 示例（在 .env 中）:
    #   MCP_SERVERS=[{"name":"office","transport":"stdio","command":"python","args":["run_mcp_server.py"]}]
    @classmethod
    def get_mcp_servers(cls) -> list:
        """从环境变量加载 MCP Server 配置"""
        import json as _json
        raw = os.getenv("MCP_SERVERS", "")
        if raw:
            try:
                return _json.loads(raw)
            except _json.JSONDecodeError:
                return []
        return []

    # ========== 日志配置 ==========
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # ========== 项目路径 ==========
    PROJECT_ROOT: Path = Path(__file__).parent.parent
    OUTPUT_DIR: Path = PROJECT_ROOT / "output"

    @classmethod
    def validate(cls) -> list[str]:
        """验证必要的配置项，返回缺失项列表"""
        missing = []
        if not cls.OPENAI_API_KEY:
            missing.append("OPENAI_API_KEY（LLM API密钥）")
        return missing

    @classmethod
    def is_email_configured(cls) -> bool:
        """检查邮件配置是否完整"""
        return all([cls.EMAIL_ADDRESS, cls.EMAIL_PASSWORD])


# 确保输出目录存在
Config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)