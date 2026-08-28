#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BackupManager 单元测试。

覆盖范围（P0 - 数据安全关键模块）:
    - create_backup: 成功创建含 .db + .sha256 校验文件，记录入 backups 表
    - restore_backup: 成功恢复 + 完整性校验 + 路径穿越防护 + SHA256 篡改检测
    - list_backups: 排序返回，仅 .db 文件
    - delete_backup: 按 ID/路径删除 + 路径穿越防护 + 文件类型白名单
"""

from __future__ import annotations

import os
import sqlite3

import pytest

from backend.backup_manager import BackupManager, _compute_file_sha256


@pytest.fixture
def backup_mgr(fresh_db, tmp_path):
    """每个测试用例独享的 BackupManager 实例。

    使用 tmp_path 作为备份目录，确保隔离且便于断言文件状态。
    fresh_db 提供已初始化的 Database 单例（含 backups 表）。
    """
    backup_dir = str(tmp_path / "backups")
    return BackupManager(backup_dir=backup_dir)


@pytest.fixture
def seeded_db(fresh_db):
    """在数据库中插入一条测试数据，便于验证备份/恢复的内容正确性。

    使用 INSERT OR REPLACE 避免 Windows 上数据库状态泄漏导致的 UNIQUE 约束冲突
    （前一个测试的 sqlite3 连接可能未完全释放文件锁）。
    """
    conn = fresh_db.get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR REPLACE INTO materials (name, density, shear_strength, category) "
        "VALUES (?, ?, ?, ?)",
        ("BACKUP_TEST_MAT", 7.85, 350, "测试钢"),
    )
    conn.commit()
    yield fresh_db


# ==================== _compute_file_sha256 ====================

class TestComputeSha256:
    """SHA256 计算工具函数。"""

    def test_returns_hex_string(self, tmp_path):
        """应返回十六进制字符串。"""
        f = tmp_path / "test.txt"
        f.write_text("hello")
        h = _compute_file_sha256(str(f))
        assert isinstance(h, str)
        assert len(h) == 64  # SHA256 hex 长度

    def test_deterministic_for_same_content(self, tmp_path):
        """相同内容应返回相同哈希。"""
        f1 = tmp_path / "a.txt"
        f2 = tmp_path / "b.txt"
        f1.write_text("same content")
        f2.write_text("same content")
        assert _compute_file_sha256(str(f1)) == _compute_file_sha256(str(f2))

    def test_differs_for_different_content(self, tmp_path):
        """不同内容应返回不同哈希。"""
        f1 = tmp_path / "a.txt"
        f2 = tmp_path / "b.txt"
        f1.write_text("content A")
        f2.write_text("content B")
        assert _compute_file_sha256(str(f1)) != _compute_file_sha256(str(f2))


# ==================== create_backup ====================

class TestCreateBackup:
    """备份创建功能。"""

    def test_create_backup_success_returns_metadata(self, backup_mgr, seeded_db):
        """成功创建备份应返回含 id/backup_path/sha256 的元数据。"""
        result = backup_mgr.create_backup(description="测试备份")

        assert "error" not in result
        assert result["id"] > 0
        assert os.path.exists(result["backup_path"])
        assert result["file_size"] > 0
        assert result["description"] == "测试备份"
        assert result["sha256"] is not None
        assert len(result["sha256"]) == 64

    def test_create_backup_generates_db_and_sha256_files(self, backup_mgr, seeded_db):
        """备份应同时生成 .db 文件和 .sha256 校验文件。"""
        result = backup_mgr.create_backup()

        backup_path = result["backup_path"]
        assert backup_path.endswith(".db")
        assert os.path.exists(backup_path)

        sha256_path = backup_path + ".sha256"
        assert os.path.exists(sha256_path)
        # 校验文件内容应为哈希值
        with open(sha256_path, "r") as f:
            stored_sha = f.read().strip()
        assert stored_sha == result["sha256"]

    def test_create_backup_records_in_database(self, backup_mgr, seeded_db, fresh_db):
        """备份应在 backups 表中创建记录。"""
        result = backup_mgr.create_backup(description="DB记录测试")

        conn = fresh_db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM backups WHERE id = ?", (result["id"],))
        row = cursor.fetchone()
        assert row is not None
        assert row["backup_path"] == result["backup_path"]
        assert row["description"] == "DB记录测试"

    def test_create_backup_db_file_is_valid_sqlite(self, backup_mgr, seeded_db):
        """备份的 .db 文件应是有效的 SQLite 数据库，包含备份数据。"""
        result = backup_mgr.create_backup()
        backup_path = result["backup_path"]

        # 用独立连接验证备份内容
        with sqlite3.connect(backup_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM materials WHERE name = 'BACKUP_TEST_MAT'"
            )
            row = cursor.fetchone()
            assert row is not None
            assert row[0] == "BACKUP_TEST_MAT"

    def test_create_backup_without_description(self, backup_mgr, seeded_db):
        """不提供 description 时应成功创建，description 为空字符串。"""
        result = backup_mgr.create_backup()
        assert "error" not in result
        assert result["description"] == ""


# ==================== restore_backup ====================

class TestRestoreBackup:
    """备份恢复功能。"""

    def test_restore_success_returns_passed_integrity(self, backup_mgr, seeded_db):
        """成功恢复应返回 integrity_check='passed'。"""
        # 先创建备份
        create_result = backup_mgr.create_backup()
        backup_path = create_result["backup_path"]

        # 恢复
        result = backup_mgr.restore_backup(backup_path)
        assert "error" not in result
        assert result["integrity_check"] == "passed"
        assert result["backup_path"] == backup_path

    def test_restore_empty_path_returns_error(self, backup_mgr):
        """空路径应返回错误。"""
        result = backup_mgr.restore_backup("")
        assert "error" in result
        assert "不能为空" in result["error"]

    def test_restore_nonexistent_file_returns_error(self, backup_mgr):
        """不存在的备份文件应返回错误。"""
        fake_path = os.path.join(backup_mgr._backup_dir, "nonexistent.db")
        result = backup_mgr.restore_backup(fake_path)
        assert "error" in result
        assert "不存在" in result["error"]

    def test_restore_path_traversal_rejected(self, backup_mgr, tmp_path):
        """路径穿越攻击应被拒绝（backup_path 必须在备份目录内）。"""
        # 尝试指向备份目录外的文件
        outside_file = tmp_path / "outside.db"
        outside_file.write_text("fake")

        result = backup_mgr.restore_backup(str(outside_file))
        assert "error" in result
        assert "不合法" in result["error"]

    def test_restore_relative_path_traversal_rejected(self, backup_mgr):
        """相对路径穿越（../）应被拒绝。"""
        malicious_path = os.path.join(backup_mgr._backup_dir, "..", "evil.db")
        result = backup_mgr.restore_backup(malicious_path)
        assert "error" in result
        assert "不合法" in result["error"]

    def test_restore_sha256_mismatch_detected(self, backup_mgr, seeded_db):
        """SHA256 校验失败应拒绝恢复（文件被篡改或损坏）。"""
        # 创建备份
        create_result = backup_mgr.create_backup()
        backup_path = create_result["backup_path"]
        original_sha = create_result["sha256"]

        # 篡改备份文件内容（追加字节破坏哈希）
        with open(backup_path, "ab") as f:
            f.write(b"TAMPERED")

        # 验证哈希已改变
        assert _compute_file_sha256(backup_path) != original_sha

        # 恢复应失败
        result = backup_mgr.restore_backup(backup_path)
        assert "error" in result
        assert "SHA256" in result["error"]

    def test_restore_corrupted_db_rejected(self, backup_mgr, tmp_path):
        """SQLite 完整性检查失败的文件应被拒绝。"""
        # 创建一个假的 .db 文件（不是有效 SQLite 数据库）
        fake_db = backup_mgr._backup_dir + "/corrupted.db"
        with open(fake_db, "wb") as f:
            f.write(b"This is not a valid SQLite database file")

        result = backup_mgr.restore_backup(fake_db)
        assert "error" in result
        # 应报告完整性检查失败或损坏
        assert "损坏" in result["error"] or "失败" in result["error"]


# ==================== list_backups ====================

class TestListBackups:
    """备份列表功能。"""

    def test_empty_dir_returns_empty_list(self, backup_mgr):
        """空备份目录应返回空列表。"""
        assert backup_mgr.list_backups() == []

    def test_lists_only_db_files(self, backup_mgr, seeded_db):
        """应只列出 .db 文件，不含 .sha256 或其他文件。"""
        backup_mgr.create_backup()
        backups = backup_mgr.list_backups()
        assert len(backups) >= 1
        for b in backups:
            assert b["filename"].endswith(".db")
            assert "path" in b
            assert "size" in b
            assert "created_at" in b

    def test_sorted_by_created_at_descending(self, backup_mgr, seeded_db):
        """应按创建时间倒序排列（最新的在前）。"""
        import time
        b1 = backup_mgr.create_backup(description="first")
        time.sleep(0.1)  # 确保时间戳不同
        b2 = backup_mgr.create_backup(description="second")

        backups = backup_mgr.list_backups()
        # 第二个备份（更新）应在前面
        assert backups[0]["filename"] == os.path.basename(b2["backup_path"])
        assert backups[1]["filename"] == os.path.basename(b1["backup_path"])


# ==================== delete_backup ====================

class TestDeleteBackup:
    """备份删除功能。"""

    def test_delete_by_path_success(self, backup_mgr, seeded_db):
        """按路径删除应删除文件并返回成功。"""
        create_result = backup_mgr.create_backup()
        backup_path = create_result["backup_path"]
        assert os.path.exists(backup_path)

        result = backup_mgr.delete_backup(backup_path=backup_path)
        assert "error" not in result
        assert result["backup_path"] == backup_path
        assert not os.path.exists(backup_path)

    def test_delete_by_id_success(self, backup_mgr, seeded_db, fresh_db):
        """按 ID 删除应同时删除数据库记录和文件。"""
        create_result = backup_mgr.create_backup()
        backup_id = create_result["id"]
        backup_path = create_result["backup_path"]

        result = backup_mgr.delete_backup(backup_id=backup_id)
        assert "error" not in result

        # 文件应已删除
        assert not os.path.exists(backup_path)

        # 数据库记录应已删除
        conn = fresh_db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM backups WHERE id = ?", (backup_id,))
        assert cursor.fetchone() is None

    def test_delete_nonexistent_id_returns_error(self, backup_mgr, fresh_db):
        """删除不存在的 ID 应返回错误。"""
        result = backup_mgr.delete_backup(backup_id=999999)
        assert "error" in result
        assert "不存在" in result["error"]

    def test_delete_nonexistent_file_returns_error(self, backup_mgr):
        """删除不存在的文件应返回错误。"""
        fake_path = os.path.join(backup_mgr._backup_dir, "ghost.db")
        result = backup_mgr.delete_backup(backup_path=fake_path)
        assert "error" in result
        assert "不存在" in result["error"]

    def test_delete_path_traversal_rejected(self, backup_mgr, tmp_path):
        """路径穿越删除应被拒绝。"""
        outside_file = tmp_path / "outside.db"
        outside_file.write_text("sensitive data")

        result = backup_mgr.delete_backup(backup_path=str(outside_file))
        assert "error" in result
        assert "不合法" in result["error"]
        # 目标文件不应被删除
        assert outside_file.exists()

    def test_delete_non_db_file_rejected(self, backup_mgr):
        """文件类型白名单：不应允许删除非 .db/.sha256 文件。"""
        # 在备份目录内创建一个 .txt 文件
        txt_path = os.path.join(backup_mgr._backup_dir, "notes.txt")
        with open(txt_path, "w") as f:
            f.write("important notes")

        result = backup_mgr.delete_backup(backup_path=txt_path)
        assert "error" in result
        assert "仅允许" in result["error"]
        # 文件不应被删除
        assert os.path.exists(txt_path)

    def test_delete_without_id_or_path_returns_error(self, backup_mgr):
        """既不提供 ID 也不提供路径应返回错误。"""
        result = backup_mgr.delete_backup()
        assert "error" in result
        assert "backup_id" in result["error"] or "backup_path" in result["error"]

    def test_delete_sha256_file_allowed(self, backup_mgr, seeded_db):
        """应允许删除 .sha256 校验文件。"""
        create_result = backup_mgr.create_backup()
        sha256_path = create_result["backup_path"] + ".sha256"
        assert os.path.exists(sha256_path)

        result = backup_mgr.delete_backup(backup_path=sha256_path)
        assert "error" not in result
        assert not os.path.exists(sha256_path)
