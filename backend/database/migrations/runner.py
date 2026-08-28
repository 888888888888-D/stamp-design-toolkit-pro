"""迁移执行器：管理 schema_migrations 元数据表、事务执行、dry-run、回滚。

核心组件 ``MigrationRunner`` 负责协调迁移的生命周期：

    runner = MigrationRunner(conn)
    runner.ensure_schema_migrations_table()  # 创建元数据表（首次）
    runner.bootstrap_legacy_schema()          # 兼容旧库（PRAGMA user_version=1 但无元数据表）

    status = runner.status()                  # 查看迁移状态
    results = runner.upgrade()                # 升级到最新（自动跳过已应用）
    results = runner.upgrade(dry_run=True)     # 干跑（不实际执行）
    results = runner.downgrade(to_version=1)   # 回滚到指定版本

schema_migrations 表结构：

    CREATE TABLE schema_migrations (
        version INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        checksum TEXT NOT NULL,
        applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

事务策略：
    - **每个迁移在独立事务中执行**，失败自动回滚（``BEGIN ... COMMIT``）
    - 元数据记录与迁移操作在同一事务内提交，避免"迁移成功但元数据丢失"
    - **dry-run 模式不开启事务**，仅打印将要执行的操作
    - 回滚（down）失败时整个事务回滚，元数据不变

兼容旧库策略：
    - 旧库使用 ``PRAGMA user_version`` 标记版本，新机制使用 ``schema_migrations`` 表
    - 启动时若发现 ``schema_migrations`` 表不存在但 ``user_version >= 1``，
      视为 v1 已应用，自动在元数据表插入一条 "v1 已应用" 记录（checksum 用占位符）
    - 之后所有迁移都基于元数据表，不再依赖 ``user_version``
    - ``PRAGMA user_version`` 仍会同步更新，作为底层兜底版本号
"""

from __future__ import annotations

import logging
import sqlite3
import time
from typing import Optional

from .base import (
    Migration,
    MigrationResult,
    discover_migrations,
    get_registered_migrations,
)

logger = logging.getLogger(__name__)


# schema_migrations 表的 DDL
_SCHEMA_MIGRATIONS_DDL = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    checksum TEXT NOT NULL,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""


# 旧库兼容时插入 v1 占位记录用的 checksum
_LEGACY_CHECKSUM_PLACEHOLDER = "legacy:bootstrap"


