#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SystemManager 单元测试。

覆盖范围:
    - get_system_params / get_system_param: 系统参数读取
    - update_system_param: 参数更新（含 UPSERT 语义）
    - get_operation_logs / add_operation_log: 操作日志读写
    - clear_operation_logs: 日志清理（含按日期过滤）
"""

from __future__ import annotations

import pytest

from backend.system_manager import SystemManager


@pytest.fixture
def mgr(fresh_db):
    """每个测试用例独享的 SystemManager 实例（绑定 fresh_db 单例）。"""
    return SystemManager()


# ==================== 系统参数 ====================

class TestSystemParams:
    """系统参数 CRUD。"""

    def test_get_empty_params_returns_empty_dict(self, mgr):
        """无参数时应返回空 dict。"""
        assert mgr.get_system_params() == {}

    def test_get_nonexistent_param_returns_default(self, mgr):
        """不存在的参数应返回 default。"""
        assert mgr.get_system_param("nonexistent") is None
        assert mgr.get_system_param("nonexistent", default="fallback") == "fallback"

    def test_update_then_get(self, mgr):
        """更新后应能读取到新值。"""
        mgr.update_system_param("theme", "dark")
        assert mgr.get_system_param("theme") == "dark"

    def test_update_returns_metadata(self, mgr):
        result = mgr.update_system_param("theme", "dark")
        assert result["key"] == "theme"
        assert result["value"] == "dark"
        assert "更新成功" in result["message"]

    def test_update_is_upsert(self, mgr):
        """同一 key 多次更新应覆盖旧值（UPSERT 语义）。"""
        mgr.update_system_param("theme", "dark")
        mgr.update_system_param("theme", "light")
        assert mgr.get_system_param("theme") == "light"

    def test_get_all_params(self, mgr):
        mgr.update_system_param("theme", "dark")
        mgr.update_system_param("language", "zh-CN")
        params = mgr.get_system_params()
        assert params == {"theme": "dark", "language": "zh-CN"}

    def test_update_empty_value(self, mgr):
        """空字符串值应被允许。"""
        mgr.update_system_param("empty_key", "")
        assert mgr.get_system_param("empty_key") == ""


# ==================== 操作日志 ====================

class TestOperationLogs:
    """操作日志 CRUD。"""

    def test_get_empty_logs_returns_empty_list(self, mgr):
        assert mgr.get_operation_logs() == []

    def test_add_then_get(self, mgr):
        mgr.add_operation_log("login", "用户 admin 登录")
        logs = mgr.get_operation_logs()
        assert len(logs) == 1
        assert logs[0]["action"] == "login"
        assert logs[0]["detail"] == "用户 admin 登录"

    def test_add_returns_metadata(self, mgr):
        result = mgr.add_operation_log("logout", "用户登出")
        assert result["id"] > 0
        assert result["action"] == "logout"
        assert "已记录" in result["message"]

    def test_add_with_empty_detail(self, mgr):
        """不提供 detail 时应默认空字符串。"""
        mgr.add_operation_log("action_no_detail")
        logs = mgr.get_operation_logs()
        assert logs[0]["detail"] == ""

    def test_filter_by_action(self, mgr):
        """应能按 action 过滤日志。"""
        mgr.add_operation_log("login", "用户1登录")
        mgr.add_operation_log("logout", "用户1登出")
        mgr.add_operation_log("login", "用户2登录")

        login_logs = mgr.get_operation_logs(action="login")
        assert len(login_logs) == 2
        assert all(log["action"] == "login" for log in login_logs)

    def test_limit_constraint(self, mgr):
        """limit 应限制返回数量。"""
        for i in range(10):
            mgr.add_operation_log(f"action_{i}")
        logs = mgr.get_operation_logs(limit=3)
        assert len(logs) == 3

    def test_sorted_by_created_at_descending(self, mgr):
        """应按 created_at 倒序排列（最新在前）。"""
        mgr.add_operation_log("first", "第一条")
        mgr.add_operation_log("second", "第二条")

        logs = mgr.get_operation_logs()
        # 第二条（更晚创建）应在前面
        assert logs[0]["detail"] == "第二条"
        assert logs[1]["detail"] == "第一条"

    def test_returns_dict_rows(self, mgr):
        """返回的每条记录应是 dict。"""
        mgr.add_operation_log("login", "登录")
        logs = mgr.get_operation_logs()
        assert isinstance(logs[0], dict)
        assert "action" in logs[0]
        assert "detail" in logs[0]
        assert "created_at" in logs[0]


# ==================== 清理日志 ====================

class TestClearOperationLogs:
    """日志清理。"""

    def test_clear_all_returns_count(self, mgr):
        mgr.add_operation_log("a1", "d1")
        mgr.add_operation_log("a2", "d2")
        count = mgr.clear_operation_logs()
        assert count == 2
        assert mgr.get_operation_logs() == []

    def test_clear_empty_returns_zero(self, mgr):
        assert mgr.clear_operation_logs() == 0

    def test_clear_before_date(self, mgr):
        """按日期清理应只删除早于该日期的日志。"""
        mgr.add_operation_log("old", "旧日志")
        mgr.add_operation_log("new", "新日志")

        # 用未来日期清理（应删除全部）
        future = "2099-01-01 00:00:00"
        count = mgr.clear_operation_logs(before_date=future)
        assert count == 2

    def test_clear_with_far_future_date_removes_all(self, mgr):
        mgr.add_operation_log("a", "b")
        mgr.clear_operation_logs(before_date="2099-12-31")
        assert mgr.get_operation_logs() == []

    def test_clear_with_past_date_removes_none(self, mgr):
        """过去日期不应删除任何日志。"""
        mgr.add_operation_log("a", "b")
        count = mgr.clear_operation_logs(before_date="2000-01-01")
        assert count == 0
        assert len(mgr.get_operation_logs()) == 1
