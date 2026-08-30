"""
公共工具模块
提供数值安全转换、消息提示等通用函数。
"""

from typing import Any

from core.logger import logger


def safe_float(value: Any, default: float = 0.0) -> float:
    """安全转换为 float，失败时返回默认值"""
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def safe_int(value: Any, default: int = 0) -> int:
    """安全转换为 int，失败时返回默认值"""
    if value is None:
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def show_message(title: str, message: str, msg_type: str = "info") -> None:
    """
    显示消息提示框（当前为日志输出版本，GUI 集成时可替换为 QMessageBox）。

    msg_type 可选: "info", "warning", "error"
    """
    log_func = {
        "info": logger.info,
        "warning": logger.warning,
        "error": logger.error,
    }.get(msg_type, logger.info)

    log_func(f"[{title}] {message}")
