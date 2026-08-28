"""
统计管理模块
提供销售报表、利润分析、客户统计和产品统计功能
"""

from datetime import datetime
from typing import Optional


class StatisticsManager:
    """统计管理器"""

    def __init__(self):
        from backend.database import get_db
        self._db = get_db()

    def get_sales_report(self, start_date: str = None,
                         end_date: str = None) -> dict:
        """获取销售报表

        Args:
            start_date: 开始日期 YYYY-MM-DD
            end_date: 结束日期 YYYY-MM-DD
        """
        conn = self._db.get_connection()
        cursor = conn.cursor()

        where_clause = ""
        params = []
        if start_date and end_date:
            where_clause = "WHERE created_at BETWEEN ? AND ?"
            params = [start_date + " 00:00:00", end_date + " 23:59:59"]
        elif start_date:
            where_clause = "WHERE created_at >= ?"
            params = [start_date + " 00:00:00"]

        cursor.execute(f"SELECT COUNT(*) as total FROM quotations {where_clause}", params)
        total = cursor.fetchone()[0]

        cursor.execute(
            f"SELECT status, COUNT(*) as cnt FROM quotations {where_clause} GROUP BY status",
            params
        )
        by_status = {row["status"]: row["cnt"] for row in cursor.fetchall()}

        return {
            "total_quotations": total,
            "by_status": by_status,
            "period": {"start": start_date, "end": end_date},
            "generated_at": datetime.now().isoformat()
        }

    def get_profit_analysis(self, start_date: str = None,
                            end_date: str = None) -> dict:
        """获取利润分析"""
        conn = self._db.get_connection()
        cursor = conn.cursor()

        where_clause = "WHERE status IN ('APPROVED', 'SENT', 'CONFIRMED')"
        params = []
        if start_date and end_date:
            where_clause += " AND created_at BETWEEN ? AND ?"
            params = [start_date + " 00:00:00", end_date + " 23:59:59"]

        cursor.execute(f"SELECT COUNT(*) as cnt FROM quotations {where_clause}", params)
        total = cursor.fetchone()[0]

        cursor.execute(f"SELECT * FROM quotations {where_clause} ORDER BY created_at", params)
        rows = cursor.fetchall()

        import json
        total_revenue = 0.0
        total_cost = 0.0
        for row in rows:
            try:
                data = json.loads(row["data"])
                total_revenue += data.get("total", 0)
                total_cost += data.get("cost", 0)
            except (json.JSONDecodeError, TypeError, KeyError):
                pass

        profit = total_revenue - total_cost
        margin = (profit / total_revenue * 100) if total_revenue > 0 else 0

        return {
            "total_orders": total,
            "total_revenue": round(total_revenue, 2),
            "total_cost": round(total_cost, 2),
            "total_profit": round(profit, 2),
            "profit_margin": round(margin, 2),
            "profit_margin_unit": "%",
            "period": {"start": start_date, "end": end_date},
            "generated_at": datetime.now().isoformat()
        }

    def get_statistics_by_customer(self) -> list:
        """按客户统计"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """SELECT customer_name, COUNT(*) as order_count
               FROM quotations WHERE customer_name != ''
               GROUP BY customer_name ORDER BY order_count DESC"""
        )
        return [dict(row) for row in cursor.fetchall()]

    def get_statistics_by_product(self) -> list:
        """按产品统计"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """SELECT project_name, COUNT(*) as quotation_count
               FROM quotations WHERE project_name != ''
               GROUP BY project_name ORDER BY quotation_count DESC"""
        )
        return [dict(row) for row in cursor.fetchall()]

    def get_calculation_statistics(self) -> dict:
        """获取计算统计"""
        return self._db.get_calc_statistics()