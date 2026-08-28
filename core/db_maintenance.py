"""数据库定期维护任务（任务三优化点 5）。

设计目标：
    - **VACUUM 阈值触发**：数据库文件超过阈值（默认 50MB）时执行 VACUUM，回收碎片空间
    - **过期历史清理**：可配置保留天数（默认 90 天），清理 calculation_history / chat_messages
      / operation_logs / cad_tool_history 等历史表的过期数据
    - **WAL checkpoint**：将 WAL 日志合并回主数据库文件，避免 -wal 文件无限增长
    - **轻量启动检查**：启动时仅做 WAL checkpoint（毫秒级），VACUUM 仅在阈值触发时执行
    - **统计信息**：提供 ``get_db_stats()`` 返回数据库大小/表行数/索引数等

执行时机：
    - 应用启动时调用 ``run_startup_maintenance()``：仅做 WAL checkpoint + 大小检查
    - 用户手动触发 ``run_full_maintenance()``：执行全部维护任务（VACUUM + 清理 + checkpoint）
    - 系统管理后台可定期触发（如每月一次）

线程安全：
    - VACUUM 与 wal_checkpoint 必须在无活跃事务时执行
    - 本模块内部不开启事务，由调用方保证无并发写入

向后兼容：
    - 不修改任何现有表结构
    - 不影响现有业务逻辑
    - 维护失败仅记录日志，不抛错（不阻止应用启动）
"""

from __future__ import annotations

import logging
import os
import sqlite3
import time
from dataclasses import dataclass, field
from typing import Optional

from core.app_paths import get_db_path


logger = logging.getLogger(__name__)


# 默认阈值与保留期
DEFAULT_VACUUM_THRESHOLD_MB = 50  # 数据库文件超过 50MB 时触发 VACUUM
DEFAULT_HISTORY_RETENTION_DAYS = 90  # 历史数据保留 90 天
DEFAULT_WAL_CHECKPOINT_MODE = "PASSIVE"  # PASSIVE / FULL / RESTART / TRUNCATE


# 需要清理过期数据的表及其时间字段
# 表名 -> (时间字段名, 用于 WHERE 条件)
_EXPIRY_TABLES = {
    "calculation_history": "created_at",
    "chat_messages": "created_at",
    "cad_tool_history": "created_at",
    "terminal_calc_history": "created_at",
    "operation_logs": "created_at",
    "backups": "created_at",
    # notifications 由用户标记 is_read 后清理，不在此处按时间清理
}


@dataclass
class MaintenanceResult:
    """维护任务执行结果。"""

    vacuum_executed: bool = False
    vacuum_before_mb: float = 0.0
    vacuum_after_mb: float = 0.0
    wal_checkpointed: bool = False
    rows_deleted: dict = field(default_factory=dict)  # {table: count}
    duration_sec: float = 0.0
    errors: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "vacuum_executed": self.vacuum_executed,
            "vacuum_before_mb": round(self.vacuum_before_mb, 2),
            "vacuum_after_mb": round(self.vacuum_after_mb, 2),
            "wal_checkpointed": self.wal_checkpointed,
            "rows_deleted": dict(self.rows_deleted),
            "duration_sec": round(self.duration_sec, 3),
            "errors": list(self.errors),
        }


