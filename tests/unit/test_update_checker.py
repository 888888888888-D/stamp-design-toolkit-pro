#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""UpdateChecker 单元测试。

覆盖范围:
    - check_update: 版本检查（本地 version.json 存在/缺失/损坏）
    - get_current_version: 当前版本号
    - _compare_versions: 版本号比较（多段/不等长/异常输入）
    - _get_release_notes: 发布说明
"""

from __future__ import annotations

import json
import os

import pytest

from backend.update_checker import UpdateChecker
from core.app_paths import get_resource_path


@pytest.fixture
def checker():
    """每个测试用例独享的 UpdateChecker 实例（无状态）。"""
    return UpdateChecker()


# ==================== get_current_version ====================

class TestGetCurrentVersion:
    """当前版本号。"""

    def test_returns_constant(self, checker):
        assert checker.get_current_version() == "2.0.0"

    def test_version_is_three_segment(self, checker):
        """版本号应是 X.Y.Z 三段格式。"""
        parts = checker.get_current_version().split(".")
        assert len(parts) == 3
        for p in parts:
            assert p.isdigit()


# ==================== _compare_versions ====================

class TestCompareVersions:
    """版本号比较。"""

    def test_equal_versions(self, checker):
        assert checker._compare_versions("2.0.0", "2.0.0") == 0

    def test_higher_major(self, checker):
        assert checker._compare_versions("3.0.0", "2.0.0") == 1

    def test_lower_major(self, checker):
        assert checker._compare_versions("1.0.0", "2.0.0") == -1

    def test_higher_minor(self, checker):
        assert checker._compare_versions("2.1.0", "2.0.0") == 1

    def test_higher_patch(self, checker):
        assert checker._compare_versions("2.0.1", "2.0.0") == 1

    def test_unequal_segments_pads_with_zero(self, checker):
        """不等长版本号应补 0 比较。"""
        assert checker._compare_versions("2.0", "2.0.0") == 0
        assert checker._compare_versions("2.1", "2.0.0") == 1
        assert checker._compare_versions("2", "2.0.0") == 0

    def test_longer_version_higher(self, checker):
        """更长版本号且非零段应大于较短版本号。"""
        assert checker._compare_versions("2.0.0.1", "2.0.0") == 1

    def test_invalid_version_returns_zero(self, checker):
        """非数字版本段应返回 0（视为相等）。"""
        assert checker._compare_versions("abc", "2.0.0") == 0
        assert checker._compare_versions("2.x.0", "2.0.0") == 0

    def test_none_input_returns_zero(self, checker):
        assert checker._compare_versions(None, "2.0.0") == 0


# ==================== check_update ====================

class TestCheckUpdate:
    """更新检查。"""

    def test_no_version_file_returns_current(self, checker, tmp_path, monkeypatch):
        """version.json 不存在时应返回当前版本，has_update=False。"""
        monkeypatch.setattr(
            "backend.update_checker.get_resource_path",
            lambda *a, **kw: str(tmp_path / "nonexistent_version.json")
        )
        result = checker.check_update()
        assert result["current_version"] == "2.0.0"
        assert result["latest_version"] == "2.0.0"
        assert result["has_update"] is False
        assert result["last_check"] is not None
        assert result["update_url"] is not None

    def test_same_version_no_update(self, checker, tmp_path, monkeypatch):
        """version.json 版本与当前相同时应返回 has_update=False。"""
        version_file = tmp_path / "version.json"
        version_file.write_text(json.dumps({"latest_version": "2.0.0"}), encoding="utf-8")
        monkeypatch.setattr(
            "backend.update_checker.get_resource_path",
            lambda *a, **kw: str(version_file)
        )
        result = checker.check_update()
        assert result["has_update"] is False
        assert result["release_notes"] == ""

    def test_higher_version_has_update(self, checker, tmp_path, monkeypatch):
        """version.json 版本更高时应返回 has_update=True 并附发布说明。"""
        version_file = tmp_path / "version.json"
        version_file.write_text(json.dumps({"latest_version": "2.1.0"}), encoding="utf-8")
        monkeypatch.setattr(
            "backend.update_checker.get_resource_path",
            lambda *a, **kw: str(version_file)
        )
        result = checker.check_update()
        assert result["has_update"] is True
        assert result["latest_version"] == "2.1.0"
        assert result["release_notes"] != ""

    def test_lower_version_no_update(self, checker, tmp_path, monkeypatch):
        """version.json 版本更低时应返回 has_update=False。"""
        version_file = tmp_path / "version.json"
        version_file.write_text(json.dumps({"latest_version": "1.9.0"}), encoding="utf-8")
        monkeypatch.setattr(
            "backend.update_checker.get_resource_path",
            lambda *a, **kw: str(version_file)
        )
        result = checker.check_update()
        assert result["has_update"] is False

    def test_corrupted_version_file_returns_current(self, checker, tmp_path, monkeypatch):
        """version.json 损坏（非法 JSON）时应回退到当前版本。"""
        version_file = tmp_path / "version.json"
        version_file.write_text("not a valid json {{{", encoding="utf-8")
        monkeypatch.setattr(
            "backend.update_checker.get_resource_path",
            lambda *a, **kw: str(version_file)
        )
        result = checker.check_update()
        assert result["latest_version"] == "2.0.0"
        assert result["has_update"] is False

    def test_version_file_missing_latest_version_field(self, checker, tmp_path, monkeypatch):
        """version.json 缺少 latest_version 字段时应回退到当前版本。"""
        version_file = tmp_path / "version.json"
        version_file.write_text(json.dumps({"other_field": "value"}), encoding="utf-8")
        monkeypatch.setattr(
            "backend.update_checker.get_resource_path",
            lambda *a, **kw: str(version_file)
        )
        result = checker.check_update()
        assert result["latest_version"] == "2.0.0"

    def test_updates_last_check_timestamp(self, checker, tmp_path, monkeypatch):
        """check_update 应更新 _last_check 时间戳。"""
        monkeypatch.setattr(
            "backend.update_checker.get_resource_path",
            lambda *a, **kw: str(tmp_path / "nonexistent.json")
        )
        assert checker._last_check is None
        checker.check_update()
        assert checker._last_check is not None

    def test_updates_latest_version_attribute(self, checker, tmp_path, monkeypatch):
        """check_update 应更新 _latest_version 属性。"""
        version_file = tmp_path / "version.json"
        version_file.write_text(json.dumps({"latest_version": "3.0.0"}), encoding="utf-8")
        monkeypatch.setattr(
            "backend.update_checker.get_resource_path",
            lambda *a, **kw: str(version_file)
        )
        assert checker._latest_version is None
        checker.check_update()
        assert checker._latest_version == "3.0.0"


# ==================== _get_release_notes ====================

class TestGetReleaseNotes:
    """发布说明。"""

    def test_returns_non_empty_string(self, checker):
        notes = checker._get_release_notes()
        assert isinstance(notes, str)
        assert len(notes) > 0