class MigrationRunner:
    """迁移执行器。

    一个 ``MigrationRunner`` 绑定一个 ``sqlite3.Connection``，
    可以多次调用 ``status`` / ``upgrade`` / ``downgrade``。
    调用方负责事务提交与连接关闭（``MigrationRunner`` 仅在迁移时使用内部事务）。

    典型用法（应用启动时自动迁移）：

        db = get_db()
        conn = db.get_connection()
        runner = MigrationRunner(conn)
        runner.ensure_schema_migrations_table()
        runner.bootstrap_legacy_schema()
        runner.upgrade()  # 应用所有未执行的迁移

    命令行用法：

        runner = MigrationRunner(conn)
        for r in runner.upgrade(dry_run=True):
            print(r)
    """

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        # 延迟发现迁移：避免在没有任何迁移脚本的情况下报错
        self._migrations_cache: Optional[dict[int, type[Migration]]] = None

    # ------------------------------------------------------------------
    # 元数据表管理
    # ------------------------------------------------------------------

    def ensure_schema_migrations_table(self) -> None:
        """创建 schema_migrations 表（如不存在）。

        幂等：重复调用无副作用。
        """
        self.conn.execute(_SCHEMA_MIGRATIONS_DDL)
        self.conn.commit()

    def bootstrap_legacy_schema(self) -> bool:
        """兼容旧库：若 ``PRAGMA user_version >= 1`` 但 ``schema_migrations`` 表为空，
        插入一条 "v1 已应用" 的占位记录。

        返回 ``True`` 表示执行了 bootstrap，``False`` 表示无需处理。

        调用前置条件：``schema_migrations`` 表已存在。
        """
        cursor = self.conn.execute("PRAGMA user_version")
        user_version = cursor.fetchone()[0]

        if user_version < 1:
            return False

        cursor = self.conn.execute(
            "SELECT COUNT(*) FROM schema_migrations WHERE version >= 1"
        )
        existing_count = cursor.fetchone()[0]

        if existing_count > 0:
            # 已有正式记录，无需 bootstrap
            return False

        # 旧库 user_version >= 1 但 schema_migrations 表无记录
        # 假设 v1（initial_schema）已应用，插入占位记录
        registered = self._get_migrations()
        v1_cls = registered.get(1)
        v1_name = v1_cls.name if v1_cls else "initial_schema"
        # 注意：旧库的 v1 源码可能与当前版本不同，使用占位 checksum
        self.conn.execute(
            "INSERT OR IGNORE INTO schema_migrations(version, name, checksum) "
            "VALUES(1, ?, ?)",
            (v1_name, _LEGACY_CHECKSUM_PLACEHOLDER),
        )
        self.conn.commit()
        logger.info(
            f"检测到旧库 (PRAGMA user_version={user_version})，"
            f"已为 v1 在 schema_migrations 表插入占位记录"
        )
        return True

    # ------------------------------------------------------------------
    # 查询状态
    # ------------------------------------------------------------------

    def status(self) -> dict:
        """返回迁移状态快照。

        返回字典结构::

            {
                "current_version": int,        # 已应用的最大版本号（0 表示全新库）
                "latest_version": int,         # 注册的最大版本号
                "pending": [int, ...],        # 待应用的版本号列表（升序）
                "applied": [                   # 已应用的迁移（按 version 升序）
                    {"version": 1, "name": ..., "checksum": ..., "applied_at": ...},
                    ...
                ],
                "is_latest": bool,            # current_version >= latest_version
            }
        """
        registered = self._get_migrations()
        applied_rows = self.conn.execute(
            "SELECT version, name, checksum, applied_at "
            "FROM schema_migrations ORDER BY version"
        ).fetchall()
        applied_versions = {row[0] for row in applied_rows}

        latest_version = max(registered.keys()) if registered else 0
        current_version = max(applied_versions) if applied_versions else 0

        pending = sorted(
            v for v in registered.keys() if v not in applied_versions
        )

        return {
            "current_version": current_version,
            "latest_version": latest_version,
            "pending": pending,
            "applied": [
                {
                    "version": row[0],
                    "name": row[1],
                    "checksum": row[2],
                    "applied_at": row[3],
                }
                for row in applied_rows
            ],
            "is_latest": current_version >= latest_version,
        }

    # ------------------------------------------------------------------
    # 升级
    # ------------------------------------------------------------------

    def upgrade(self, dry_run: bool = False) -> list[MigrationResult]:
        """应用所有未执行的迁移，升级到最新版本。

        参数:
            dry_run: ``True`` 时仅打印将要执行的操作，不实际执行 SQL，不写元数据表

        返回每个迁移的执行结果列表（按 version 升序）。

        失败处理：
            - 任一迁移抛出异常 → 该迁移所在事务回滚 → ``MigrationResult.success=False``
            - 后续迁移不再执行（避免跳版本导致数据不一致）
            - 已成功应用的迁移不会回滚（各自在独立事务中）
            - 函数返回所有已尝试的迁移结果，调用方可据 ``success`` 判断是否完整成功
        """
        registered = self._get_migrations()
        applied_versions = self._get_applied_versions()
        pending = sorted(
            v for v in registered.keys() if v not in applied_versions
        )

        if not pending:
            logger.debug("无待应用的迁移，已是最新版本")
            return []

        results: list[MigrationResult] = []
        for version in pending:
            migration_cls = registered[version]
            result = self._apply_migration(migration_cls, dry_run=dry_run)
            results.append(result)
            if not result.success:
                logger.error(
                    f"迁移 v{version}（{migration_cls.name}）失败，停止后续迁移: "
                    f"{result.error}"
                )
                break

        return results

    # ------------------------------------------------------------------
    # 回滚
    # ------------------------------------------------------------------

    def downgrade(self, to_version: int, dry_run: bool = False) -> list[MigrationResult]:
        """回滚到指定版本（不包含 ``to_version``）。

        例如当前版本为 3，``downgrade(to_version=1)`` 会依次执行 v3.down()、v2.down()，
        最终停留在 v1。

        参数:
            to_version: 目标版本号（保留此版本及更低）
            dry_run: ``True`` 时仅打印，不实际执行

        失败处理同 ``upgrade``：单个失败则停止后续回滚，已执行的不可恢复。

        注意：
            - 不支持跳版本回滚（必须按版本逆序逐个 down）
            - 不支持回滚 v1（initial_schema 不应 down，避免删除所有数据）
            - 迁移未实现 ``down`` 方法时报错
        """
        if to_version < 0:
            raise ValueError("to_version 不能为负数")

        registered = self._get_migrations()
        applied_versions = self._get_applied_versions()

        # 收集需要回滚的版本（> to_version 且已应用），按版本逆序
        to_rollback = sorted(
            (v for v in applied_versions if v > to_version),
            reverse=True,
        )

        if not to_rollback:
            logger.debug(f"无需回滚，当前版本已 <= {to_version}")
            return []

        results: list[MigrationResult] = []
        for version in to_rollback:
            migration_cls = registered.get(version)
            if migration_cls is None:
                err = MigrationResult(
                    version=version,
                    name="(missing)",
                    success=False,
                    error=f"迁移 v{version} 未注册，无法回滚",
                    dry_run=dry_run,
                )
                results.append(err)
                break

            result = self._rollback_migration(migration_cls, dry_run=dry_run)
            results.append(result)
            if not result.success:
                logger.error(
                    f"回滚 v{version}（{migration_cls.name}）失败，停止后续回滚: "
                    f"{result.error}"
                )
                break

        return results

    # ------------------------------------------------------------------
    # 创建迁移骨架
    # ------------------------------------------------------------------

    @staticmethod
    def create_migration_skeleton(name: str, versions_dir: str) -> str:
        """生成新迁移脚本文件路径（仅返回路径，不实际写入文件）。

        参数:
            name: 迁移名称（短横线或下划线分隔，如 ``add_user_email``）
            versions_dir: versions/ 目录的绝对路径

        返回: 新迁移脚本的完整文件路径

        文件名规则：
            - 取下一个版本号（``len(已注册)+1``）
            - 格式 ``v00X_{name}.py``（如 ``v003_add_user_email.py``）
        """
        import os

        registered = get_registered_migrations()
        next_version = max(registered.keys()) + 1 if registered else 1

        # 清理名称：仅保留字母数字/下划线
        safe_name = "".join(
            c if (c.isalnum() or c == "_") else "_" for c in name
        ).strip("_").lower()

        if not safe_name:
            raise ValueError(f"迁移名称无效: {name!r}")

        filename = f"v{next_version:03d}_{safe_name}.py"
        return os.path.join(versions_dir, filename)

    # ------------------------------------------------------------------
    # 内部工具
    # ------------------------------------------------------------------

    def _get_migrations(self) -> dict[int, type[Migration]]:
        """延迟发现迁移脚本并缓存。"""
        if self._migrations_cache is None:
            try:
                discover_migrations()
            except Exception as e:
                logger.warning(f"发现迁移脚本失败，将使用空注册表: {e}")
            self._migrations_cache = get_registered_migrations()
        return self._migrations_cache

    def _get_applied_versions(self) -> set[int]:
        """从 schema_migrations 表读取已应用的版本号集合。"""
        rows = self.conn.execute(
            "SELECT version FROM schema_migrations"
        ).fetchall()
        return {row[0] for row in rows}

    def _apply_migration(
        self,
        migration_cls: type[Migration],
        dry_run: bool,
    ) -> MigrationResult:
        """执行单个迁移的 up()，在独立事务中提交。

        dry_run 模式下不实际执行 SQL，仅打印将要执行的操作。
        """
        migration = migration_cls()
        started = time.time()
        logger.info(
            f"{'[DRY-RUN] ' if dry_run else ''}应用迁移 v{migration.version}: "
            f"{migration.name}"
        )

        if dry_run:
            return MigrationResult(
                version=migration.version,
                name=migration.name,
                success=True,
                duration_sec=time.time() - started,
                dry_run=True,
            )

        try:
            # 在独立事务中执行迁移 + 写元数据
            # 注意：sqlite3 默认 isolation_level 非空时，execute 即自动 BEGIN
            # 显式 BEGIN 可确保所有操作在同一事务
            self.conn.execute("BEGIN")
            try:
                migration.up(self.conn)
                # 写元数据
                self.conn.execute(
                    "INSERT INTO schema_migrations(version, name, checksum) "
                    "VALUES(?, ?, ?)",
                    (migration.version, migration.name, migration.checksum),
                )
                self.conn.commit()
            except Exception:
                self.conn.rollback()
                raise
        except Exception as e:
            logger.exception(f"迁移 v{migration.version} 失败")
            return MigrationResult(
                version=migration.version,
                name=migration.name,
                success=False,
                duration_sec=time.time() - started,
                error=str(e),
            )

        # 同步 PRAGMA user_version（底层兜底版本号）
        try:
            self.conn.execute(
                f"PRAGMA user_version = {migration.version}"
            )
        except sqlite3.OperationalError as e:
            logger.warning(f"更新 PRAGMA user_version 失败（可忽略）: {e}")

        return MigrationResult(
            version=migration.version,
            name=migration.name,
            success=True,
            duration_sec=time.time() - started,
        )

    def _rollback_migration(
        self,
        migration_cls: type[Migration],
        dry_run: bool,
    ) -> MigrationResult:
        """执行单个迁移的 down()，在独立事务中提交。"""
        migration = migration_cls()
        started = time.time()
        logger.info(
            f"{'[DRY-RUN] ' if dry_run else ''}回滚迁移 v{migration.version}: "
            f"{migration.name}"
        )

        if dry_run:
            return MigrationResult(
                version=migration.version,
                name=migration.name,
                success=True,
                duration_sec=time.time() - started,
                dry_run=True,
            )

        try:
            self.conn.execute("BEGIN")
            try:
                migration.down(self.conn)
                # 删除元数据记录
                self.conn.execute(
                    "DELETE FROM schema_migrations WHERE version = ?",
                    (migration.version,),
                )
                self.conn.commit()
            except Exception:
                self.conn.rollback()
                raise
        except NotImplementedError as e:
            return MigrationResult(
                version=migration.version,
                name=migration.name,
                success=False,
                duration_sec=time.time() - started,
                error=str(e),
            )
        except Exception as e:
            logger.exception(f"回滚 v{migration.version} 失败")
            return MigrationResult(
                version=migration.version,
                name=migration.name,
                success=False,
                duration_sec=time.time() - started,
                error=str(e),
            )

        # 同步 PRAGMA user_version
        try:
            new_version = migration.version - 1
            self.conn.execute(f"PRAGMA user_version = {new_version}")
        except sqlite3.OperationalError as e:
            logger.warning(f"更新 PRAGMA user_version 失败（可忽略）: {e}")

        return MigrationResult(
            version=migration.version,
            name=migration.name,
            success=True,
            duration_sec=time.time() - started,
        )


__all__ = ["MigrationRunner"]
