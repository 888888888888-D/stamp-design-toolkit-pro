r"""通用分页查询封装（任务三优化点 4）。

设计目标：
    - **统一分页元数据**：返回 ``Page`` 对象含 items / total / page / page_size /
      total_pages / has_next / has_prev，前端无需单独请求 total
    - **COUNT 优化**：总数查询使用单独的 ``COUNT(*)``，避免 ``SELECT *`` 后 ``len()``
    - **避免 SELECT \***：列表查询通过 ``columns`` 参数指定字段，减少传输
    - **OFFSET 分页**：使用 SQLite 原生 ``LIMIT ? OFFSET ?``
    - **向后兼容**：现有方法签名不变，分页封装作为可选辅助

典型用法::

    from core.pagination import Paginator

    paginator = Paginator(
        conn,
        list_sql="SELECT id, name, category FROM materials ORDER BY name",
        count_sql="SELECT COUNT(*) FROM materials",
        page_size=20,
    )
    page = paginator.page(1)
    # page.items, page.total, page.total_pages, page.has_next, page.has_prev

    # 带条件查询
    paginator = Paginator(
        conn,
        list_sql="SELECT id, calc_type, created_at FROM calculation_history WHERE calc_type = ? ORDER BY created_at DESC",
        count_sql="SELECT COUNT(*) FROM calculation_history WHERE calc_type = ?",
        params=("PUNCH_FORCE",),
        page_size=10,
    )
    page = paginator.page(2)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Optional, Sequence

import sqlite3


logger = logging.getLogger(__name__)


@dataclass
class Page:
    """分页查询结果。

    字段:
        items: 当前页数据列表
        total: 符合条件的总记录数
        page: 当前页码（从 1 开始）
        page_size: 每页大小
        total_pages: 总页数
        has_next: 是否有下一页
        has_prev: 是否有上一页
    """

    items: list = field(default_factory=list)
    total: int = 0
    page: int = 1
    page_size: int = 20
    total_pages: int = 0
    has_next: bool = False
    has_prev: bool = False

    def to_dict(self) -> dict:
        """转换为字典（便于 JSON 序列化返回前端）。"""
        return {
            "items": self.items,
            "total": self.total,
            "page": self.page,
            "page_size": self.page_size,
            "total_pages": self.total_pages,
            "has_next": self.has_next,
            "has_prev": self.has_prev,
        }


class Paginator:
    """通用分页查询封装。

    参数:
        conn: sqlite3.Connection
        list_sql: 列表查询 SQL（必须包含 ``LIMIT ? OFFSET ?``，或本类自动追加）
        count_sql: 总数查询 SQL（必须返回单行单列 ``COUNT(*)``）
        params: 查询参数（list_sql 与 count_sql 共用，可为 None）
        page_size: 每页大小（默认 20）
        append_limit: 是否自动在 list_sql 末尾追加 ``LIMIT ? OFFSET ?``。
            设为 ``False`` 时需在 list_sql 中显式包含（用于复杂查询）

    约束:
        - ``list_sql`` 与 ``count_sql`` 必须使用相同的 WHERE 条件
        - ``params`` 必须以 tuple/list 形式传入，顺序与占位符一致
        - 页码从 1 开始，超出范围时返回空 items（不抛错）
    """

    def __init__(
        self,
        conn: sqlite3.Connection,
        list_sql: str,
        count_sql: str,
        params: Optional[Sequence] = None,
        page_size: int = 20,
        append_limit: bool = True,
    ) -> None:
        if page_size <= 0:
            raise ValueError(f"page_size 必须大于 0，实际: {page_size}")

        self.conn = conn
        self.params = tuple(params) if params else ()
        self.page_size = page_size

        # 自动追加 LIMIT ? OFFSET ?（如果不是复杂查询）
        if append_limit:
            # 检查是否已包含 LIMIT（避免重复）
            sql_lower = list_sql.lower().strip()
            if "limit" not in sql_lower:
                self.list_sql = list_sql.rstrip().rstrip(";") + " LIMIT ? OFFSET ?"
            else:
                self.list_sql = list_sql
        else:
            self.list_sql = list_sql

        self.count_sql = count_sql

    def page(self, page_num: int = 1) -> Page:
        """查询指定页。

        参数:
            page_num: 页码（从 1 开始）；小于 1 视为 1

        返回: ``Page`` 对象
        """
        if page_num < 1:
            page_num = 1

        # 1. 单独 COUNT 查询（避免 SELECT * 后再 len）
        cursor = self.conn.execute(self.count_sql, self.params)
        total = cursor.fetchone()[0]

        # 2. 计算分页元数据
        total_pages = (total + self.page_size - 1) // self.page_size if total > 0 else 0
        offset = (page_num - 1) * self.page_size

        # 3. 列表查询（LIMIT/OFFSET）
        list_params = self.params + (self.page_size, offset)
        cursor = self.conn.execute(self.list_sql, list_params)
        rows = cursor.fetchall()

        # sqlite3.Row 转 dict（若 conn.row_factory = sqlite3.Row）
        items = [dict(row) if isinstance(row, sqlite3.Row) else row for row in rows]

        return Page(
            items=items,
            total=total,
            page=page_num,
            page_size=self.page_size,
            total_pages=total_pages,
            has_next=page_num < total_pages,
            has_prev=page_num > 1,
        )

    def iter_all(self, batch_size: Optional[int] = None):
        """迭代所有页（用于批处理场景，避免一次性加载全部数据）。

        参数:
            batch_size: 每批大小，默认使用 ``self.page_size``

        生成: 每次返回一页的 items（list）
        """
        if batch_size is None:
            batch_size = self.page_size

        # 先查总数
        cursor = self.conn.execute(self.count_sql, self.params)
        total = cursor.fetchone()[0]
        total_pages = (total + batch_size - 1) // batch_size if total > 0 else 0

        for page_num in range(1, total_pages + 1):
            offset = (page_num - 1) * batch_size
            list_params = self.params + (batch_size, offset)
            cursor = self.conn.execute(self.list_sql, list_params)
            rows = cursor.fetchall()
            items = [
                dict(row) if isinstance(row, sqlite3.Row) else row for row in rows
            ]
            yield items


def paginate(
    conn: sqlite3.Connection,
    list_sql: str,
    count_sql: str,
    params: Optional[Sequence] = None,
    page: int = 1,
    page_size: int = 20,
) -> Page:
    """便捷函数：单次分页查询（无需显式创建 Paginator 实例）。"""
    paginator = Paginator(
        conn=conn,
        list_sql=list_sql,
        count_sql=count_sql,
        params=params,
        page_size=page_size,
    )
    return paginator.page(page)


__all__ = ["Page", "Paginator", "paginate"]
