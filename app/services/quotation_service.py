"""报价管理服务 —— 封装 backend.quotation_engine / quotation_manager / quotation_database / quotation_template_manager"""

from __future__ import annotations

from typing import Any

from core.logger import logger


class QuotationService:
    """报价管理服务"""

    def __init__(self) -> None:
        self._engine = None
        self._manager = None
        self._db = None
        self._template_mgr = None

    @property
    def engine(self):
        if self._engine is None:
            try:
                from backend.quotation_engine import QuotationEngine
                self._engine = QuotationEngine()
            except Exception:
                logger.exception("初始化 QuotationEngine 失败")
        return self._engine

    @property
    def manager(self):
        if self._manager is None:
            try:
                from backend.quotation_manager import QuotationManager
                self._manager = QuotationManager()
            except Exception:
                logger.exception("初始化 QuotationManager 失败")
        return self._manager

    @property
    def template_manager(self):
        if self._template_mgr is None:
            try:
                from backend.quotation_template_manager import QuotationTemplateManager
                self._template_mgr = QuotationTemplateManager()
            except Exception:
                logger.exception("初始化 QuotationTemplateManager 失败")
        return self._template_mgr

    # ------------------------------------------------------------------
    # 报价计算
    # ------------------------------------------------------------------
    def calculate_price(self, params: dict) -> dict:
        """计算报价"""
        try:
            if self.engine is None:
                return {"error": "报价引擎未初始化"}
            if hasattr(self.engine, "calculate"):
                return self.engine.calculate(params) or {}
            return {}
        except Exception:
            logger.exception("报价计算失败")
            return {"error": "报价计算失败，请稍后重试"}

    def calculate_weight(self, params: dict) -> float:
        try:
            if self.engine and hasattr(self.engine, "calculate_weight"):
                return self.engine.calculate_weight(params) or 0.0
        except Exception as e:
            logger.warning(f"计算重量失败: {e}")
        return 0.0

    def calculate_material_cost(self, params: dict) -> float:
        try:
            if self.engine and hasattr(self.engine, "calculate_material_cost"):
                return self.engine.calculate_material_cost(params) or 0.0
        except Exception as e:
            logger.warning(f"计算材料费失败: {e}")
        return 0.0

    # ------------------------------------------------------------------
    # 报价单 CRUD
    # ------------------------------------------------------------------
    def create_quotation(self, data: dict) -> int | None:
        try:
            if self.manager is None:
                return None
            if hasattr(self.manager, "create_quotation"):
                return self.manager.create_quotation(data)
        except Exception as e:
            logger.warning(f"创建报价单失败: {e}")
        return None

    def update_quotation(self, quotation_id: int, data: dict) -> bool:
        try:
            if self.manager is None:
                return False
            if hasattr(self.manager, "update_quotation"):
                return self.manager.update_quotation(quotation_id, data)
        except Exception as e:
            logger.warning(f"更新报价单失败: {e}")
        return False

    def delete_quotation(self, quotation_id: int) -> bool:
        try:
            if self.manager is None:
                return False
            if hasattr(self.manager, "delete_quotation"):
                return self.manager.delete_quotation(quotation_id)
        except Exception as e:
            logger.warning(f"删除报价单失败: {e}")
        return False

    def get_quotation(self, quotation_id: int) -> dict | None:
        try:
            if self.manager is None:
                return None
            if hasattr(self.manager, "get_quotation"):
                return self.manager.get_quotation(quotation_id)
        except Exception as e:
            logger.warning(f"获取报价单失败: {e}")
        return None

    def get_quotations(self, limit: int = 50, status: str = "") -> list[dict]:
        try:
            if self.manager is None:
                return []
            if hasattr(self.manager, "get_quotations"):
                return self.manager.get_quotations(limit=limit, status=status) or []
        except Exception as e:
            logger.warning(f"获取报价单列表失败: {e}")
        return []

    # ------------------------------------------------------------------
    # 审核流程
    # ------------------------------------------------------------------
    def submit_for_review(self, quotation_id: int) -> bool:
        try:
            if self.manager is None:
                return False
            if hasattr(self.manager, "submit_for_review"):
                return self.manager.submit_for_review(quotation_id)
        except Exception as e:
            logger.warning(f"提交报价审核失败: {e}")
        return False

    def approve_quotation(self, quotation_id: int) -> bool:
        try:
            if self.manager is None:
                return False
            if hasattr(self.manager, "approve_quotation"):
                return self.manager.approve_quotation(quotation_id)
        except Exception as e:
            logger.warning(f"审核通过报价失败: {e}")
        return False

    def reject_quotation(self, quotation_id: int, reason: str = "") -> bool:
        try:
            if self.manager is None:
                return False
            if hasattr(self.manager, "reject_quotation"):
                return self.manager.reject_quotation(quotation_id, reason)
        except Exception as e:
            logger.warning(f"驳回报价失败: {e}")
        return False

    # ------------------------------------------------------------------
    # 模板
    # ------------------------------------------------------------------
    def get_templates(self) -> list[dict]:
        try:
            if self.template_manager is None:
                return []
            if hasattr(self.template_manager, "get_templates"):
                return self.template_manager.get_templates() or []
        except Exception as e:
            logger.warning(f"获取报价模板失败: {e}")
        return []

    def add_template(self, data: dict) -> int | None:
        try:
            if self.template_manager is None:
                return None
            if hasattr(self.template_manager, "add_template"):
                return self.template_manager.add_template(data)
        except Exception as e:
            logger.warning(f"添加报价模板失败: {e}")
        return None
