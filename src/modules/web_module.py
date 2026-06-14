"""
网页采集模块
支持网页内容抓取和搜索
"""
import re
from typing import Optional

import requests
from bs4 import BeautifulSoup
from langchain_core.tools import tool

from src.utils.logger import get_logger

logger = get_logger(__name__)


def _clean_html(html_content: str) -> str:
    """清理 HTML 标签，提取纯文本"""
    soup = BeautifulSoup(html_content, "html.parser")
    # 移除 script 和 style 标签
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    text = soup.get_text(separator="\n")
    # 清理多余空行
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    text = "\n".join(lines)
    return text


@tool
def fetch_webpage(url: str) -> str:
    """
    抓取网页内容
    Args:
        url: 网页 URL 地址（需要包含 http:// 或 https://）
    """
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    logger.info(f"正在抓取网页: {url}")

    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        response.encoding = response.apparent_encoding

        text = _clean_html(response.text)
        if len(text) > 3000:
            text = text[:3000] + f"\n...(内容过长，已截断，共 {len(text)} 字)"

        return f"🌐 网页内容 [{url}]：\n\n{text}"
    except requests.exceptions.Timeout:
        return f"请求超时：{url}（服务器响应时间过长）"
    except requests.exceptions.ConnectionError:
        return f"连接失败：{url}（请检查网址是否正确，或网络是否连通）"
    except requests.exceptions.HTTPError as e:
        return f"HTTP 错误 [{e.response.status_code}]：{url}"
    except Exception as e:
        return f"抓取网页失败：{str(e)}"


@tool
def search_web_info(query: str) -> str:
    """
    搜索网页信息（使用 DuckDuckGo 搜索引擎）
    Args:
        query: 搜索关键词
    """
    logger.info(f"正在搜索: {query}")

    try:
        search_url = "https://html.duckduckgo.com/html/"
        data = {"q": query}
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        response = requests.post(search_url, data=data, headers=headers, timeout=15)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        results = soup.select(".result")

        if not results:
            return f'未找到与 "{query}" 相关的搜索结果。'

        result_lines = [f'🔍 搜索 "{query}" 结果：\n']
        for i, result in enumerate(results[:5], 1):
            title_tag = result.select_one(".result__title")
            snippet_tag = result.select_one(".result__snippet")
            link_tag = result.select_one(".result__url")

            title = title_tag.get_text(strip=True) if title_tag else "（无标题）"
            snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""
            link = link_tag.get_text(strip=True) if link_tag else ""

            result_lines.append(f"{i}. **{title}**")
            if snippet:
                result_lines.append(f"   {snippet[:200]}")
            if link:
                result_lines.append(f"   🔗 {link}")
            result_lines.append("")

        return "\n".join(result_lines)
    except Exception as e:
        return f"搜索失败：{str(e)}"


def get_web_tools() -> list:
    """获取网页模块的工具列表"""
    return [fetch_webpage, search_web_info]