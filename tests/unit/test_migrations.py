#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""数据库迁移框架单元测试。

覆盖范围：
    - Migration 基类：__init_subclass__ 注册、版本冲突检测、checksum 自动计算
    - MigrationRunner：ensure_schema_migrations_table、bootstrap_legacy_schema、
      status、upgrade（含 dry-run）、downgrade
    - 事务原子性：迁移失败时回滚，元数据不写入
    - 旧库兼容：PRAGMA user_version=1 但无元数据表时自动 bootstrap
    - 幂等性：重复 upgrade 不重复执行
    - 版本号同步：迁移后 PRAGMA user_version 与元数据表一致
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

# 确保项目根目录在 sys.path
import sys
import os
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from backend.database.migrations.base import (
    Migration,
    MigrationResult,
    get_registered_migrations,
    _compute_checksum,
)
from backend.database.migrations.runner import (
    MigrationRunner,
    _SCHEMA_MIGRATIONS_DDL,
    _LEGACY_CHECKSUM_PLACEHOLDER,
)


# ==================== Fixtures ====================

@pytest.fixture
def fresh_conn(tmp_path):
    """返回一个全新的内存外 sqlite3 连接，每个测试独立。

    使用临时文件而非 :memory:，以便测试 WAL 模式与 PRAGMA user_version。
    """
    db_path = tmp_path / "test_migrations.db"
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys=ON")
    conn.row_factory = sqlite3.Row
    yield conn
    conn.close()


@pytest.fixture
def runner_with_table(fresh_conn):
    """返回已创建 schema_migrations 表的 MigrationRunner。"""
    runner = MigrationRunner(fresh_conn)
    runner.ensure_schema_migrations_table()
    return runner


# ==================== Migration 基类测试 ====================

class TestMigrationBase:
    """迁移基类与注册表机制。"""

    def test_subclass_auto_registered(self):
        """子类声明即自动注册到 _registry。"""
        # 使用动态创建子类，避免污染全局注册表
        class TestMigration(Migration):
            version = 9999
            name = "test_auto_register"

            def up(self, conn):
                pass

        registered = get_registered_migrations()
        assert 9999 in registered
        assert registered[9999] is TestMigration

        # 清理：手动从注册表移除
        del Migration._registry[9999]

    def test_subclass_must_have_version(self):
        """未设置 version 的子类应抛错。"""
        with pytest.raises(ValueError, match="必须设置 version > 0"):
            class _BadMigration(Migration):
                version = 0
                name = "bad"

                def up(self, conn):
                    pass

    def test_subclass_must_have_name(self):
        """未设置 name 的子类应抛错。"""
        with pytest.raises(ValueError, match="必须设置 name"):
            class _BadMigration(Migration):
                version = 9998
                name = ""

                def up(self, conn):
                    pass

    def test_version_conflict_raises(self):
        """重复版本号应抛错。"""
        class _First(Migration):
            version = 9997
            name = "first"

            def up(self, conn):
                pass

        with pytest.raises(ValueError, match="版本号冲突"):
            class _Second(Migration):
                version = 9997
                name = "second"

                def up(self, conn):
                    pass

        # 清理
        del Migration._registry[9997]

    def test_checksum_auto_computed(self):
        """未显式提供 checksum 时自动计算（基于 up/down 源码）。"""
        class _CkTest(Migration):
            version = 9996
            name = "checksum_test"

            def up(self, conn):
                conn.execute("CREATE TABLE test_ck (id INTEGER)")

        assert _CkTest.checksum
        assert len(_CkTest.checksum) == 16  # SHA256 前 16 位
        # 同一源码计算的 checksum 应稳定
        expected = _compute_checksum(_CkTest)
        assert _CkTest.checksum == expected

        # 清理
        del Migration._registry[9996]

    def test_migration_result_to_dict(self):
        """MigrationResult.to_dict() 应包含所有字段。"""
        r = MigrationResult(
            version=1, name="foo", success=True,
            duration_sec=0.123, error=None, dry_run=False,
        )
        d = r.to_dict()
        assert d == {
            "version": 1, "name": "foo", "success": True,
            "duration_sec": 0.123, "error": None, "dry_run": False,
        }


# ==================== MigrationRunner 基础功能 ====================

