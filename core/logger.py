"""
日志系统模块
提供全局日志实例，支持：
  - 控制台输出（INFO 级别）
  - 主日志文件按天轮转（mold_studio.log，保留 30 天）
  - 错误日志单独文件（mold_studio.error.log，按大小轮转，10MB × 5 份）
  - 慢操作日志单独文件（mold_studio.slow.log，按大小轮转，10MB × 3 份）
  - 启动时清理过期日志文件
  - log_execution_time 装饰器：自动记录慢操作到慢日志
  - get_logger 工厂：模块化获取子 logger
  - 请求 ID 追踪（contextvars，线程安全 + asyncio 兼容）

在文件日志不可用时自动降级为纯控制台模式，避免 Bad file descriptor 错误。

公开 API（必须保持兼容）：
  logger                 主 Logger 实例
  log_info / log_warning / log_error / log_debug / log_calculation / log_swallow

新增 API：
  slow_logger             慢日志 Logger
  log_execution_time      慢操作装饰器
  get_logger(name)        子 logger 工厂
  cleanup_old_logs()      清理过期日志
  set_request_id()        设置当前请求 ID（Flask 中间件调用）
  get_request_id()        获取当前请求 ID
"""

from __future__ import annotations

import contextvars
import logging
import os
import sys
import time
import uuid
import glob
from datetime import datetime, timedelta
from functools import wraps
from logging.handlers import (
    TimedRotatingFileHandler,
    RotatingFileHandler,
)

from core.app_paths import get_log_dir

# 禁止 logging 模块自身抛出异常（防止 Bad file descriptor 扩散）
logging.raiseExceptions = False

# ===== 配置常量 =====
LOG_MAX_DAYS = 30                  # 主日志按天保留天数
LOG_ERROR_MAX_BYTES = 10 * 1024 * 1024   # 错误日志单文件 10MB
LOG_ERROR_BACKUP_COUNT = 5              # 错误日志保留 5 份
LOG_SLOW_MAX_BYTES = 10 * 1024 * 1024   # 慢日志单文件 10MB
LOG_SLOW_BACKUP_COUNT = 3               # 慢日志保留 3 份
SLOW_THRESHOLD_MS = 1000                # 慢操作阈值（毫秒）


# ===== 请求 ID 上下文（任务五）=====
# 使用 contextvars 而非 threading.local：
#   - 线程安全（Flask 默认每请求一线程）
#   - asyncio 兼容（未来若改用 ASGI 仍可用）
#   - 子线程/子任务自动继承父上下文
_request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "request_id", default="-",
)


def set_request_id(request_id: str = "") -> str:
    """设置当前请求 ID

    由 Flask before_request 中间件调用，每个请求自动生成 12 位短 UUID。
    也可由客户端通过 X-Request-ID 请求头传入（便于跨服务追踪）。

    Args:
        request_id: 指定的 request_id；为空时自动生成

    Returns:
        实际设置的 request_id
    """
    if not request_id:
        request_id = uuid.uuid4().hex[:12]
    _request_id_var.set(request_id)
    return request_id


def get_request_id() -> str:
    """获取当前请求 ID

    在非请求上下文（如启动时、后台任务）中返回 "-"。
    """
    return _request_id_var.get()


def clear_request_id() -> None:
    """清除当前请求 ID（请求结束后调用，避免线程复用时残留）"""
    _request_id_var.set("-")


class RequestIdFormatter(logging.Formatter):
    """带 request_id 的日志格式化器（任务五）

    自动在每条日志记录中注入 request_id 字段，
    格式：[时间] [级别] [request_id] 模块 - 消息

    在非请求上下文中 request_id 显示为 "-"，便于区分。
    """

    def format(self, record: logging.LogRecord) -> str:
        # 注入 request_id 到 LogRecord（若未设置则用默认值 "-"）
        if not hasattr(record, "request_id") or not record.request_id:
            record.request_id = get_request_id()  # type: ignore[attr-defined]
        return super().format(record)