class DatabaseMaintenance:
    """数据库维护任务执行器。

    使用方式::

        from core.db_maintenance import DatabaseMaintenance

        # 启动时调用（轻量）
        result = DatabaseMaintenance(conn).run_startup_maintenance()

        # 完整维护（手动或定时任务触发）
        result = DatabaseMaintenance(conn).run_full_maintenance(
            vacuum_threshold_mb=50,
            retention_days=90,
        )
    """

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    # ------------------------------------------------------------------
    # 公开 API
    # ------------------------------------------------------------------

    def run_startup_maintenance(self) -> MaintenanceResult:
        """启动时执行的轻量维护：WAL checkpoint + 数据库大小检查。

        特点：耗时短（通常 < 100ms），不阻塞应用启动。
        """
        started = time.time()
        result = MaintenanceResult()

        try:
            # 1. WAL checkpoint（PASSIVE 模式，不阻塞读写）
            self._wal_checkpoint(DEFAULT_WAL_CHECKPOINT_MODE)
            result.wal_checkpointed = True
        except Exception as e:
            logger.warning(f"WAL checkpoint 失败（可忽略）: {e}")
            result.errors.append(f"wal_checkpoint: {e}")

        # 2. 仅检查大小，不实际 VACUUM
        try:
            db_path = self._get_db_path()
            if db_path and os.path.exists(db_path):
                result.vacuum_before_mb = os.path.getsize(db_path) / (1024 * 1024)
                if result.vacuum_before_mb >= DEFAULT_VACUUM_THRESHOLD_MB:
                    logger.info(
                        f"数据库文件 {result.vacuum_before_mb:.1f}MB 超过阈值 "
                        f"{DEFAULT_VACUUM_THRESHOLD_MB}MB，建议执行 VACUUM（可通过系统管理触发）"
                    )
        except Exception as e:
            logger.warning(f"数据库大小检查失败（可忽略）: {e}")

        result.duration_sec = time.time() - started
        return result

    def run_full_maintenance(
        self,
        vacuum_threshold_mb: int = DEFAULT_VACUUM_THRESHOLD_MB,
        retention_days: int = DEFAULT_HISTORY_RETENTION_DAYS,
    ) -> MaintenanceResult:
        """完整维护：VACUUM + 过期清理 + WAL checkpoint。

        警告：VACUUM 会锁定数据库数秒到数十秒（取决于文件大小），
        应在低峰期或用户主动触发时调用。

        参数:
            vacuum_threshold_mb: 数据库文件超过此阈值（MB）才执行 VACUUM；
                设为 0 表示强制执行
            retention_days: 历史数据保留天数；设为 0 表示不清理
        """
        started = time.time()
        result = MaintenanceResult()

        # 1. 过期历史清理（先清理再 VACUUM，回收空间更彻底）
        if retention_days > 0:
            try:
                deleted = self._cleanup_expired_history(retention_days)
                result.rows_deleted = deleted
                if deleted:
                    total = sum(deleted.values())
                    logger.info(f"过期历史清理完成: 删除 {total} 行 ({deleted})")
            except Exception as e:
                logger.exception(f"过期历史清理失败")
                result.errors.append(f"cleanup_history: {e}")

        # 2. VACUUM（阈值触发）
        try:
            db_path = self._get_db_path()
            before_mb = 0.0
            if db_path and os.path.exists(db_path):
                before_mb = os.path.getsize(db_path) / (1024 * 1024)
            result.vacuum_before_mb = before_mb

            if before_mb >= vacuum_threshold_mb or vacuum_threshold_mb == 0:
                # VACUUM 必须在事务外执行
                self._ensure_no_transaction()
                self.conn.execute("VACUUM")
                result.vacuum_executed = True
                if db_path and os.path.exists(db_path):
                    result.vacuum_after_mb = os.path.getsize(db_path) / (1024 * 1024)
                logger.info(
                    f"VACUUM 完成: {before_mb:.1f}MB -> {result.vacuum_after_mb:.1f}MB"
                )
            else:
                result.vacuum_after_mb = before_mb
                logger.debug(
                    f"数据库 {before_mb:.1f}MB 未达阈值 {vacuum_threshold_mb}MB，跳过 VACUUM"
                )
        except Exception as e:
            logger.exception(f"VACUUM 失败")
            result.errors.append(f"vacuum: {e}")

        # 3. WAL checkpoint（TRUNCATE 模式：将 -wal 文件截断为 0）
        try:
            self._wal_checkpoint("TRUNCATE")
            result.wal_checkpointed = True
        except Exception as e:
            logger.warning(f"WAL checkpoint 失败（可忽略）: {e}")
            result.errors.append(f"wal_checkpoint: {e}")

        result.duration_sec = time.time() - started
        return result

    def get_db_stats(self) -> dict:
        """返回数据库统计信息（不修改任何数据）。"""
        stats = {
            "db_path": self._get_db_path(),
            "db_size_mb": 0.0,
            "wal_size_mb": 0.0,
            "tables": {},
            "indexes_count": 0,
            "applied_migrations": 0,
        }

        # 文件大小
        db_path = self._get_db_path()
        if db_path and os.path.exists(db_path):
            stats["db_size_mb"] = round(
                os.path.getsize(db_path) / (1024 * 1024), 2
            )
            wal_path = db_path + "-wal"
            if os.path.exists(wal_path):
                stats["wal_size_mb"] = round(
                    os.path.getsize(wal_path) / (1024 * 1024), 2
                )

        # 表行数
        try:
            rows = self.conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
            for row in rows:
                table = row[0]
                try:
                    cnt = self.conn.execute(
                        f"SELECT COUNT(*) FROM {table}"
                    ).fetchone()[0]
                    stats["tables"][table] = cnt
                except sqlite3.Error:
                    stats["tables"][table] = -1
        except sqlite3.Error as e:
            logger.warning(f"获取表统计失败: {e}")

        # 索引数
        try:
            cnt = self.conn.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='index' "
                "AND name NOT LIKE 'sqlite_%'"
            ).fetchone()[0]
            stats["indexes_count"] = cnt
        except sqlite3.Error:
            pass

        # 已应用迁移数
        try:
            cnt = self.conn.execute(
                "SELECT COUNT(*) FROM schema_migrations"
            ).fetchone()[0]
            stats["applied_migrations"] = cnt
        except sqlite3.Error:
            pass

        return stats

    # ------------------------------------------------------------------
    # 内部工具
    # ------------------------------------------------------------------

    def _get_db_path(self) -> Optional[str]:
        """从连接对象获取数据库文件路径。"""
        try:
            # sqlite3.Connection 没有 API 直接获取路径，但 database 层有 _db_path
            if hasattr(self.conn, "_db_path"):
                return self.conn._db_path
            # 退化为通过 PRAGMA database_list 查询
            rows = self.conn.execute("PRAGMA database_list").fetchall()
            for row in rows:
                # row 格式: (seq, name, file)
                if row[2] and row[2] != "":
                    return row[2]
        except Exception:
            pass
        return None

    def _wal_checkpoint(self, mode: str = "PASSIVE") -> None:
        """执行 WAL checkpoint。

        模式说明:
            PASSIVE: 不阻塞读写，让 WAL 自行合并（默认）
            FULL: 等待所有读者完成后 checkpoint
            RESTART: FULL + 重启 WAL 日志
            TRUNCATE: RESTART + 将 -wal 文件截断为 0（最彻底）
        """
        mode = mode.upper()
        if mode not in ("PASSIVE", "FULL", "RESTART", "TRUNCATE"):
            mode = "PASSIVE"
        # PRAGMA wal_checkpoint 返回 (busy, log, checkpointed)
        result = self.conn.execute(f"PRAGMA wal_checkpoint({mode})").fetchone()
        logger.debug(f"WAL checkpoint({mode}): {tuple(result)}")

    def _cleanup_expired_history(self, retention_days: int) -> dict:
        """清理过期历史数据，返回 {table: deleted_count}。"""
        deleted = {}
        # SQLite 的 date() 函数基于字符串，created_at 是 TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        # 计算截止日期：当前时间 - retention_days 天
        cutoff_expr = f"datetime('now', '-{int(retention_days)} days')"

        for table, time_field in _EXPIRY_TABLES.items():
            try:
                # 检查表是否存在（避免因表不存在报错）
                exists = self.conn.execute(
                    "SELECT name FROM sqlite_master "
                    "WHERE type='table' AND name=?",
                    (table,),
                ).fetchone()
                if not exists:
                    continue

                cursor = self.conn.execute(
                    f"DELETE FROM {table} WHERE {time_field} < {cutoff_expr}"
                )
                if cursor.rowcount > 0:
                    deleted[table] = cursor.rowcount
            except sqlite3.Error as e:
                logger.warning(f"清理 {table} 过期数据失败（可忽略）: {e}")

        # 清理后提交
        if deleted:
            self.conn.commit()

        return deleted

    def _ensure_no_transaction(self) -> None:
        """确保当前无活跃事务（VACUUM 不能在事务内执行）。

        sqlite3 模块默认 isolation_level 非空，DML 会自动 BEGIN；
        通过 commit() 结束任何挂起的事务。
        """
        try:
            self.conn.commit()
        except sqlite3.Error:
            pass


# 便捷函数
def run_startup_maintenance(conn: sqlite3.Connection) -> MaintenanceResult:
    """应用启动时调用的便捷函数。"""
    return DatabaseMaintenance(conn).run_startup_maintenance()


def run_full_maintenance(
    conn: sqlite3.Connection,
    vacuum_threshold_mb: int = DEFAULT_VACUUM_THRESHOLD_MB,
    retention_days: int = DEFAULT_HISTORY_RETENTION_DAYS,
) -> MaintenanceResult:
    """完整维护便捷函数。"""
    return DatabaseMaintenance(conn).run_full_maintenance(
        vacuum_threshold_mb=vacuum_threshold_mb,
        retention_days=retention_days,
    )


__all__ = [
    "DatabaseMaintenance",
    "MaintenanceResult",
    "run_startup_maintenance",
    "run_full_maintenance",
    "DEFAULT_VACUUM_THRESHOLD_MB",
    "DEFAULT_HISTORY_RETENTION_DAYS",
]
