"""
报告生成模块
支持生成 Word 报告、Excel 表格等
"""
from pathlib import Path
from datetime import datetime
from typing import Optional

from langchain_core.tools import tool

from src.config import Config
from src.utils.logger import get_logger

logger = get_logger(__name__)


@tool
def generate_word_report(title: str, content: str, file_name: Optional[str] = None) -> str:
    """
    生成 Word 格式报告
    Args:
        title: 报告标题
        content: 报告正文内容（段落用换行符分隔）
        file_name: 输出文件名（不含扩展名），默认使用标题
    """
    try:
        from docx import Document
        from docx.shared import Pt, Inches
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        doc = Document()

        # 标题
        title_para = doc.add_heading(title, level=0)
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # 生成时间
        date_para = doc.add_paragraph()
        date_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        date_para.add_run(f"生成时间：{datetime.now().strftime('%Y年%m月%d日 %H:%M')}").italic = True

        doc.add_paragraph("")  # 空行

        # 正文内容
        paragraphs = content.split("\n")
        for para_text in paragraphs:
            para_text = para_text.strip()
            if para_text:
                if para_text.startswith("## "):
                    doc.add_heading(para_text[3:], level=2)
                elif para_text.startswith("# "):
                    doc.add_heading(para_text[2:], level=1)
                elif para_text.startswith("- "):
                    doc.add_paragraph(para_text[2:], style="List Bullet")
                else:
                    doc.add_paragraph(para_text)

        # 保存
        save_name = file_name or title.replace(" ", "_")
        if not save_name.endswith(".docx"):
            save_name += ".docx"
        output_path = Config.OUTPUT_DIR / save_name
        doc.save(str(output_path))

        return f"✅ Word 报告已生成：{output_path}\n标题：{title}\n内容长度：{len(content)} 字"
    except ImportError:
        return "生成 Word 报告需要安装 python-docx：pip install python-docx"
    except Exception as e:
        logger.error(f"生成报告失败: {e}")
        return f"生成报告失败：{str(e)}"


@tool
def generate_excel_table(data_description: str, file_name: Optional[str] = None) -> str:
    """
    生成 Excel 表格文件
    Args:
        data_description: 表格数据描述，格式为 JSON 字符串
            {"headers": ["列1", "列2"], "rows": [["值1", "值2"], ["值3", "值4"]]}
        file_name: 输出文件名（不含扩展名），默认使用时间戳
    """
    import json
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, PatternFill

        # 解析数据
        try:
            data = json.loads(data_description)
        except json.JSONDecodeError:
            return "数据格式错误，请提供有效的 JSON 格式。示例：{\"headers\": [\"列1\", \"列2\"], \"rows\": [[\"值1\", \"值2\"]]}"

        headers = data.get("headers", [])
        rows = data.get("rows", [])

        if not headers:
            return "缺少表头信息（headers）。"

        wb = Workbook()
        ws = wb.active
        ws.title = "数据报告"

        # 写入表头
        header_font = Font(bold=True, size=12, color="FFFFFF")
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")

        # 写入数据
        for row_idx, row_data in enumerate(rows, 2):
            for col_idx, value in enumerate(row_data, 1):
                ws.cell(row=row_idx, column=col_idx, value=value)

        # 自动调整列宽
        for col in ws.columns:
            max_length = 0
            for cell in col:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            ws.column_dimensions[col[0].column_letter].width = min(max_length + 4, 50)

        # 保存
        save_name = file_name or f"数据报告_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        if not save_name.endswith(".xlsx"):
            save_name += ".xlsx"
        output_path = Config.OUTPUT_DIR / save_name
        wb.save(str(output_path))

        return f"✅ Excel 表格已生成：{output_path}\n表头：{', '.join(headers)}\n数据行数：{len(rows)}"
    except ImportError:
        return "生成 Excel 需要安装 openpyxl：pip install openpyxl"
    except Exception as e:
        logger.error(f"生成表格失败: {e}")
        return f"生成表格失败：{str(e)}"


@tool
def generate_summary_report(topic: str, bullet_points: str) -> str:
    """
    生成摘要报告（纯文本格式），保存到 output 目录
    Args:
        topic: 报告主题
        bullet_points: 要点列表，每行一个要点，用换行符分隔
    """
    try:
        report_lines = [
            "=" * 50,
            f"  报告主题：{topic}",
            f"  生成时间：{datetime.now().strftime('%Y年%m月%d日 %H:%M:%S')}",
            "=" * 50,
            "",
            "📋 内容要点：",
            "",
        ]

        points = bullet_points.strip().split("\n")
        for i, point in enumerate(points, 1):
            point = point.strip()
            if point:
                report_lines.append(f"  {i}. {point}")

        report_lines.extend([
            "",
            "=" * 50,
            "  报告由智能办公助手自动生成",
            "=" * 50,
        ])

        content = "\n".join(report_lines)

        safe_name = topic.replace(" ", "_").replace("/", "_")[:30]
        file_name = f"摘要报告_{safe_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        output_path = Config.OUTPUT_DIR / file_name
        output_path.write_text(content, encoding="utf-8")

        return f"✅ 摘要报告已生成：{output_path}\n\n{content}"
    except Exception as e:
        logger.error(f"生成摘要报告失败: {e}")
        return f"生成摘要报告失败：{str(e)}"


def get_report_tools() -> list:
    """获取报告模块的工具列表"""
    return [generate_word_report, generate_excel_table, generate_summary_report]