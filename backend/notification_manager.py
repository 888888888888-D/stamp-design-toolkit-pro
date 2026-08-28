"""
通知管理模块
提供通知的发送、获取和标记已读功能
"""

from datetime import datetime
from typing import Optional

from core.logger import logger


class NotificationManager:
    """通知管理器"""

    LEVELS = ["info", "warning", "error", "success"]

    def __init__(self):
        from backend.database import get_db
        self._db = get_db()

    def send_notification(self, user_id: int, title: str,
                          message: str, level: str = "info") -> dict:
        """发送通知

        Args:
            user_id: 用户ID
            title: 通知标题
            message: 通知内容
            level: 通知级别 (info/warning/error/success)

        Returns:
            发送结果
        """
        if level not in self.LEVELS:
            level = "info"

        conn = self._db.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """INSERT INTO notifications (user_id, title, message, level)
                   VALUES (?, ?, ?, ?)""",
                (user_id, title, message, level)
            )
            conn.commit()
            return {
                "id": cursor.lastrowid,
                "user_id": user_id,
                "title": title,
                "level": level,
                "message": "通知发送成功",
                "sent_at": datetime.now().isoformat()
            }
        except Exception:
            logger.exception("通知发送失败")
            return {"error": "通知发送失败，请稍后重试"}

    def get_notifications(self, user_id: int = None,
                          unread_only: bool = False,
                          limit: int = 50) -> list:
        """获取通知

        Args:
            user_id: 用户ID
            unread_only: 是否仅获取未读通知
            limit: 最大数量

        Returns:
            通知列表
        """
        conn = self._db.get_connection()
        cursor = conn.cursor()
        query = "SELECT * FROM notifications"
        conditions = []
        params = []

        if user_id is not None:
            conditions.append("user_id = ?")
            params.append(user_id)
        if unread_only:
            conditions.append("is_read = 0")

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        # 按 id DESC 排序（id 是自增主键，天然反映插入顺序；
        # created_at 是秒级粒度，同秒内创建的通知排序不稳定）
        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)

        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]

    def mark_as_read(self, notification_id: int) -> dict:
        """标记通知为已读

        Args:
            notification_id: 通知ID

        Returns:
            操作结果
        """
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE notifications SET is_read = 1 WHERE id = ?",
            (notification_id,)
        )
        conn.commit()
        return {
            "id": notification_id,
            "message": "通知已标记为已读",
            "read_at": datetime.now().isoformat()
        } if cursor.rowcount > 0 else {"error": "通知不存在"}

    def mark_all_read(self, user_id: int) -> dict:
        """标记所有通知为已读"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE notifications SET is_read = 1 WHERE user_id = ? AND is_read = 0",
            (user_id,)
        )
        conn.commit()
        return {
            "user_id": user_id,
            "updated_count": cursor.rowcount,
            "message": f"已标记{cursor.rowcount}条通知为已读"
        }

    def delete_notification(self, notification_id: int) -> dict:
        """删除通知"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM notifications WHERE id = ?", (notification_id,))
        conn.commit()
        return {"id": notification_id, "message": "通知已删除"}

    def get_unread_count(self, user_id: int) -> int:
        """获取未读通知数量"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM notifications WHERE user_id = ? AND is_read = 0",
            (user_id,)
        )
        return cursor.fetchone()[0]