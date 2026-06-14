"""
Agent 工具定义模块
定义所有可供 Agent 调用的工具函数
"""
import json
from datetime import datetime
from typing import Optional
from langchain_core.tools import tool

from src.utils.logger import get_logger

logger = get_logger(__name__)


# ==========================================
# 通用工具
# ==========================================

@tool
def get_current_time() -> str:
    """获取当前日期和时间，用于需要知道当前时间的场景"""
    now = datetime.now()
    return f"当前时间：{now.strftime('%Y年%m月%d日 %H:%M:%S')}，星期{['一','二','三','四','五','六','日'][now.weekday()]}"


@tool
def calculator(expression: str) -> str:
    """执行数学计算，输入一个数学表达式字符串，例如 '2+3*4' 或 '100/7'"""
    try:
        result = eval(expression, {"__builtins__": {}}, {})
        return f"计算结果：{expression} = {result}"
    except Exception as e:
        return f"计算出错：{str(e)}"


# ==========================================
# 文本处理工具
# ==========================================

@tool
def summarize_text(text: str, max_length: int = 200) -> str:
    """将长文本总结为简短摘要。注意：此工具仅做截断处理，真正的智能摘要由 Agent 使用 LLM 完成"""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "...(已截断，原文共 {} 字)".format(len(text))


@tool
def extract_keywords(text: str) -> str:
    """从文本中提取关键词（简易版，基于标点分词）"""
    import re
    # 简单的中文分词：按标点符号分割
    words = re.findall(r'[\u4e00-\u9fff]{2,}', text)
    # 统计词频
    word_freq = {}
    for w in words:
        word_freq[w] = word_freq.get(w, 0) + 1
    # 按频率排序取前10
    top_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:10]
    return "关键词：\n" + "\n".join([f"  - {w}（出现{f}次）" for w, f in top_words])


# ==========================================
# 文件操作工具
# ==========================================

@tool
def read_local_file(file_path: str) -> str:
    """读取本地文本文件内容，支持 .txt .md .py .json 等文本格式"""
    from pathlib import Path
    try:
        path = Path(file_path)
        if not path.exists():
            return f"文件不存在：{file_path}"
        if path.suffix in ['.docx', '.pdf', '.pptx', '.xlsx']:
            return f"文件格式 '{path.suffix}' 不支持直接读取，请使用文档处理工具"
        content = path.read_text(encoding='utf-8')
        if len(content) > 3000:
            content = content[:3000] + f"\n...(内容过长，已截断，共 {len(content)} 字)"
        return content
    except Exception as e:
        return f"读取文件失败：{str(e)}"


@tool
def save_to_file(content: str, file_name: str) -> str:
    """将内容保存到文件，file_name 为文件名（不含路径），文件将保存到 output 目录"""
    from pathlib import Path
    try:
        output_dir = Path(__file__).parent.parent.parent / "output"
        output_dir.mkdir(parents=True, exist_ok=True)
        file_path = output_dir / file_name
        file_path.write_text(content, encoding='utf-8')
        return f"文件已保存：{file_path}"
    except Exception as e:
        return f"保存文件失败：{str(e)}"


# ==========================================
# 工具列表汇总
# ==========================================

# 基础工具集（无需额外配置即可使用）
BASE_TOOLS = [
    get_current_time,
    calculator,
    summarize_text,
    extract_keywords,
    read_local_file,
    save_to_file,
]


def get_all_tools(email_configured: bool = False) -> list:
    """获取所有可用工具，根据配置动态加载"""
    tools = list(BASE_TOOLS)

    if email_configured:
        from src.modules.email_module import get_email_tools
        tools.extend(get_email_tools())

    # 文档处理工具始终加载
    from src.modules.document_module import get_document_tools
    tools.extend(get_document_tools())

    # 网页采集工具始终加载
    from src.modules.web_module import get_web_tools
    tools.extend(get_web_tools())

    # 报告生成工具始终加载
    from src.modules.report_module import get_report_tools
    tools.extend(get_report_tools())

    return tools