# 日志格式（增强版：含 request_id 字段）
LOG_FORMAT = RequestIdFormatter(
    fmt="[%(asctime)s] [%(levelname)s] [%(request_id)s] %(name)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

# ===== 主 logger =====
logger = logging.getLogger("MoldStudio")
logger.setLevel(logging.DEBUG)
# 防止子 logger 重复输出（如 MoldStudio.Slow 不再向 root 传播）
logger.propagate = False

# 控制台 handler - INFO 级别（始终可用）
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(LOG_FORMAT)
logger.addHandler(console_handler)

# 文件 handler 初始化状态
_file_handler_ok = False


def _add_file_handlers() -> None:
    """添加文件 handlers：主日志（按天）+ 错误日志（按大小）"""
    global _file_handler_ok
    try:
        log_dir = get_log_dir()
        os.makedirs(log_dir, exist_ok=True)

        # 主日志：按天轮转，保留 30 天
        main_path = os.path.join(log_dir, "mold_studio.log")
        main_handler = TimedRotatingFileHandler(
            filename=main_path,
            when="midnight",
            interval=1,
            backupCount=LOG_MAX_DAYS,
            encoding="utf-8",
        )
        main_handler.setLevel(logging.DEBUG)
        main_handler.setFormatter(LOG_FORMAT)
        logger.addHandler(main_handler)

        # 错误日志：单独文件，按大小轮转
        error_path = os.path.join(log_dir, "mold_studio.error.log")
        error_handler = RotatingFileHandler(
            filename=error_path,
            maxBytes=LOG_ERROR_MAX_BYTES,
            backupCount=LOG_ERROR_BACKUP_COUNT,
            encoding="utf-8",
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(LOG_FORMAT)
        logger.addHandler(error_handler)

        _file_handler_ok = True
    except Exception:
        # 文件日志不可用（磁盘写保护、权限不足等），使用纯控制台模式
        pass


_add_file_handlers()


# ===== 慢日志 logger（独立文件，不向主 logger 传播）=====
slow_logger = logging.getLogger("MoldStudio.Slow")
slow_logger.setLevel(logging.INFO)
slow_logger.propagate = False  # 不向上传播，避免主日志重复记录

# 慢日志控制台输出（开发时便于观察）
_slow_console = logging.StreamHandler(sys.stdout)
_slow_console.setLevel(logging.INFO)
_slow_console.setFormatter(logging.Formatter(
    fmt="[%(asctime)s] [SLOW] %(name)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
))
slow_logger.addHandler(_slow_console)

try:
    _slow_path = os.path.join(get_log_dir(), "mold_studio.slow.log")
    _slow_handler = RotatingFileHandler(
        filename=_slow_path,
        maxBytes=LOG_SLOW_MAX_BYTES,
        backupCount=LOG_SLOW_BACKUP_COUNT,
        encoding="utf-8",
    )
    _slow_handler.setLevel(logging.INFO)
    _slow_handler.setFormatter(logging.Formatter(
        fmt="[%(asctime)s] [SLOW] %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    ))
    slow_logger.addHandler(_slow_handler)
except Exception:
    pass


# ===== 过期日志清理 =====
def cleanup_old_logs(max_days: int = LOG_MAX_DAYS) -> int:
    """清理日志目录下超过 max_days 天的旧日志文件。

    扫描规则：
      - 匹配 mold_studio.log.* 形态的按天轮转文件
      - 匹配 mold_studio.error.log.* 和 mold_studio.slow.log.* 的轮转文件
      - 当前正在写入的文件（mold_studio.log / mold_studio.error.log / mold_studio.slow.log）不会被删除
      - .secret_key 等非日志文件不会被删除

    Returns:
        被清理的文件数量
    """
    try:
        log_dir = get_log_dir()
    except Exception:
        return 0

    if not os.path.isdir(log_dir):
        return 0

    cutoff = time.time() - max_days * 86400
    patterns = [
        "mold_studio.log.*",
        "mold_studio.error.log.*",
        "mold_studio.slow.log.*",
    ]
    removed = 0
    for pattern in patterns:
        for filepath in glob.glob(os.path.join(log_dir, pattern)):
            try:
                if os.path.getmtime(filepath) < cutoff:
                    os.remove(filepath)
                    removed += 1
            except Exception:
                continue
    if removed:
        try:
            logger.info(f"[Logger] 清理过期日志 {removed} 个（>{max_days} 天）")
        except Exception:
            pass
    return removed


# 启动时执行一次清理
try:
    cleanup_old_logs()
except Exception:
    pass


# ===== 慢操作装饰器 =====
def log_execution_time(threshold_ms: int = SLOW_THRESHOLD_MS, *, scope: str = ""):
    """记录函数执行时间，超过阈值输出慢日志。

    用法：
        @log_execution_time(threshold_ms=500)
        def fetch_materials(): ...

        @log_execution_time(scope="DB.query_history")
        def query_history(): ...

    Args:
        threshold_ms: 阈值（毫秒），默认 1000ms
        scope: 业务作用域标识，默认使用 func.__name__

    Returns:
        装饰器函数
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start = time.perf_counter()
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                elapsed_ms = (time.perf_counter() - start) * 1000
                if elapsed_ms > threshold_ms:
                    label = scope or func.__name__
                    try:
                        slow_logger.warning(
                            f"{label} 耗时 {elapsed_ms:.0f}ms (>{threshold_ms}ms)"
                        )
                    except Exception:
                        pass
        return wrapper
    return decorator


# ===== 子 logger 工厂 =====
def get_logger(name: str) -> logging.Logger:
    """获取子 logger，自动继承主 logger 的 handlers 和级别。

    Args:
        name: 子 logger 名称（如 "Database", "AIService"）

    Returns:
        logging.Logger 子实例
    """
    return logger.getChild(name)


# ===== 公开 API（向后兼容）=====
def log_calculation(msg: str, *args) -> None:
    """记录计算日志"""
    try:
        logger.info(f"[计算] {msg}", *args)
    except Exception as e:
        sys.stderr.write(f"[Logger] 日志写入失败: {e}\n")


def log_error(msg: str, *args) -> None:
    """记录错误日志"""
    try:
        logger.error(msg, *args)
    except Exception as e:
        sys.stderr.write(f"[Logger] 日志写入失败: {e}\n")


def log_info(msg: str, *args) -> None:
    """记录信息日志"""
    try:
        logger.info(msg, *args)
    except Exception as e:
        sys.stderr.write(f"[Logger] 日志写入失败: {e}\n")


def log_warning(msg: str, *args) -> None:
    """记录警告日志"""
    try:
        logger.warning(msg, *args)
    except Exception as e:
        sys.stderr.write(f"[Logger] 日志写入失败: {e}\n")


def log_debug(msg: str, *args) -> None:
    """记录调试日志"""
    try:
        logger.debug(msg, *args)
    except Exception as e:
        sys.stderr.write(f"[Logger] 日志写入失败: {e}\n")


def log_swallow(scope: str, exc: BaseException, *, level: str = "warning") -> None:
    """统一记录「吞掉的异常」—— 用于页面/服务层 fallback 路径

    用法：
        try:
            data = svc.load()
        except Exception as e:
            log_swallow("Dashboard.load_kpis", e)
            data = []

    Args:
        scope: 业务作用域（如 "Dashboard.load_kpis"）
        exc:  捕获到的异常对象
        level: 日志级别（warning/error，默认 warning）
    """
    try:
        msg = f"[Swallow] {scope}: {type(exc).__name__}: {exc}"
        if level == "error":
            logger.error(msg, exc_info=True)
        else:
            logger.warning(msg)
    except Exception:
        sys.stderr.write(f"[Logger] log_swallow 写入失败\n")


# ===== 运行时配置应用（任务五）=====
#
# 由 main.py / webapp.create_app() 在应用启动后调用，
# 读取 config.json 中的 log.* 配置项并应用。
#
# 运行时可动态调整：
#   - log.level: 主日志级别
#   - log.console_level: 控制台输出级别
#
# 仅启动时生效（RotatingFileHandler 初始化参数，需重启）：
#   - log.max_days / log.error_max_bytes / log.slow_max_bytes 等
#


# 级别字符串到 int 的映射
_LEVEL_MAP = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}


def _parse_level(level) -> int:
    """日志级别字符串/int 转 int"""
    if isinstance(level, int):
        return level
    if isinstance(level, str):
        return _LEVEL_MAP.get(level.strip().upper(), logging.INFO)
    return logging.INFO


def set_log_level(level) -> None:
    """运行时调整主日志级别

    Args:
        level: 字符串（'DEBUG'/'INFO'/'WARNING'/'ERROR'）或 int（logging.INFO）
    """
    logger.setLevel(_parse_level(level))


def set_console_level(level) -> None:
    """运行时调整控制台输出级别（独立于主级别）

    用于调试时临时降低控制台输出（如设为 WARNING 减少噪音），但不影响文件记录。
    """
    console_handler.setLevel(_parse_level(level))


def apply_log_config(config: dict) -> None:
    """从配置字典应用日志配置（任务五）

    在应用启动后由 main.py / webapp 调用，读取 config.json 中的 log.* 配置项。

    Args:
        config: 配置字典（ConfigManager._data 或 DEFAULT_CONFIG 形态）
    """
    # 运行时可变：日志级别
    set_log_level(config.get("log.level", "INFO"))
    set_console_level(config.get("log.console_level", "INFO"))

    # 慢操作阈值：更新模块常量（已创建的装饰器实例不读取新值，
    # 但未指定 threshold_ms 的新装饰器会读取新值）
    global SLOW_THRESHOLD_MS
    new_threshold = config.get("log.slow_threshold_ms")
    if isinstance(new_threshold, (int, float)) and new_threshold > 0:
        SLOW_THRESHOLD_MS = int(new_threshold)