class TestRunnerBasic:
    """MigrationRunner 元数据表与状态查询。"""

    def test_ensure_schema_migrations_table_creates_table(self, fresh_conn):
        """首次调用应创建 schema_migrations 表。"""
        runner = MigrationRunner(fresh_conn)

        # 表不应存在
        rows = fresh_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name='schema_migrations'"
        ).fetchall()
        assert len(rows) == 0

        runner.ensure_schema_migrations_table()

        # 表应存在
        rows = fresh_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name='schema_migrations'"
        ).fetchall()
        assert len(rows) == 1

    def test_ensure_schema_migrations_table_idempotent(self, fresh_conn):
        """重复调用 ensure_schema_migrations_table 应无副作用。"""
        runner = MigrationRunner(fresh_conn)
        runner.ensure_schema_migrations_table()
        runner.ensure_schema_migrations_table()  # 不应抛错
        runner.ensure_schema_migrations_table()

        rows = fresh_conn.execute(
            "SELECT COUNT(*) FROM schema_migrations"
        ).fetchone()
        assert rows[0] == 0

    def test_status_empty_database(self, runner_with_table):
        """全新数据库（无任何已应用迁移）的 status 应反映空状态。"""
        status = runner_with_table.status()
        assert status["current_version"] == 0
        # latest_version 来自注册表，至少有 v1 和 v2
        assert status["latest_version"] >= 2
        assert status["is_latest"] is False
        assert 1 in status["pending"]
        assert 2 in status["pending"]
        assert status["applied"] == []


# ==================== Bootstrap 旧库兼容 ====================

class TestBootstrapLegacy:
    """旧库兼容机制（PRAGMA user_version=1 但无 schema_migrations 表）。"""

    def test_bootstrap_inserts_v1_placeholder_when_user_version_ge_1(
        self, fresh_conn
    ):
        """user_version>=1 但 schema_migrations 表为空时，bootstrap 应插入 v1 占位。"""
        # 模拟旧库：设置 user_version=1，不创建 schema_migrations 表
        fresh_conn.execute("PRAGMA user_version = 1")

        runner = MigrationRunner(fresh_conn)
        runner.ensure_schema_migrations_table()
        did_bootstrap = runner.bootstrap_legacy_schema()

        assert did_bootstrap is True
        rows = fresh_conn.execute(
            "SELECT version, name, checksum FROM schema_migrations "
            "WHERE version = 1"
        ).fetchone()
        assert rows is not None
        assert rows[0] == 1
        assert rows[2] == _LEGACY_CHECKSUM_PLACEHOLDER

    def test_bootstrap_no_op_when_user_version_zero(self, fresh_conn):
        """全新库（user_version=0）不需要 bootstrap。"""
        fresh_conn.execute("PRAGMA user_version = 0")

        runner = MigrationRunner(fresh_conn)
        runner.ensure_schema_migrations_table()
        did_bootstrap = runner.bootstrap_legacy_schema()

        assert did_bootstrap is False
        rows = fresh_conn.execute(
            "SELECT COUNT(*) FROM schema_migrations"
        ).fetchone()
        assert rows[0] == 0

    def test_bootstrap_no_op_when_already_has_records(self, fresh_conn):
        """schema_migrations 表已有正式记录时不应 bootstrap。"""
        fresh_conn.execute("PRAGMA user_version = 1")

        runner = MigrationRunner(fresh_conn)
        runner.ensure_schema_migrations_table()
        # 手动插入一条正式记录
        fresh_conn.execute(
            "INSERT INTO schema_migrations(version, name, checksum) "
            "VALUES(1, 'initial_schema', 'real_checksum_12345678')"
        )
        fresh_conn.commit()

        did_bootstrap = runner.bootstrap_legacy_schema()
        assert did_bootstrap is False
        # checksum 不应被覆盖为占位符
        row = fresh_conn.execute(
            "SELECT checksum FROM schema_migrations WHERE version = 1"
        ).fetchone()
        assert row[0] == "real_checksum_12345678"


# ==================== Upgrade 升级流程 ====================

