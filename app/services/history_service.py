"""历史分析服务 —— 封装 backend.history_analyzer"""

from __future__ import annotations

from core.logger import logger


class HistoryService:
    """历史分析服务"""

    def __init__(self) -> None:
        self._analyzer = None

    @property
    def analyzer(self):
        if self._analyzer is None:
            try:
                from backend.history_analyzer import HistoryAnalyzer
                self._analyzer = HistoryAnalyzer()
            except Exception:
                logger.exception("初始化 HistoryAnalyzer 失败")
        return self._analyzer

    def analyze_trends(self, days: int = 30) -> dict:
        """分析计算趋势"""
        try:
            if self.analyzer and hasattr(self.analyzer, "analyze_calculation_trends"):
                return self.analyzer.analyze_calculation_trends(days) or {}
        except Exception as e:
            logger.warning(f"分析趋势失败: {e}")
        return {}

    def get_most_used_materials(self, limit: int = 10) -> list[dict]:
        try:
            if self.analyzer and hasattr(self.analyzer, "get_most_used_materials"):
                return self.analyzer.get_most_used_materials(limit) or []
        except Exception:
            return []

    def get_calculation_frequency(self, days: int = 30) -> dict:
        try:
            if self.analyzer and hasattr(self.analyzer, "get_calculation_frequency"):
                return self.analyzer.get_calculation_frequency(days) or {}
        except Exception:
            return {}

    def get_usage_time_distribution(self, days: int = 30) -> dict:
        try:
            if self.analyzer and hasattr(self.analyzer, "get_usage_time_distribution"):
                return self.analyzer.get_usage_time_distribution(days) or {}
        except Exception:
            return {}

    def get_history_list(self, limit: int = 50, calc_type: str = "") -> list[dict]:
        """获取历史记录列表"""
        try:
            from backend.database import get_db
            db = get_db()
            if db and hasattr(db, "get_calculation_history"):
                return db.get_calculation_history(limit=limit, calc_type=calc_type) or []
        except Exception as e:
            logger.warning(f"获取历史记录失败: {e}")
        return []

    def clear_history(self, before_date: str = "") -> bool:
        try:
            from backend.database import get_db
            db = get_db()
            if db and hasattr(db, "clear_calculation_history"):
                return db.clear_calculation_history(before_date)
        except Exception:
            return False
