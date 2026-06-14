"""
日志工具模块
"""
import sys
from loguru import logger
from src.config import Config

# 移除默认 handler
logger.remove()

# 添加控制台输出
logger.add(
    sys.stderr,
    level=Config.LOG_LEVEL,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
    colorize=True,
)

# 添加文件输出
logger.add(
    Config.PROJECT_ROOT / "logs" / "agent_{time:YYYY-MM-DD}.log",
    level="DEBUG",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    rotation="10 MB",
    retention="7 days",
    encoding="utf-8",
)

# 确保日志目录存在
(Config.PROJECT_ROOT / "logs").mkdir(parents=True, exist_ok=True)


def get_logger(name: str = __name__):
    return logger.bind(name=name)