class TestUpgrade:
    """upgrade 流程：执行、幂等、dry-run、失败回滚。"""

    def test_upgrade_applies_pending_migrations(self, runner_with_table):
        """upgrade 应应用所有待执行迁移，并写入元数据。"""
        results = runner_with_table.upgrade()

        # 应至少应用 v1 和 v2
        assert len(results) >= 2
        assert all(r.success for r in results)

        # 检查元数据表
        rows = runner_with_table.conn.execute(
            "SELECT version FROM schema_migrations ORDER BY version"
        ).fetchall()
        versions = [row[0] for row in rows]
        assert 1 in versions
        assert 2 in versions

    def test_upgrade_idempotent(self, runner_with_table):
        """重复 upgrade 不应重复执行已应用的迁移。"""
        runner_with_table.upgrade()
        results_second = runner_with_table.upgrade()

        assert results_second == []

    def test_upgrade_dry_run_does_not_write(self, runner_with_table):
        """dry-run 模式不应写入元数据表，也不应执行 SQL。"""
        results = runner_with_table.upgrade(dry_run=True)

        assert len(results) >= 2
        assert all(r.dry_run for r in results)
        assert all(r.success for r in results)

        # 元数据表应为空
        rows = runner_with_table.conn.execute(
            "SELECT COUNT(*) FROM schema_migrations"
        ).fetchone()
        assert rows[0] == 0

    def test_upgrade_syncs_user_version(self, runner_with_table):
        """迁移完成后应同步 PRAGMA user_version 到最新版本。"""
        runner_with_table.upgrade()

        # 获取已注册的最大版本号
        registered = get_registered_migrations()
        expected_version = max(registered.keys())

        cursor = runner_with_table.conn.execute("PRAGMA user_version")
        actual = cursor.fetchone()[0]
        assert actual == expected_version

    def test_upgrade_failure_rolls_back_transaction(self, fresh_conn):
        """迁移抛异常时事务应回滚，元数据不写入，后续迁移不执行。"""
        # 先应用已注册的 v1 / v2，避免干扰断言
        runner = MigrationRunner(fresh_conn)
        runner.ensure_schema_migrations_table()
        runner.upgrade()

        # 注册一个会成功的迁移 v10000（在失败的 v10001 之前）
        class _PriorMigration(Migration):
            version = 10000
            name = "prior"

            def up(self, conn):
                conn.execute("CREATE TABLE _prior_marker (id INTEGER)")

            def down(self, conn):
                pass

        # 注册一个会失败的迁移 v10001
        class _FailingMigration(Migration):
            version = 10001
            name = "failing_test"

            def up(self, conn):
                # 创建一个临时表用于检测回滚
                conn.execute("CREATE TABLE _failing_marker (id INTEGER)")
                # 然后抛错
                raise RuntimeError("故意失败")

            def down(self, conn):
                pass

        try:
            # 重置 runner 的迁移缓存，强制重新发现（包含刚注册的 v10000/v10001）
            runner._migrations_cache = None
            results = runner.upgrade()
            # 应只执行 v10000（成功）和 v10001（失败）
            assert len(results) == 2

            # v10000 应成功
            assert results[0].version == 10000
            assert results[0].success is True

            # v10001 应失败
            assert results[1].version == 10001
            assert results[1].success is False
            assert "故意失败" in results[1].error

            # 验证 v10001 的元数据未写入
            row = fresh_conn.execute(
                "SELECT COUNT(*) FROM schema_migrations WHERE version = 10001"
            ).fetchone()
            assert row[0] == 0

            # 验证 _failing_marker 表未创建（事务回滚）
            rows = fresh_conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name='_failing_marker'"
            ).fetchall()
            assert len(rows) == 0

            # 验证 v10000 的表已创建（独立事务）
            rows = fresh_conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name='_prior_marker'"
            ).fetchall()
            assert len(rows) == 1
        finally:
            # 清理注册表
            for v in (10000, 10001):
                Migration._registry.pop(v, None)


# ==================== Downgrade 回滚流程 ====================

class TestDowngrade:
    """downgrade 流程：执行、版本号同步、未实现 down 报错。"""

    def test_downgrade_to_version_removes_records(self, runner_with_table):
        """downgrade 应执行 down() 并删除元数据记录。"""
        # 先升级到最新
        runner_with_table.upgrade()
        # 再次确保有 v1 和 v2 应用记录
        status_before = runner_with_table.status()
        assert status_before["current_version"] >= 2

        # 回滚到 v1（保留 v1，回滚 v2）
        results = runner_with_table.downgrade(to_version=1)

        # 应至少回滚 v2
        assert len(results) >= 1
        assert all(r.success for r in results)

        # 元数据表 v2 应被删除
        status_after = runner_with_table.status()
        applied_versions = {row["version"] for row in status_after["applied"]}
        assert 1 in applied_versions
        assert 2 not in applied_versions

    def test_downgrade_syncs_user_version(self, runner_with_table):
        """回滚后 PRAGMA user_version 应为目标版本。"""
        runner_with_table.upgrade()
        runner_with_table.downgrade(to_version=1)

        cursor = runner_with_table.conn.execute("PRAGMA user_version")
        assert cursor.fetchone()[0] == 1

    def test_downgrade_no_op_when_already_below_target(self, runner_with_table):
        """当前版本已低于目标版本时，downgrade 应无操作。"""
        # 全新数据库，未应用任何迁移
        results = runner_with_table.downgrade(to_version=0)
        assert results == []

    def test_downgrade_dry_run(self, runner_with_table):
        """dry-run 模式回滚不应执行 SQL 也不删除元数据。"""
        runner_with_table.upgrade()
        results = runner_with_table.downgrade(to_version=1, dry_run=True)

        assert all(r.dry_run for r in results)
        # v2 元数据应仍存在
        status = runner_with_table.status()
        applied_versions = {row["version"] for row in status["applied"]}
        assert 2 in applied_versions


