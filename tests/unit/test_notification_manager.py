#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NotificationManager 单元测试。

覆盖范围（P1 - 用户通知关键模块）:
    - send_notification: 成功发送、级别校验、空标题/内容处理
    - get_notifications: 按用户/未读筛选、limit 限制、排序
    - mark_as_read: 标记单条已读、不存在 ID 处理
    - mark_all_read: 批量标记、计数返回
    - delete_notification: 删除通知
    - get_unread_count: 未读数量统计
"""

from __future__ import annotations

import pytest

from backend.notification_manager import NotificationManager


@pytest.fixture
def mgr(fresh_db):
    """每个测试用例独享的 NotificationManager 实例（绑定 fresh_db 单例）。"""
    return NotificationManager()


# ==================== send_notification ====================

class TestSendNotification:
    """通知发送。"""

    def test_send_success_returns_metadata(self, mgr):
        result = mgr.send_notification(
            user_id=1, title="测试通知", message="这是一条测试消息", level="info"
        )
        assert "error" not in result
        assert result["id"] > 0
        assert result["user_id"] == 1
        assert result["title"] == "测试通知"
        assert result["level"] == "info"
        assert "sent_at" in result

    def test_send_with_default_level(self, mgr):
        """不指定 level 时默认 info。"""
        result = mgr.send_notification(1, "标题", "内容")
        assert result["level"] == "info"

    def test_send_invalid_level_falls_back_to_info(self, mgr):
        """无效 level 应回退为 info（不报错）。"""
        result = mgr.send_notification(1, "标题", "内容", level="invalid_level")
        assert result["level"] == "info"

    def test_send_all_valid_levels(self, mgr):
        """所有合法级别都应被正确保存。"""
        for level in ("info", "warning", "error", "success"):
            result = mgr.send_notification(1, f"标题_{level}", "内容", level=level)
            assert result["level"] == level

    def test_send_to_different_users(self, mgr):
        r1 = mgr.send_notification(1, "用户1", "内容1")
        r2 = mgr.send_notification(2, "用户2", "内容2")
        assert r1["user_id"] == 1
        assert r2["user_id"] == 2
        assert r1["id"] != r2["id"]


# ==================== get_notifications ====================

class TestGetNotifications:
    """通知查询。"""

    def test_empty_returns_empty_list(self, mgr):
        """无通知时应返回空列表。"""
        assert mgr.get_notifications(user_id=1) == []

    def test_returns_all_for_user(self, mgr):
        mgr.send_notification(1, "通知1", "内容1")
        mgr.send_notification(1, "通知2", "内容2")
        result = mgr.get_notifications(user_id=1)
        assert len(result) == 2

    def test_filters_by_user_id(self, mgr):
        """应只返回指定用户的通知。"""
        mgr.send_notification(1, "用户1", "内容")
        mgr.send_notification(2, "用户2", "内容")
        result = mgr.get_notifications(user_id=1)
        assert len(result) == 1
        assert result[0]["user_id"] == 1

    def test_unread_only_filter(self, mgr):
        """unread_only=True 应只返回未读通知。"""
        r1 = mgr.send_notification(1, "未读", "内容")
        r2 = mgr.send_notification(1, "将标记已读", "内容")
        mgr.mark_as_read(r2["id"])

        result = mgr.get_notifications(user_id=1, unread_only=True)
        assert len(result) == 1
        assert result[0]["id"] == r1["id"]

    def test_limit_constraint(self, mgr):
        """limit 应限制返回数量。"""
        for i in range(10):
            mgr.send_notification(1, f"通知{i}", "内容")
        result = mgr.get_notifications(user_id=1, limit=3)
        assert len(result) == 3

    def test_sorted_by_created_at_descending(self, mgr):
        """应按 created_at 倒序排列（最新在前）。"""
        import time
        r1 = mgr.send_notification(1, "第一条", "内容")
        time.sleep(0.05)
        r2 = mgr.send_notification(1, "第二条", "内容")

        result = mgr.get_notifications(user_id=1)
        # 第二条（更晚创建）应在前面
        assert result[0]["id"] == r2["id"]
        assert result[1]["id"] == r1["id"]

    def test_user_id_none_returns_all_users(self, mgr):
        """user_id=None 应返回所有用户的通知。"""
        mgr.send_notification(1, "用户1", "内容")
        mgr.send_notification(2, "用户2", "内容")
        result = mgr.get_notifications()
        assert len(result) == 2

    def test_returns_dict_rows(self, mgr):
        """返回的每条记录应是 dict（支持按列名访问）。"""
        mgr.send_notification(1, "标题", "内容")
        result = mgr.get_notifications(user_id=1)
        assert isinstance(result[0], dict)
        assert "title" in result[0]
        assert "message" in result[0]
        assert "level" in result[0]
        assert "is_read" in result[0]


# ==================== mark_as_read ====================

class TestMarkAsRead:
    """标记已读。"""

    def test_mark_single_success(self, mgr):
        r = mgr.send_notification(1, "标题", "内容")
        result = mgr.mark_as_read(r["id"])
        assert "error" not in result
        assert result["id"] == r["id"]
        assert "read_at" in result

        # 验证已写入数据库
        unread = mgr.get_notifications(user_id=1, unread_only=True)
        assert len(unread) == 0

    def test_mark_nonexistent_returns_error(self, mgr):
        """不存在的通知 ID 应返回 error。"""
        result = mgr.mark_as_read(999999)
        assert "error" in result
        assert "不存在" in result["error"]

    def test_mark_already_read_is_idempotent(self, mgr):
        """已读通知再次标记应保持幂等（SQLite rowcount 计匹配行，返回成功）。

        SQLite cursor.rowcount 对 UPDATE 返回匹配 WHERE 的行数，
        而非实际值发生变化的行数。因此重复标记已读通知仍返回成功，
        这是符合预期的幂等行为。
        """
        r = mgr.send_notification(1, "标题", "内容")
        first = mgr.mark_as_read(r["id"])
        assert "error" not in first

        second = mgr.mark_as_read(r["id"])
        # 幂等：重复标记不应报错
        assert "error" not in second
        assert second["id"] == r["id"]


# ==================== mark_all_read ====================

class TestMarkAllRead:
    """批量标记已读。"""

    def test_mark_all_success_returns_count(self, mgr):
        """应返回更新数量。"""
        mgr.send_notification(1, "通知1", "内容")
        mgr.send_notification(1, "通知2", "内容")
        mgr.send_notification(1, "通知3", "内容")

        result = mgr.mark_all_read(user_id=1)
        assert result["user_id"] == 1
        assert result["updated_count"] == 3
        assert "3" in result["message"]

        # 验证全部已读
        unread = mgr.get_notifications(user_id=1, unread_only=True)
        assert len(unread) == 0

    def test_mark_all_only_affects_target_user(self, mgr):
        """批量标记不应影响其他用户的通知。"""
        mgr.send_notification(1, "用户1", "内容")
        mgr.send_notification(2, "用户2", "内容")

        mgr.mark_all_read(user_id=1)

        # 用户2 应仍有未读
        unread_user2 = mgr.get_notifications(user_id=2, unread_only=True)
        assert len(unread_user2) == 1

    def test_mark_all_with_no_notifications(self, mgr):
        """无通知时返回 updated_count=0。"""
        result = mgr.mark_all_read(user_id=999)
        assert result["updated_count"] == 0

    def test_mark_all_skips_already_read(self, mgr):
        """已读通知不应计入 updated_count。"""
        r1 = mgr.send_notification(1, "未读", "内容")
        r2 = mgr.send_notification(1, "将已读", "内容")
        mgr.mark_as_read(r2["id"])

        result = mgr.mark_all_read(user_id=1)
        assert result["updated_count"] == 1


# ==================== delete_notification ====================

class TestDeleteNotification:
    """通知删除。"""

    def test_delete_success(self, mgr):
        r = mgr.send_notification(1, "标题", "内容")
        result = mgr.delete_notification(r["id"])
        assert result["id"] == r["id"]
        assert "已删除" in result["message"]

        # 验证已删除
        notifications = mgr.get_notifications(user_id=1)
        assert len(notifications) == 0

    def test_delete_nonexistent_silent_success(self, mgr):
        """删除不存在的通知应返回成功（DELETE 应幂等）。"""
        result = mgr.delete_notification(999999)
        assert "id" in result


# ==================== get_unread_count ====================

class TestGetUnreadCount:
    """未读数量统计。"""

    def test_zero_when_no_notifications(self, mgr):
        assert mgr.get_unread_count(user_id=1) == 0

    def test_count_unread(self, mgr):
        mgr.send_notification(1, "通知1", "内容")
        mgr.send_notification(1, "通知2", "内容")
        assert mgr.get_unread_count(user_id=1) == 2

    def test_count_excludes_read(self, mgr):
        r = mgr.send_notification(1, "标题", "内容")
        mgr.mark_as_read(r["id"])
        assert mgr.get_unread_count(user_id=1) == 0

    def test_count_filters_by_user(self, mgr):
        """应只统计指定用户的未读通知。"""
        mgr.send_notification(1, "用户1", "内容")
        mgr.send_notification(2, "用户2", "内容")
        assert mgr.get_unread_count(user_id=1) == 1
        assert mgr.get_unread_count(user_id=2) == 1

    def test_count_after_mark_all_read(self, mgr):
        mgr.send_notification(1, "通知1", "内容")
        mgr.send_notification(1, "通知2", "内容")
        mgr.mark_all_read(user_id=1)
        assert mgr.get_unread_count(user_id=1) == 0
