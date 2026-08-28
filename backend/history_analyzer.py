"""
历史数据分析模块
提供计算趋势分析、最常用材料统计和计算频率统计功能
"""

from datetime import datetime, timedelta
from typing import Optional


class HistoryAnalyzer:
    """历史数据分析器"""

    def __init__(self):
        from backend.database import get_db
        self._db = get_db()

    def analyze_calculation_trends(self, days: int = 30) -> dict:
        """计算趋势分析

        Args:
            days: 分析天数

        Returns:
            趋势分析结果。包含：
            - ``daily_data``: ``{date: {calc_type: count}}`` 详细明细
            - ``items``: ``[{date, count}]`` 按日期聚合的总量，便于前端折线图渲染
            - ``by_type``: ``{calc_type: total}`` 类型汇总
        """
        conn = self._db.get_connection()
        cursor = conn.cursor()

        start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        cursor.execute(
            """SELECT date(created_at) as day, calc_type, COUNT(*) as cnt
               FROM calculation_history
               WHERE created_at >= ?
               GROUP BY date(created_at), calc_type
               ORDER BY day""",
            (start_date,)
        )
        rows = cursor.fetchall()

        daily_data = {}
        by_type = {}
        for row in rows:
            day = row["day"]
            calc_type = row["calc_type"] or "unknown"
            cnt = row["cnt"]
            if day not in daily_data:
                daily_data[day] = {}
            daily_data[day][calc_type] = cnt
            by_type[calc_type] = by_type.get(calc_type, 0) + cnt

        # 按日期聚合为总量列表（前端折线图直接消费）
        items = []
        for day in sorted(daily_data.keys()):
            total_in_day = sum(daily_data[day].values())
            items.append({"date": day, "count": total_in_day})

        cursor.execute(
            "SELECT COUNT(*) FROM calculation_history WHERE created_at >= ?",
            (start_date,)
        )
        total = cursor.fetchone()[0]

        return {
            "period_days": days,
            "total_calculations": total,
            "daily_data": daily_data,
            "items": items,
            "by_type": by_type,
            "avg_daily": round(total / days, 1) if days > 0 else 0,
            "analyzed_at": datetime.now().isoformat()
        }

    def get_most_used_materials(self, limit: int = 10) -> list:
        """获取最常用材料

        Args:
            limit: 返回数量

        Returns:
            材料使用频率列表
        """
        conn = self._db.get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """SELECT input_params FROM calculation_history
               WHERE input_params LIKE '%material%'"""
        )
        rows = cursor.fetchall()

        import json
        material_count = {}
        for row in rows:
            try:
                params = json.loads(row["input_params"])
                material_name = params.get("material_name") or params.get("material_type") or params.get("material")
                if material_name:
                    material_count[material_name] = material_count.get(material_name, 0) + 1
            except (json.JSONDecodeError, TypeError):
                pass

        sorted_materials = sorted(material_count.items(), key=lambda x: x[1], reverse=True)
        total = sum(material_count.values())
        return [
            {"material": m, "count": c, "percentage": round(c / total * 100, 1)}
            for m, c in sorted_materials[:limit]
        ]

    def get_calculation_frequency(self, days: int = 30) -> dict:
        """获取计算频率统计

        Args:
            days: 统计天数（仅统计最近 N 天的数据，0 或负数表示全部）

        Returns:
            ``{total, frequency: {calc_type: {count, percentage}}, items: [...], analyzed_at}``
            - ``items`` 为已按数量降序排序的列表，便于前端直接渲染柱状图
        """
        conn = self._db.get_connection()
        cursor = conn.cursor()

        if days and days > 0:
            start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
            cursor.execute(
                """SELECT calc_type, COUNT(*) as cnt
                   FROM calculation_history
                   WHERE created_at >= ?
                   GROUP BY calc_type
                   ORDER BY cnt DESC""",
                (start_date,)
            )
            rows = cursor.fetchall()
            cursor.execute(
                "SELECT COUNT(*) FROM calculation_history WHERE created_at >= ?",
                (start_date,)
            )
            total = cursor.fetchone()[0]
        else:
            cursor.execute(
                """SELECT calc_type, COUNT(*) as cnt
                   FROM calculation_history
                   GROUP BY calc_type
                   ORDER BY cnt DESC"""
            )
            rows = cursor.fetchall()
            cursor.execute("SELECT COUNT(*) FROM calculation_history")
            total = cursor.fetchone()[0]

        frequency = {}
        items = []
        for row in rows:
            calc_type = row["calc_type"] or "unknown"
            cnt = row["cnt"]
            pct = round(cnt / total * 100, 1) if total > 0 else 0
            frequency[calc_type] = {"count": cnt, "percentage": pct}
            items.append({
                "calc_type": calc_type,
                "count": cnt,
                "percentage": pct,
            })

        return {
            "total": total,
            "frequency": frequency,
            "items": items,
            "analyzed_at": datetime.now().isoformat()
        }

    def get_usage_time_distribution(self, days: int = 30) -> dict:
        """获取使用时间分布

        Args:
            days: 统计天数（仅统计最近 N 天的数据，0 或负数表示全部）

        Returns:
            ``{distribution: {hour: count}, items: [...], analyzed_at}``
            - ``items`` 为按小时升序排序的列表，便于前端直接渲染环形图
        """
        conn = self._db.get_connection()
        cursor = conn.cursor()

        if days and days > 0:
            start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
            cursor.execute(
                """SELECT strftime('%H', created_at) as hour, COUNT(*) as cnt
                   FROM calculation_history
                   WHERE created_at >= ?
                   GROUP BY hour
                   ORDER BY hour""",
                (start_date,)
            )
        else:
            cursor.execute(
                """SELECT strftime('%H', created_at) as hour, COUNT(*) as cnt
                   FROM calculation_history
                   GROUP BY hour
                   ORDER BY hour"""
            )
        rows = cursor.fetchall()

        distribution = {}
        items = []
        for row in rows:
            hour = row["hour"] or "00"
            cnt = row["cnt"]
            distribution[hour] = cnt
            items.append({"hour": hour, "count": cnt})

        return {
            "distribution": distribution,
            "items": items,
            "analyzed_at": datetime.now().isoformat()
        }