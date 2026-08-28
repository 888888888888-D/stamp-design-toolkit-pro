"""
HistoryRepoMixin：calculation_history 表的 CRUD 与统计。

从原 database.py 行 627-702 提取，方法签名与实现保持一致。

任务三增强：
    - 新增 ``get_calculation_history_paged``：返回带 total/total_pages 元数据的分页结果
    - 新增 ``get_calculation_history_iter``：迭代器批量处理历史数据
    - 现有 ``get_calculation_history`` 保持不变（向后兼容）
"""

from __future__ import annotations

import json

from .base import logger  # noqa: F401  保留 logger 引用，便于子类按需复用


class HistoryRepoMixin:
    """计算历史记录仓储。"""

    # ==================== 计算历史 CRUD ====================

    def save_calculation(self, calc_type: str, input_params: dict, results: dict) -> int:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO calculation_history (calc_type, input_params, results) VALUES (?, ?, ?)",
            (calc_type, json.dumps(input_params, ensure_ascii=False),
             json.dumps(results, ensure_ascii=False))
        )
        conn.commit()
        return cursor.lastrowid

    def get_calculation_history(self, calc_type: str = None, limit: int = 100, offset: int = 0) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        if calc_type:
            cursor.execute(
                "SELECT * FROM calculation_history WHERE calc_type = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (calc_type, limit, offset)
            )
        else:
            cursor.execute(
                "SELECT * FROM calculation_history ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (limit, offset)
            )
        rows = cursor.fetchall()
        result = []
        for row in rows:
            d = dict(row)
            d["input_params"] = self._safe_json_loads(d["input_params"], default={})  # 修正(P1-23)
            d["results"] = self._safe_json_loads(d["results"], default={})  # 修正(P1-23)
            result.append(d)
        return result

    def get_calculation_count(self, calc_type: str = None) -> int:
        conn = self._get_connection()
        cursor = conn.cursor()
        if calc_type:
            cursor.execute("SELECT COUNT(*) FROM calculation_history WHERE calc_type = ?", (calc_type,))
        else:
            cursor.execute("SELECT COUNT(*) FROM calculation_history")
        return cursor.fetchone()[0]

    def delete_calculation(self, calc_id: int) -> bool:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM calculation_history WHERE id = ?", (calc_id,))
        conn.commit()
        return cursor.rowcount > 0

    def clear_history(self, calc_type: str = None) -> int:
        conn = self._get_connection()
        cursor = conn.cursor()
        if calc_type:
            cursor.execute("DELETE FROM calculation_history WHERE calc_type = ?", (calc_type,))
        else:
            cursor.execute("DELETE FROM calculation_history")
        conn.commit()
        return cursor.rowcount

    def get_calc_statistics(self) -> dict:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT calc_type, COUNT(*) as cnt FROM calculation_history GROUP BY calc_type ORDER BY cnt DESC")
        rows = cursor.fetchall()
        by_type = {row["calc_type"]: row["cnt"] for row in rows}
        cursor.execute("SELECT COUNT(*) FROM calculation_history")
        total = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(DISTINCT date(created_at)) FROM calculation_history")
        active_days = cursor.fetchone()[0]
        return {
            "total_count": total,
            "by_type": by_type,
            "active_days": active_days
        }

    # ==================== 任务三：分页查询增强 ====================

    def get_calculation_history_paged(
        self,
        calc_type: str = None,
        page: int = 1,
        page_size: int = 20,
    ):
        """分页查询计算历史，返回带 total/total_pages 元数据的 Page 对象。

        与 ``get_calculation_history`` 的区别：
            - 返回 ``core.pagination.Page`` 对象，含 has_next/has_prev
            - 单独 COUNT 查询优化（避免 SELECT * 后再 len()）
            - 列表查询显式指定字段（避免 SELECT *）

        等价 SQL::

            -- 不指定 calc_type
            SELECT id, calc_type, input_params, results, created_at
              FROM calculation_history
              ORDER BY created_at DESC
              LIMIT ? OFFSET ?

            -- 指定 calc_type
            ... WHERE calc_type = ? ...
        """
        from core.pagination import Paginator

        conn = self._get_connection()
        if calc_type:
            paginator = Paginator(
                conn=conn,
                list_sql=(
                    "SELECT id, calc_type, input_params, results, created_at "
                    "FROM calculation_history "
                    "WHERE calc_type = ? "
                    "ORDER BY created_at DESC"
                ),
                count_sql=(
                    "SELECT COUNT(*) FROM calculation_history "
                    "WHERE calc_type = ?"
                ),
                params=(calc_type,),
                page_size=page_size,
            )
        else:
            paginator = Paginator(
                conn=conn,
                list_sql=(
                    "SELECT id, calc_type, input_params, results, created_at "
                    "FROM calculation_history "
                    "ORDER BY created_at DESC"
                ),
                count_sql="SELECT COUNT(*) FROM calculation_history",
                page_size=page_size,
            )
        page_obj = paginator.page(page)

        # 解析 JSON 字段（保持与 get_calculation_history 一致的处理）
        for item in page_obj.items:
            if "input_params" in item:
                item["input_params"] = self._safe_json_loads(item["input_params"], default={})
            if "results" in item:
                item["results"] = self._safe_json_loads(item["results"], default={})

        return page_obj

    def get_calculation_history_iter(
        self,
        calc_type: str = None,
        batch_size: int = 500,
    ):
        """迭代器：批量处理历史数据（用于统计/导出场景，避免一次性加载全部）。

        生成: 每次返回一个 batch 的 list[dict]，JSON 字段已解析

        用法::

            for batch in db.get_calculation_history_iter(calc_type="PUNCH_FORCE"):
                for record in batch:
                    process(record)
        """
        from core.pagination import Paginator

        conn = self._get_connection()
        if calc_type:
            paginator = Paginator(
                conn=conn,
                list_sql=(
                    "SELECT id, calc_type, input_params, results, created_at "
                    "FROM calculation_history "
                    "WHERE calc_type = ? "
                    "ORDER BY created_at ASC"
                ),
                count_sql=(
                    "SELECT COUNT(*) FROM calculation_history "
                    "WHERE calc_type = ?"
                ),
                params=(calc_type,),
                page_size=batch_size,
            )
        else:
            paginator = Paginator(
                conn=conn,
                list_sql=(
                    "SELECT id, calc_type, input_params, results, created_at "
                    "FROM calculation_history "
                    "ORDER BY created_at ASC"
                ),
                count_sql="SELECT COUNT(*) FROM calculation_history",
                page_size=batch_size,
            )

        for batch in paginator.iter_all():
            for item in batch:
                if "input_params" in item:
                    item["input_params"] = self._safe_json_loads(
                        item["input_params"], default={}
                    )
                if "results" in item:
                    item["results"] = self._safe_json_loads(item["results"], default={})
            yield batch
