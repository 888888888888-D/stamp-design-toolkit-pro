"""
查询数据访问层（Repository）
封装原本散落在UI层的SQL操作，提供按业务领域分组的查询/写入方法。

设计目标：
- 解决 UI 层直接 cursor.execute() 操作数据库的分层越界问题（P1-1/2/3）
- 所有方法使用参数化查询（? 占位符），杜绝 SQL 注入
- 方法签名清晰，返回类型明确，UI 层不再依赖 sqlite3.Row / cursor 对象
- 向后兼容：所有现有方法名、返回值格式、信号槽连接保持不变

用法：
    from backend.query_repository import QueryRepository
    repo = QueryRepository()
    rows = repo.get_quotations()
"""

from __future__ import annotations

from typing import Optional

from backend.database import Database, get_db


class QueryRepository:
    """查询仓储：集中管理 UI 层所需的只读/轻量写入 SQL 操作。

    所有方法均通过 Database 实例获取线程本地连接执行参数化查询，
    返回 list[dict] / dict | None / bool / int 等普通 Python 类型，
    避免向上层暴露 sqlite3.Cursor 与 sqlite3.Row。
    """

    def __init__(self, db: Optional[Database] = None) -> None:
        """初始化仓储。

        Args:
            db: 可选的 Database 实例；默认使用全局单例 get_db()，
                便于单元测试注入 mock。
        """
        self._db: Database = db if db is not None else get_db()

    # ==================== 报价查询（报价单读取/审核/编辑） ====================

    def get_quotations(self) -> list[dict]:
        """获取全部报价单（按创建时间倒序）。

        对应原 UI 层 export_center_page 的导出/列表/报表加载逻辑。
        """
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM quotations ORDER BY created_at DESC")
        return [dict(row) for row in cursor.fetchall()]

    def get_quotations_for_review(
        self, status: Optional[str] = None, limit: int = 200
    ) -> list[dict]:
        """加载报价单审核列表。

        Args:
            status: 报价单状态过滤值；为 None 时返回全部。
            limit: 返回行数上限，默认 200。

        对应原 UI 层 quotation_page._load_review_quotations 逻辑。
        """
        conn = self._db.get_connection()
        cursor = conn.cursor()
        if status:
            cursor.execute(
                "SELECT * FROM quotations WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                (status, limit),
            )
        else:
            cursor.execute(
                "SELECT * FROM quotations ORDER BY created_at DESC LIMIT ?",
                (limit,),
            )
        return [dict(row) for row in cursor.fetchall()]

    def get_quotation_by_no(self, quotation_no: str) -> Optional[dict]:
        """按报价单号查询单条报价单。

        Args:
            quotation_no: 报价单编号。

        Returns:
            匹配的报价单 dict；未找到返回 None。

        对应原 UI 层 quotation_page._get_selected_quotation 逻辑。
        """
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM quotations WHERE quotation_no = ?",
            (quotation_no,),
        )
        rows = cursor.fetchall()
        if rows:
            return dict(rows[0])
        return None

    def update_quotation_project(
        self,
        quotation_id: int,
        customer_name: str,
        project_name: str,
        data: str,
    ) -> bool:
        """更新报价单客户名/项目名/数据负载。

        Args:
            quotation_id: 报价单主键 id。
            customer_name: 新客户名。
            project_name: 新项目名。
            data: 序列化后的报价单数据 JSON 字符串。

        Returns:
            是否成功更新（rowcount > 0）。

        对应原 UI 层 quotation_page._edit_quotation 逻辑。
        """
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE quotations SET customer_name = ?, project_name = ?, data = ?, "
            "updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (customer_name, project_name, data, quotation_id),
        )
        conn.commit()
        return cursor.rowcount > 0

    def get_quotations_by_project(self, project_name: str) -> list[dict]:
        """按项目名加载该项目下的全部报价单。

        Args:
            project_name: 项目名称。

        对应原 UI 层 project_page._load_quotations 逻辑。
        """
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM quotations WHERE project_name = ? ORDER BY created_at DESC",
            (project_name,),
        )
        return [dict(row) for row in cursor.fetchall()]

    def get_quotations_for_sales_report(self, limit: int = 50) -> list[dict]:
        """加载销售报表所需的报价单列表（精简字段）。

        Args:
            limit: 返回行数上限，默认 50。

        对应原 UI 层 statistics_page._load_sales_report 逻辑。
        """
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, customer_name, project_name, status, data, created_at "
            "FROM quotations ORDER BY created_at DESC LIMIT ?",
            (limit,),
        )
        return [dict(row) for row in cursor.fetchall()]

    # ==================== 材料管理 ====================

    def delete_material_price(self, price_id: int) -> bool:
        """按主键删除一条材料价格记录。

        Args:
            price_id: material_prices 表主键 id。

        Returns:
            是否成功删除（rowcount > 0）。

        对应原 UI 层 material_page._delete_price 逻辑。
        """
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM material_prices WHERE id = ?", (price_id,))
        conn.commit()
        return cursor.rowcount > 0

    # ==================== 加工费管理 ====================

    def delete_processing_fee(self, fee_id: int) -> bool:
        """按主键删除一条加工费记录。

        Args:
            fee_id: processing_fees 表主键 id。

        Returns:
            是否成功删除（rowcount > 0）。

        对应原 UI 层 quotation_page._delete_processing_fee 逻辑。
        """
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM processing_fees WHERE id = ?", (fee_id,))
        conn.commit()
        return cursor.rowcount > 0

    # ==================== 统计查询 ====================

    def get_calc_history_for_stats(self, limit: int = 50) -> list[dict]:
        """加载统计页面所需的计算历史记录（精简字段，倒序）。

        Args:
            limit: 返回行数上限，默认 50。

        对应原 UI 层 statistics_page._load_calc_stats 逻辑。
        """
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT created_at, calc_type, input_params, results "
            "FROM calculation_history ORDER BY created_at DESC LIMIT ?",
            (limit,),
        )
        return [dict(row) for row in cursor.fetchall()]

    # ==================== 项目管理 ====================
    # （项目相关报价单查询见“报价查询”分组 get_quotations_by_project）

    # ==================== 健康检查 ====================

    def count_tables(self) -> int:
        """统计数据库中用户表数量。

        对应原 UI 层 health_check_page._run_health_check 表数量卡片逻辑。
        """
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'")
        return int(cursor.fetchone()[0])

    def count_today_operations(self, today: str) -> int:
        """统计某日操作日志条数。

        Args:
            today: 形如 'YYYY-MM-DD' 的日期字符串。

        对应原 UI 层 health_check_page._run_health_check 今日操作卡片逻辑。
        """
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM operation_logs WHERE date(created_at) = ?",
            (today,),
        )
        return int(cursor.fetchone()[0])

    # ==================== 端子工具箱 ====================

    def reset_line_styles(self) -> bool:
        """清空全部线条样式记录（恢复默认前的前置清理）。

        Returns:
            是否执行成功（始终 True，因 DELETE 无匹配也返回 True）。

        对应原 UI 层 terminal_toolbox_page._restore_defaults 逻辑。
        """
        conn = self._db.get_connection()
        conn.execute("DELETE FROM terminal_line_style")
        conn.commit()
        return True