# ==================== Create Skeleton ====================

class TestCreateSkeleton:
    """create_migration_skeleton 静态方法。"""

    @pytest.fixture(autouse=True)
    def _ensure_known_registry_state(self):
        """确保 registry 处于已知状态（仅 v1, v2），使 next_version=3。

        修复测试隔离问题：单独运行时 registry 为空（next_version=1），
        全套运行时 registry 可能含 v1/v2/v3（next_version=4），导致期望值不稳定。
        本 fixture 保存原始 registry，清空后注册虚拟 v1/v2，测试后恢复原状。
        """
        saved_registry = dict(Migration._registry)
        Migration._registry.clear()

        # 注册虚拟 v1, v2（用 type() 动态创建子类，触发 __init_subclass__ 注册）
        for v in (1, 2):
            type(
                f"_TestSkeletonV{v}",
                (Migration,),
                {
                    "version": v,
                    "name": f"skeleton_fixture_v{v}",
                    "up": lambda self, conn: None,
                },
            )

        yield  # 运行测试

        # 恢复原始 registry，不影响其他测试
        Migration._registry.clear()
        Migration._registry.update(saved_registry)

    def test_create_returns_correct_path(self, tmp_path):
        """create 应返回基于下一个版本号的文件路径。"""
        # 由于已注册 v1 和 v2，下一个版本应为 v003
        filepath = MigrationRunner.create_migration_skeleton(
            "add_user_email", str(tmp_path)
        )

        assert filepath.endswith("v003_add_user_email.py")
        assert os.path.dirname(filepath) == str(tmp_path)

    def test_create_sanitizes_name(self, tmp_path):
        """非法字符应替换为下划线。"""
        filepath = MigrationRunner.create_migration_skeleton(
            "add user-email!!", str(tmp_path)
        )
        # 应得到 v003_add_user_email.py
        assert os.path.basename(filepath) == "v003_add_user_email.py"

    def test_create_invalid_name_raises(self, tmp_path):
        """全部为非法字符时应抛 ValueError。"""
        with pytest.raises(ValueError, match="迁移名称无效"):
            MigrationRunner.create_migration_skeleton("!!!", str(tmp_path))


# ==================== 集成测试：v1 + v2 应用 ====================

class TestV1V2Integration:
    """v1（初始 Schema）与 v2（索引）端到端应用。"""

    def test_upgrade_creates_all_tables_and_indexes(self, fresh_conn):
        """应用 v1 + v2 后应能查询到所有业务表与索引。"""
        runner = MigrationRunner(fresh_conn)
        runner.ensure_schema_migrations_table()
        results = runner.upgrade()

        assert all(r.success for r in results)
        assert len(results) >= 2  # v1 和 v2

        # 抽样验证关键业务表存在
        for table in (
            "calculation_history", "materials", "springs", "chat_messages",
            "users", "quotations", "terminal_material", "cad_block_lib",
            "skill_library", "backups", "operation_logs",
        ):
            row = fresh_conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                f"AND name='{table}'"
            ).fetchone()
            assert row is not None, f"表 {table} 未创建"

        # 抽样验证索引存在
        for idx in (
            "idx_calc_history_type_time", "idx_materials_category",
            "idx_quotations_status", "idx_users_username",
        ):
            row = fresh_conn.execute(
                "SELECT name FROM sqlite_master WHERE type='index' "
                f"AND name='{idx}'"
            ).fetchone()
            assert row is not None, f"索引 {idx} 未创建"

    def test_init_database_via_schema_mixin(self, isolated_appdata):
        """通过 Database.init_database() 应触发迁移框架并自动应用 v1+v2。"""
        # 重置单例
        from backend.database import Database
        Database._instance = None

        db = Database()
        db.init_database()

        conn = db.get_connection()

        # schema_migrations 表应存在且有 v1、v2 记录
        rows = conn.execute(
            "SELECT version FROM schema_migrations ORDER BY version"
        ).fetchall()
        versions = [row[0] for row in rows]
        assert 1 in versions
        assert 2 in versions

        # 业务表应可正常查询（不抛错）
        conn.execute("SELECT COUNT(*) FROM materials").fetchone()
        conn.execute("SELECT COUNT(*) FROM calculation_history").fetchone()

        db.close()
        Database._instance = None
