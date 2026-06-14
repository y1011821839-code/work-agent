"""
文档处理模块
支持 Word (.docx)、PDF (.pdf)、PPT (.pptx) 等格式
"""
from pathlib import Path
from typing import Optional

from langchain_core.tools import tool

from src.config import Config
from src.utils.logger import get_logger

logger = get_logger(__name__)


@tool
def read_document(file_path: str) -> str:
    """
    读取文档内容，支持 Word (.docx)、PDF (.pdf)、PPT (.pptx)、文本文件 (.txt/.md)
    Args:
        file_path: 文档的完整路径
    """
    path = Path(file_path)
    if not path.exists():
        return f"文件不存在：{file_path}"

    suffix = path.suffix.lower()

    try:
        if suffix == ".docx":
            return _read_docx(path)
        elif suffix == ".pdf":
            return _read_pdf(path)
        elif suffix == ".pptx":
            return _read_pptx(path)
        elif suffix in [".txt", ".md", ".py", ".json", ".csv", ".log"]:
            return _read_text(path)
        else:
            return f"不支持的文件格式：{suffix}。支持的格式：.docx, .pdf, .pptx, .txt, .md, .py, .json, .csv"
    except Exception as e:
        logger.error(f"读取文档失败 [{file_path}]: {e}")
        return f"读取文档时出错：{str(e)}"


def _read_docx(path: Path) -> str:
    """读取 Word 文档"""
    from docx import Document
    doc = Document(str(path))
    paragraphs = []
    for para in doc.paragraphs:
        if para.text.strip():
            paragraphs.append(para.text)
    text = "\n".join(paragraphs)
    if len(text) > 3000:
        text = text[:3000] + f"\n...(内容过长，已截断，共 {len(text)} 字)"
    return f"📄 Word 文档 [{path.name}]：\n\n{text}"


def _read_pdf(path: Path) -> str:
    """读取 PDF 文档"""
    try:
        from PyPDF2 import PdfReader
        reader = PdfReader(str(path))
        text_parts = []
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
            if len("\n".join(text_parts)) > 3000:
                break
        text = "\n".join(text_parts)
        if not text.strip():
            return f"📕 PDF 文档 [{path.name}]：未能提取到文字内容（可能是扫描版图片PDF）"
        if len(text) > 3000:
            text = text[:3000] + f"\n...(内容过长，已截断)"
        return f"📕 PDF 文档 [{path.name}]（共 {len(reader.pages)} 页）：\n\n{text}"
    except ImportError:
        return "PDF 读取需要安装 PyPDF2：pip install PyPDF2"


def _read_pptx(path: Path) -> str:
    """读取 PPT 文档"""
    try:
        from pptx import Presentation
        prs = Presentation(str(path))
        slides_text = []
        for i, slide in enumerate(prs.slides, 1):
            slide_content = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    slide_content.append(shape.text)
            if slide_content:
                slides_text.append(f"--- 幻灯片 {i} ---\n" + "\n".join(slide_content))
        text = "\n\n".join(slides_text)
        if len(text) > 3000:
            text = text[:3000] + f"\n...(内容过长，已截断，共 {len(text)} 字)"
        return f"📊 PPT 文档 [{path.name}]（共 {len(prs.slides)} 页）：\n\n{text}"
    except ImportError:
        return "PPT 读取需要安装 python-pptx：pip install python-pptx"


def _read_text(path: Path) -> str:
    """读取纯文本文件"""
    text = path.read_text(encoding="utf-8")
    if len(text) > 3000:
        text = text[:3000] + f"\n...(内容过长，已截断，共 {len(text)} 字)"
    return f"📝 文本文件 [{path.name}]：\n\n{text}"


@tool
def list_files(directory: str = ".") -> str:
    """
    列出指定目录下的文件
    Args:
        directory: 目录路径，默认为当前项目目录
    """
    path = Path(directory)
    if not path.exists():
        return f"目录不存在：{directory}"
    if not path.is_dir():
        return f"不是一个目录：{directory}"

    try:
        items = sorted(path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
        result_lines = [f"📁 目录 [{path}] 内容：\n"]
        for item in items:
            icon = "📁" if item.is_dir() else "📄"
            size = ""
            if item.is_file():
                size_bytes = item.stat().st_size
                if size_bytes < 1024:
                    size = f" ({size_bytes}B)"
                elif size_bytes < 1024 * 1024:
                    size = f" ({size_bytes / 1024:.1f}KB)"
                else:
                    size = f" ({size_bytes / 1024 / 1024:.1f}MB)"
            result_lines.append(f"  {icon} {item.name}{size}")
        return "\n".join(result_lines[:50])  # 最多显示50个
    except Exception as e:
        return f"列出文件失败：{str(e)}"


def get_document_tools() -> list:
    """获取文档模块的工具列表"""
    return [read_document, list_files]