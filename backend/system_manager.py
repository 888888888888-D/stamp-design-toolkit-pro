"""
系统管理模块
提供系统参数管理、操作日志管理功能
"""

from typing import Optional


class SystemManager:
    """系统管理器"""

    def __init__(self):
        from backend.database import get_db
        self._db = get_db()

    def get_system_params(self) -> dict:
        """获取所有系统参数"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM system_params")
        rows = cursor.fetchall()
        return {row["key"]: row["value"] for row in rows}

    def get_system_param(self, key: str, default: str = None) -> str:
        """获取单个系统参数"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM system_params WHERE key = ?", (key,))
        row = cursor.fetchone()
        return row["value"] if row else default

    def update_system_param(self, key: str, value: str) -> dict:
        """更新系统参数"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO system_params (key, value, updated_at)
               VALUES (?, ?, CURRENT_TIMESTAMP)
               ON CONFLICT(key) DO UPDATE SET value = ?, updated_at = CURRENT_TIMESTAMP""",
            (key, value, value)
        )
        conn.commit()
        return {"key": key, "value": value, "message": "参数更新成功"}

    def get_operation_logs(self, action: str = None,
                           limit: int = 100) -> list:
        """获取操作日志"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        if action:
            cursor.execute(
                "SELECT * FROM operation_logs WHERE action = ? ORDER BY created_at DESC LIMIT ?",
                (action, limit)
            )
        else:
            cursor.execute(
                "SELECT * FROM operation_logs ORDER BY created_at DESC LIMIT ?",
                (limit,)
            )
        return [dict(row) for row in cursor.fetchall()]

    def add_operation_log(self, action: str, detail: str = "") -> dict:
        """添加操作日志"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO operation_logs (action, detail) VALUES (?, ?)",
            (action, detail)
        )
        conn.commit()
        return {"id": cursor.lastrowid, "action": action, "message": "日志已记录"}

    def clear_operation_logs(self, before_date: str = None) -> int:
        """清除操作日志"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        if before_date:
            cursor.execute(
                "DELETE FROM operation_logs WHERE created_at < ?",
                (before_date,)
            )
        else:
            cursor.execute("DELETE FROM operation_logs")
        conn.commit()
        return cursor.rowcount