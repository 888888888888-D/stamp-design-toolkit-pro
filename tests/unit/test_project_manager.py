#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ProjectManager 单元测试。

覆盖范围:
    - create_project: 创建项目（含异常处理）
    - update_project: 部分更新（使用 SQL 白名单 SET 子句）
    - delete_project: 删除项目
    - get_project / get_project_list: 查询
    - track_project_status: 状态统计
    - set_project_status: 状态校验与更新
"""

from __future__ import annotations

import pytest

from backend.project_manager import ProjectManager


@pytest.fixture
def mgr(fresh_db):
    return ProjectManager()


@pytest.fixture
def seeded_project(mgr):
    """创建一个测试项目并返回其 id。"""
    result = mgr.create_project("测试项目", "描述", "客户A")
    return result["id"]


# ==================== create_project ====================

class TestCreateProject:
    """项目创建。"""

    def test_create_success_returns_metadata(self, mgr):
        result = mgr.create_project("新项目", "项目描述", "客户A")
        assert "error" not in result
        assert result["id"] > 0
        assert result["name"] == "新项目"
        assert result["status"] == "active"
        assert "created_at" in result

    def test_create_with_defaults(self, mgr):
        """不提供 description/customer 时应使用空字符串。"""
        result = mgr.create_project("最小项目")
        assert "error" not in result
        # 验证可以读取
        project = mgr.get_project(result["id"])
        assert project["name"] == "最小项目"

    def test_create_multiple_projects(self, mgr):
        r1 = mgr.create_project("项目1")
        r2 = mgr.create_project("项目2")
        assert r1["id"] != r2["id"]


# ==================== get_project / get_project_list ====================

class TestGetProject:
    """项目查询。"""

    def test_get_existing_project(self, mgr, seeded_project):
        project = mgr.get_project(seeded_project)
        assert "error" not in project
        assert project["name"] == "测试项目"
        assert project["description"] == "描述"
        assert project["customer"] == "客户A"
        assert project["status"] == "active"

    def test_get_nonexistent_returns_error(self, mgr):
        result = mgr.get_project(999999)
        assert "error" in result
        assert "不存在" in result["error"]

    def test_get_project_list_empty(self, mgr):
        assert mgr.get_project_list() == []

    def test_get_project_list_returns_all(self, mgr):
        mgr.create_project("项目A")
        mgr.create_project("项目B")
        result = mgr.get_project_list()
        assert len(result) == 2

    def test_get_project_list_filter_by_status(self, mgr):
        """应能按状态过滤。"""
        r1 = mgr.create_project("活跃项目")
        r2 = mgr.create_project("将暂停")
        mgr.set_project_status(r2["id"], "paused")

        active_list = mgr.get_project_list(status="active")
        assert len(active_list) == 1
        assert active_list[0]["name"] == "活跃项目"

        paused_list = mgr.get_project_list(status="paused")
        assert len(paused_list) == 1
        assert paused_list[0]["name"] == "将暂停"

    def test_returns_dict_rows(self, mgr, seeded_project):
        project = mgr.get_project(seeded_project)
        assert isinstance(project, dict)


# ==================== update_project ====================

class TestUpdateProject:
    """项目更新。"""

    def test_update_single_field(self, mgr, seeded_project):
        result = mgr.update_project(seeded_project, {"name": "新名称"})
        assert result["id"] == seeded_project
        assert "更新成功" in result["message"]
        assert mgr.get_project(seeded_project)["name"] == "新名称"

    def test_update_multiple_fields(self, mgr, seeded_project):
        result = mgr.update_project(seeded_project, {
            "name": "新名", "description": "新描述", "customer": "新客户"
        })
        assert "error" not in result
        project = mgr.get_project(seeded_project)
        assert project["name"] == "新名"
        assert project["description"] == "新描述"
        assert project["customer"] == "新客户"

    def test_update_unknown_fields_ignored(self, mgr, seeded_project):
        """不在白名单的字段应被忽略。"""
        mgr.update_project(seeded_project, {"name": "OK", "malicious_field": "DROP TABLE"})
        project = mgr.get_project(seeded_project)
        assert project["name"] == "OK"
        assert "malicious_field" not in project

    def test_update_empty_data_returns_error(self, mgr, seeded_project):
        """空 data 应返回错误。"""
        result = mgr.update_project(seeded_project, {})
        assert "error" in result
        assert "没有要更新的字段" in result["error"]

    def test_update_nonexistent_project_silent_success(self, mgr):
        """更新不存在的项目应返回成功（UPDATE 0 行不报错）。"""
        result = mgr.update_project(999999, {"name": "x"})
        assert "error" not in result  # UPDATE 不存在的行不抛异常


# ==================== delete_project ====================

class TestDeleteProject:
    """项目删除。"""

    def test_delete_success(self, mgr, seeded_project):
        result = mgr.delete_project(seeded_project)
        assert result["id"] == seeded_project
        assert "已删除" in result["message"]
        # 验证已删除
        assert "error" in mgr.get_project(seeded_project)

    def test_delete_nonexistent_silent_success(self, mgr):
        """删除不存在的项目应返回成功（幂等）。"""
        result = mgr.delete_project(999999)
        assert "id" in result


# ==================== set_project_status ====================

class TestSetProjectStatus:
    """状态设置。"""

    def test_set_valid_status(self, mgr, seeded_project):
        for status in ["active", "paused", "completed", "cancelled"]:
            result = mgr.set_project_status(seeded_project, status)
            assert "error" not in result
            assert mgr.get_project(seeded_project)["status"] == status

    def test_invalid_status_rejected(self, mgr, seeded_project):
        result = mgr.set_project_status(seeded_project, "invalid_status")
        assert "error" in result
        assert "无效状态" in result["error"]
        assert "invalid_status" in result["error"]

    def test_invalid_status_message_lists_valid_options(self, mgr, seeded_project):
        """错误信息应列出所有合法状态。"""
        result = mgr.set_project_status(seeded_project, "bad")
        for s in ["active", "paused", "completed", "cancelled"]:
            assert s in result["error"]


# ==================== track_project_status ====================

class TestTrackProjectStatus:
    """项目状态跟踪。"""

    def test_track_single_project(self, mgr, seeded_project):
        result = mgr.track_project_status(seeded_project)
        assert "project" in result
        assert result["project"]["id"] == seeded_project

    def test_track_nonexistent_returns_error(self, mgr):
        result = mgr.track_project_status(999999)
        assert "error" in result

    def test_track_all_returns_summary(self, mgr):
        """不指定 id 时应返回汇总统计。"""
        mgr.create_project("项目1")
        mgr.create_project("项目2")
        mgr.create_project("项目3")
        r3 = mgr.create_project("项目4")
        mgr.set_project_status(r3["id"], "completed")

        result = mgr.track_project_status()
        assert result["total"] == 4
        assert result["active"] == 3
        assert result["completed"] == 1
        assert "tracked_at" in result
        assert "active" in result["by_status"]
        assert "completed" in result["by_status"]

    def test_track_all_empty(self, mgr):
        """无项目时应返回 total=0。"""
        result = mgr.track_project_status()
        assert result["total"] == 0
        assert result["active"] == 0
