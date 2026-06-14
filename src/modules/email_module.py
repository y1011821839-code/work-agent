"""
邮件处理模块
支持 IMAP 读取邮件、SMTP 发送邮件
"""
import email
import imaplib
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import decode_header
from datetime import datetime, timedelta
from typing import Optional

from langchain_core.tools import tool

from src.config import Config
from src.utils.logger import get_logger

logger = get_logger(__name__)


def _decode_email_header(header_value: str) -> str:
    """解码邮件标题（处理中文编码）"""
    if not header_value:
        return ""
    decoded_parts = decode_header(header_value)
    result = []
    for part, charset in decoded_parts:
        if isinstance(part, bytes):
            try:
                result.append(part.decode(charset or "utf-8", errors="replace"))
            except Exception:
                result.append(part.decode("utf-8", errors="replace"))
        else:
            result.append(str(part))
    return "".join(result)


def _get_email_body(msg: email.message.Message) -> str:
    """提取邮件正文"""
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            if content_type == "text/plain":
                try:
                    payload = part.get_payload(decode=True)
                    if payload:
                        charset = part.get_content_charset() or "utf-8"
                        body = payload.decode(charset, errors="replace")
                        break
                except Exception:
                    continue
            elif content_type == "text/html" and not body:
                try:
                    payload = part.get_payload(decode=True)
                    if payload:
                        charset = part.get_content_charset() or "utf-8"
                        body = payload.decode(charset, errors="replace")
                        # 简单去除 HTML 标签
                        import re
                        body = re.sub(r"<[^>]+>", "", body)
                        body = re.sub(r"\s+", " ", body).strip()
                except Exception:
                    continue
    else:
        try:
            payload = msg.get_payload(decode=True)
            if payload:
                charset = msg.get_content_charset() or "utf-8"
                body = payload.decode(charset, errors="replace")
        except Exception:
            body = str(msg.get_payload())
    return body[:2000]  # 限制长度


def _connect_imap() -> Optional[imaplib.IMAP4_SSL]:
    """连接 IMAP 服务器"""
    if not Config.is_email_configured():
        return None
    try:
        mail = imaplib.IMAP4_SSL(Config.EMAIL_IMAP_SERVER)
        mail.login(Config.EMAIL_ADDRESS, Config.EMAIL_PASSWORD)
        return mail
    except Exception as e:
        logger.error(f"IMAP 连接失败: {e}")
        return None


@tool
def check_unread_emails(limit: int = 10) -> str:
    """
    查看未读邮件列表
    Args:
        limit: 最多查看的邮件数量，默认10封
    """
    if not Config.is_email_configured():
        return "邮件功能未配置。请在 .env 文件中设置 EMAIL_ADDRESS 和 EMAIL_PASSWORD。"

    mail = _connect_imap()
    if not mail:
        return "无法连接到邮件服务器，请检查邮箱配置。"

    try:
        mail.select("INBOX")
        status, messages = mail.search(None, "UNSEEN")

        if status != "OK" or not messages[0]:
            mail.logout()
            return "当前没有未读邮件。"

        msg_ids = messages[0].split()
        msg_ids = msg_ids[:limit]

        result_lines = [f"📬 未读邮件（共 {len(msg_ids)} 封）：\n"]
        for i, msg_id in enumerate(msg_ids, 1):
            try:
                status, data = mail.fetch(msg_id, "(RFC822)")
                if status != "OK":
                    continue
                msg = email.message_from_bytes(data[0][1])
                subject = _decode_email_header(msg.get("Subject", "（无主题）"))
                sender = _decode_email_header(msg.get("From", "（未知）"))
                date = msg.get("Date", "（未知日期）")
                result_lines.append(f"{i}. 📧 **{subject}**")
                result_lines.append(f"   发件人: {sender}")
                result_lines.append(f"   日期: {date}")
                result_lines.append("")
            except Exception as e:
                result_lines.append(f"{i}. 解析失败: {str(e)}")

        mail.logout()
        return "\n".join(result_lines)
    except Exception as e:
        return f"读取邮件失败: {str(e)}"


@tool
def search_emails(keyword: str, limit: int = 10) -> str:
    """
    搜索邮件（按主题搜索）
    Args:
        keyword: 搜索关键词
        limit: 最多返回数量，默认10封
    """
    if not Config.is_email_configured():
        return "邮件功能未配置。请在 .env 文件中设置 EMAIL_ADDRESS 和 EMAIL_PASSWORD。"

    mail = _connect_imap()
    if not mail:
        return "无法连接到邮件服务器，请检查邮箱配置。"

    try:
        mail.select("INBOX")
        # 搜索主题包含关键词的邮件
        search_criteria = f'SUBJECT "{keyword}"'
        status, messages = mail.search(None, search_criteria)

        if status != "OK" or not messages[0]:
            mail.logout()
            return f'未找到主题包含 "{keyword}" 的邮件。'

        msg_ids = messages[0].split()
        msg_ids = msg_ids[-limit:]  # 取最近的

        result_lines = [f'🔍 搜索 "{keyword}" 结果（共 {len(msg_ids)} 封）：\n']
        for i, msg_id in enumerate(msg_ids, 1):
            try:
                status, data = mail.fetch(msg_id, "(RFC822)")
                if status != "OK":
                    continue
                msg = email.message_from_bytes(data[0][1])
                subject = _decode_email_header(msg.get("Subject", "（无主题）"))
                sender = _decode_email_header(msg.get("From", "（未知）"))
                date = msg.get("Date", "（未知日期）")
                result_lines.append(f"{i}. 📧 **{subject}**")
                result_lines.append(f"   发件人: {sender}")
                result_lines.append(f"   日期: {date}")
                result_lines.append("")
            except Exception as e:
                result_lines.append(f"{i}. 解析失败: {str(e)}")

        mail.logout()
        return "\n".join(result_lines)
    except Exception as e:
        return f"搜索邮件失败: {str(e)}"


@tool
def send_email(to_address: str, subject: str, body: str) -> str:
    """
    发送邮件
    Args:
        to_address: 收件人邮箱地址
        subject: 邮件主题
        body: 邮件正文
    """
    if not Config.is_email_configured():
        return "邮件功能未配置。请在 .env 文件中设置 EMAIL_ADDRESS 和 EMAIL_PASSWORD。"

    try:
        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = subject
        msg["From"] = Config.EMAIL_ADDRESS
        msg["To"] = to_address

        server = smtplib.SMTP_SSL(Config.EMAIL_SMTP_SERVER, Config.EMAIL_SMTP_PORT)
        server.login(Config.EMAIL_ADDRESS, Config.EMAIL_PASSWORD)
        server.sendmail(Config.EMAIL_ADDRESS, to_address, msg.as_string())
        server.quit()

        return f"✅ 邮件已发送成功！\n收件人: {to_address}\n主题: {subject}"
    except Exception as e:
        return f"发送邮件失败: {str(e)}"


def get_email_tools() -> list:
    """获取邮件模块的工具列表"""
    return [check_unread_emails, search_emails, send_email]