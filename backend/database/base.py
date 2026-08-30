"""
数据库基础设施：连接管理、单例、重试装饰器、JSON 解析工具。

本模块仅持有 Database 类的"连接骨架"，不包含任何业务 CRUD；
业务方法由 schema / history_repo / material_repo / ... 等 mixin 提供。

公开 API（必须保持兼容）：
    Database                数据库单例类（在 __init__.py 中组合 mixin 后定义）
    get_db()                工厂函数，返回单例
    init_database()         初始化入口
    _get_db_path()          数据库文件路径（被 backup_manager 引用）
    _retry_on_io_error      装饰器（_CRUD_METHODS 装饰使用）
    DB_FILENAME / SCHEMA_VERSION
"""

from __future__ import annotations

import functools
import json
import logging
import sqlite3
import threading
import time

from core.app_paths import get_db_path
from core.sql_security import build_set_clause  # noqa: F401  供 mixin 复用，避免循环导入

DB_FILENAME = "calculation_history.db"
logger = logging.getLogger(__name__)

# 当前数据库schema版本（用于迁移机制 P1-29）
SCHEMA_VERSION = 1

# ===== 数据库健壮性加固（WAL + 重试 + 忙等待） =====
# 连接创建重试：缓解偶发 disk I/O error（如文件被占用、磁盘瞬时繁忙）
_MAX_CONNECT_RETRIES = 5
_CONNECT_RETRY_DELAY = 0.5  # 秒，逐次递增

# 初始化整体重试：建表/初始化数据中途失败时整段重做
_MAX_INIT_RETRIES = 3
_INIT_RETRY_DELAY = 1.0  # 秒，逐次递增

# 单条语句忙等待超时（毫秒），避免并发访问时出现 database is locked
_BUSY_TIMEOUT_MS = 30000

# WAL 模式下 synchronous=NORMAL 即可保证断电安全且仅丢失最后未提交事务，
# 同时显著降低磁盘同步开销，减少 disk I/O error 触发概率
_SYNCHRONOUS = "NORMAL"

# ===== 运行期单条操作的自动重试 =====
# 仅对临时性 I/O / 锁错误重试，避免对数据库损坏等问题空转
_RETRYABLE_HINTS = ("disk i/o", "database is locked", "busy")
_MAX_OP_RETRIES = 3
_OP_RETRY_DELAY = 0.5  # 秒，逐次递增


def _is_retryable_io_error(err: Exception) -> bool:
    """判断是否为可重试的临时性 I/O / 锁错误。"""
    msg = str(err).lower()
    if any(hint in msg for hint in _RETRYABLE_HINTS):
        return True
    code = getattr(err, "sqlite_errorcode", None)
    if code in (5, 6):  # SQLITE_BUSY / SQLITE_LOCKED
        return True
    if code is not None and (code & 0xFF) == 10:  # SQLITE_IOERR 系列
        return True
    return False


