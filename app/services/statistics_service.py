"""统计分析服务 —— 封装 backend.statistics_manager"""

from __future__ import annotations

from core.logger import logger


class StatisticsService:
    """统计分析服务"""

    def __init__(self) -> None:
        self._manager = None

    @property
    def manager(self):
        if self._manager is None:
            try:
                from backend.statistics_manager import StatisticsManager
                self._manager = StatisticsManager()
            except Exception:
                logger.exception("初始化 StatisticsManager 失败")
        return self._manager

    def get_sales_report(self, start_date: str = "", end_date: str = "") -> dict:
        try:
            if self.manager and hasattr(self.manager, "get_sales_report"):
                return self.manager.get_sales_report(start_date, end_date) or {}
        except Exception as e:
            logger.warning(f"获取销售报表失败: {e}")
        return {}

    def get_profit_analysis(self, start_date: str = "", end_date: str = "") -> dict:
        try:
            if self.manager and hasattr(self.manager, "get_profit_analysis"):
                return self.manager.get_profit_analysis(start_date, end_date) or {}
        except Exception as e:
            logger.warning(f"获取利润分析失败: {e}")
        return {}

    def get_customer_stats(self) -> list[dict]:
        try:
            if self.manager and hasattr(self.manager, "get_customer_stats"):
                return self.manager.get_customer_stats() or []
        except Exception:
            return []

    def get_product_stats(self) -> list[dict]:
        try:
            if self.manager and hasattr(self.manager, "get_product_stats"):
                return self.manager.get_product_stats() or []
        except Exception:
            return []

    def get_calculation_statistics(self) -> dict:
        """获取计算统计（用于仪表盘 KPI）"""
        try:
            if self.manager and hasattr(self.manager, "get_calculation_statistics"):
                return self.manager.get_calculation_statistics() or {}
        except Exception as e:
            logger.warning(f"获取计算统计失败: {e}")
        return {}

    def get_dashboard_kpis(self) -> dict:
        """获取仪表盘所有 KPI 数据"""
        try:
            stats = self.get_calculation_statistics()
            profit = self.get_profit_analysis()
            return {
                "total_calculations": stats.get("total_calculations", 0),
                "mold_designs": stats.get("mold_designs", 0),
                "material_rate": stats.get("material_rate", 0.0),
                "quotation_count": stats.get("quotation_count", 0),
                "active_projects": stats.get("active_projects", 0),
                "system_health": stats.get("system_health", 100.0),
                "profit": profit,
            }
        except Exception:
            return {}
