"""
ChatRepoMixin：chat_messages / chat_sessions 表的 CRUD。

从原 database.py 行 925-994 提取，方法签名与实现保持一致。
"""

from __future__ import annotations

from datetime import datetime

from .base import logger  # noqa: F401  保留 logger 引用，便于子类按需复用


class ChatRepoMixin:
    """AI 聊天记录仓储。"""

    # ==================== 聊天记录 CRUD ====================

    def save_chat_message(self, session_id: str, role: str, content: str) -> int:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO chat_messages (session_id, role, content) VALUES (?, ?, ?)",
            (session_id, role, content)
        )
        cursor.execute(
            "UPDATE chat_sessions SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (session_id,)
        )
        conn.commit()
        return cursor.lastrowid

    def get_chat_history(self, session_id: str, limit: int = 100) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM chat_messages WHERE session_id = ? ORDER BY created_at ASC LIMIT ?",
            (session_id, limit)
        )
        return [dict(row) for row in cursor.fetchall()]

    def clear_chat_history(self, session_id: str) -> int:
        """删除指定会话的聊天记录。

        安全设计：session_id 必填——防止调用方意外传 None 时
        触发全表删除（清空全部请显式调用 clear_all_chat_history）。
        """
        if not session_id:
            return 0
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM chat_messages WHERE session_id = ?", (session_id,))
        conn.commit()
        return cursor.rowcount

    def clear_all_chat_history(self) -> int:
        """清空全部聊天记录（危险操作，需调用方显式调用）。"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM chat_messages")
        conn.commit()
        return cursor.rowcount

    def get_chat_sessions(self) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM chat_sessions ORDER BY updated_at DESC")
        return [dict(row) for row in cursor.fetchall()]

    def create_chat_session(self, session_id: str = None, title: str = "新对话") -> str:
        conn = self._get_connection()
        cursor = conn.cursor()
        if session_id is None:
            session_id = datetime.now().strftime("chat_%Y%m%d%H%M%S%f")
        cursor.execute(
            "INSERT OR IGNORE INTO chat_sessions (id, title) VALUES (?, ?)",
            (session_id, title)
        )
        conn.commit()
        return session_id

    def delete_chat_session(self, session_id: str) -> bool:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM chat_messages WHERE session_id = ?", (session_id,))
        cursor.execute("DELETE FROM chat_sessions WHERE id = ?", (session_id,))
        conn.commit()
        return cursor.rowcount > 0

    def rename_chat_session(self, session_id: str, title: str) -> bool:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE chat_sessions SET title = ?, updated_at = ? WHERE id = ?",
            (title, datetime.now().isoformat(), session_id)
        )
        conn.commit()
        return cursor.rowcount > 0
