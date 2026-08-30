"""服务定位器 —— ServiceLocator

职责：
  - 集中管理 Service 实例（单例）
  - 提供 get_service(name) / register_service(name, instance) API
  - 延迟初始化（首次访问时创建）

设计：
  - Service 层封装 backend 调用，对 ViewModel 提供业务无关接口
  - ViewModel 通过 ServiceLocator 获取 Service，不直接 import backend
  - 便于单元测试（可注册 mock service）

典型用法：
    # 注册（应用启动时）
    ServiceLocator.register("calculation", CalculationService())

    # 获取（ViewModel 中）
    calc_service = ServiceLocator.get("calculation")
    result = calc_service.calculate_punch_force(params)
"""

from __future__ import annotations

from typing import Any, Callable, Optional

from core.logger import logger


class ServiceLocator:
    """服务定位器（静态类，无需实例化）"""

    _services: dict[str, Any] = {}
    _factories: dict[str, Callable[[], Any]] = {}

    @classmethod
    def register(cls, name: str, instance: Any) -> None:
        """注册服务实例"""
        cls._services[name] = instance
        logger.debug(f"服务已注册: {name}")

    @classmethod
    def register_factory(cls, name: str, factory: Callable[[], Any]) -> None:
        """注册服务工厂（延迟创建）"""
        cls._factories[name] = factory

    @classmethod
    def get(cls, name: str) -> Any:
        """获取服务实例

        优先返回已注册的实例；
        否则尝试通过工厂创建并缓存。
        """
        if name in cls._services:
            return cls._services[name]
        if name in cls._factories:
            try:
                instance = cls._factories[name]()
                cls._services[name] = instance
                return instance
            except Exception:
                logger.exception(f"服务工厂创建失败 [{name}]")
                raise
        raise KeyError(f"未注册的服务: {name}")

    @classmethod
    def try_get(cls, name: str) -> Optional[Any]:
        """尝试获取服务，失败返回 None"""
        try:
            return cls.get(name)
        except KeyError:
            return None

    @classmethod
    def is_registered(cls, name: str) -> bool:
        return name in cls._services or name in cls._factories

    @classmethod
    def unregister(cls, name: str) -> None:
        cls._services.pop(name, None)
        cls._factories.pop(name, None)

    @classmethod
    def clear(cls) -> None:
        """清空所有服务（主要用于测试）"""
        cls._services.clear()
        cls._factories.clear()


# ==============================================================================
# 默认服务注册（应用启动时调用）
# ==============================================================================

def register_default_services() -> None:
    """注册默认服务（main.py 中调用）

    使用工厂模式延迟创建，避免启动时加载所有 backend。
    """
    from app.services import (
        AIService,
        CADService,
        CalculationService,
        DrawingService,
        HistoryService,
        MaterialService,
        ProjectService,
        QuotationService,
        Stamping3DService,
        StatisticsService,
        SystemService,
    )

    ServiceLocator.register_factory("calculation", lambda: CalculationService())
    ServiceLocator.register_factory("material", lambda: MaterialService())
    ServiceLocator.register_factory("quotation", lambda: QuotationService())
    ServiceLocator.register_factory("project", lambda: ProjectService())
    ServiceLocator.register_factory("drawing", lambda: DrawingService())
    ServiceLocator.register_factory("ai", lambda: AIService())
    ServiceLocator.register_factory("system", lambda: SystemService())
    ServiceLocator.register_factory("statistics", lambda: StatisticsService())
    ServiceLocator.register_factory("history", lambda: HistoryService())
    ServiceLocator.register_factory("cad", lambda: CADService())
    ServiceLocator.register_factory("stamping_3d", lambda: Stamping3DService())

    logger.info("默认服务已注册（延迟初始化）")
