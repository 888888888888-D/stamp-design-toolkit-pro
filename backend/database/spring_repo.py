"""
SpringRepoMixin：springs 表的 CRUD 与默认弹簧库初始化。

从原 database.py 行 862-923 提取，方法签名与实现保持一致。
"""

from __future__ import annotations

from .base import logger  # noqa: F401  保留 logger 引用，便于子类按需复用


class SpringRepoMixin:
    """弹簧库仓储。"""

    # ==================== 弹簧库 CRUD ====================

    def get_springs(self) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM springs ORDER BY outer_dia, wire_dia")
        return [dict(row) for row in cursor.fetchall()]

    def search_springs(self, keyword: str) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM springs WHERE description LIKE ?",
            (f"%{keyword}%",)
        )
        return [dict(row) for row in cursor.fetchall()]

    def add_spring(self, spring_data: dict) -> int:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO springs (wire_dia, outer_dia, free_len, stiffness, max_load, description)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (spring_data.get("wire_dia"), spring_data.get("outer_dia"),
             spring_data.get("free_len"), spring_data.get("stiffness"),
             spring_data.get("max_load"), spring_data.get("description"))
        )
        conn.commit()
        return cursor.lastrowid

    def delete_spring(self, spring_id: int) -> bool:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM springs WHERE id = ?", (spring_id,))
        conn.commit()
        return cursor.rowcount > 0

    def init_spring_library(self):
        """初始化默认矩形弹簧库（11 项），仅在表为空时插入。"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM springs")
        if cursor.fetchone()[0] > 0:
            return

        default_springs = [
            (0.5, 5.0, 25.0, 2.5, 50.0, "矩形弹簧 0.5×5×25"),
            (0.8, 6.0, 30.0, 4.0, 80.0, "矩形弹簧 0.8×6×30"),
            (1.0, 8.0, 40.0, 6.0, 120.0, "矩形弹簧 1.0×8×40"),
            (1.2, 10.0, 50.0, 8.0, 160.0, "矩形弹簧 1.2×10×50"),
            (1.5, 12.0, 60.0, 12.0, 240.0, "矩形弹簧 1.5×12×60"),
            (2.0, 16.0, 80.0, 20.0, 400.0, "矩形弹簧 2.0×16×80"),
            (2.5, 20.0, 100.0, 30.0, 600.0, "矩形弹簧 2.5×20×100"),
            (3.0, 25.0, 125.0, 45.0, 900.0, "矩形弹簧 3.0×25×125"),
            (3.5, 30.0, 150.0, 60.0, 1200.0, "矩形弹簧 3.5×30×150"),
            (4.0, 35.0, 175.0, 80.0, 1600.0, "矩形弹簧 4.0×35×175"),
            (5.0, 40.0, 200.0, 120.0, 2400.0, "矩形弹簧 5.0×40×200"),
        ]
        cursor.executemany(
            "INSERT INTO springs (wire_dia, outer_dia, free_len, stiffness, max_load, description) VALUES (?, ?, ?, ?, ?, ?)",
            default_springs
        )
        conn.commit()