def _retry_on_io_error(max_retries=_MAX_OP_RETRIES, delay=_OP_RETRY_DELAY):
    """装饰器：对运行期单条数据库操作的临时性错误自动重试。

    重试前丢弃可能损坏的连接（self.close()），下次调用重新建立连接；
    仅对 _is_retryable_io_error 判定为可重试的临时错误重试，避免对数据库
    损坏等问题空转。未提交事务在失败时会回滚，因此重试不会导致重复写入。
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(self, *args, **kwargs):
            last_err = None
            for attempt in range(1, max_retries + 1):
                try:
                    return func(self, *args, **kwargs)
                except sqlite3.OperationalError as e:
                    last_err = e
                    if not _is_retryable_io_error(e):
                        raise
                    logger.warning(
                        f"数据库操作失败（{func.__name__} 第 {attempt}/{max_retries} 次，将重试）: {e}"
                    )
                    try:
                        self.close()
                    except Exception:
                        pass
                    if attempt < max_retries:
                        time.sleep(delay * attempt)
            logger.error(f"数据库操作最终失败（{func.__name__}）: {last_err}")
            raise last_err
        return wrapper
    return decorator


def _get_db_path():
    """数据库文件路径（被 backup_manager 等模块引用）。"""
    return get_db_path(DB_FILENAME)


class DatabaseBase:
    """数据库单例基类：仅持有连接，不包含业务方法。

    业务方法由各 *_repo.py mixin 提供，最终在 backend/database/__init__.py
    中通过多继承组合到 Database 类。
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._db_path = _get_db_path()
        self._local = threading.local()
        self._initialized = True

    def _connect_with_retry(self) -> sqlite3.Connection:
        """带重试地创建并配置数据库连接。

        顺序应用 WAL / synchronous=NORMAL / busy_timeout / foreign_keys，
        遇到 disk I/O error、database is locked 等临时性 OperationalError 时
        关闭无效连接并按递增间隔重试，避免瞬时故障导致整个应用启动失败。
        """
        last_err = None
        for attempt in range(1, _MAX_CONNECT_RETRIES + 1):
            conn = None
            try:
                conn = sqlite3.connect(self._db_path, timeout=_BUSY_TIMEOUT_MS / 1000.0)
                conn.execute("PRAGMA journal_mode=WAL")
                conn.execute(f"PRAGMA synchronous={_SYNCHRONOUS}")
                conn.execute(f"PRAGMA busy_timeout={_BUSY_TIMEOUT_MS}")
                conn.execute("PRAGMA foreign_keys=ON")
                conn.row_factory = sqlite3.Row
                if attempt > 1:
                    logger.info(f"数据库连接成功（第 {attempt} 次重试）")
                return conn
            except sqlite3.OperationalError as e:
                last_err = e
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:
                        pass
                logger.warning(f"数据库连接失败（第 {attempt}/{_MAX_CONNECT_RETRIES} 次，将重试）: {e}")
                if attempt < _MAX_CONNECT_RETRIES:
                    time.sleep(_CONNECT_RETRY_DELAY * attempt)
        # 超过重试上限，抛出最后一个错误
        raise last_err

    def get_connection(self) -> sqlite3.Connection:
        if not hasattr(self._local, "conn") or self._local.conn is None:
            self._local.conn = self._connect_with_retry()
        return self._local.conn

    # 保留别名以兼容旧代码
    _get_connection = get_connection

    def close(self):
        if hasattr(self._local, "conn") and self._local.conn:
            try:
                self._local.conn.close()
            except Exception:
                pass
            self._local.conn = None

    def checkpoint(self):
        """主动执行 WAL checkpoint：将 -wal 日志合并回主库并截断。

        在应用退出前调用（atexit 钩子），确保 WAL 文件被清空/合并，
        避免进程异常终止时残留脏 WAL 导致下次启动报 disk I/O error。
        使用独立短连接执行，不依赖各线程的 thread-local 连接；
        若仍有其他连接持有读锁，TRUNCATE 会尽力合并可合并部分（不抛错）。
        """
        conn = None
        try:
            conn = sqlite3.connect(self._db_path, timeout=_BUSY_TIMEOUT_MS / 1000.0)
            conn.execute(f"PRAGMA busy_timeout={_BUSY_TIMEOUT_MS}")
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            logger.debug("数据库 WAL checkpoint 完成（退出前合并）")
            return True
        except Exception as e:
            logger.warning(f"退出前 WAL checkpoint 失败（不影响本次运行数据）: {e}")
            return False
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def _safe_json_loads(self, raw, default=None):
        """安全的JSON解析，损坏时返回默认值而非崩溃(P1-23/24/25)"""
        if default is None:
            default = {}
        if not raw:
            return default
        try:
            return json.loads(raw)
        except (json.JSONDecodeError, TypeError) as e:
            logger.warning(f"JSON解析失败，返回默认值: {e}")
            return default


# 便于静态分析工具识别：build_set_clause 已通过 noqa 重新导出
__all__ = [
    "DatabaseBase",
    "_retry_on_io_error",
    "_is_retryable_io_error",
    "_get_db_path",
    "DB_FILENAME",
    "SCHEMA_VERSION",
    "logger",
    "build_set_clause",
]
