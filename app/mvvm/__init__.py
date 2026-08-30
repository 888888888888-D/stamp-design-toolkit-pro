"""MVVM 服务定位器（Web 桌面版精简）

仅保留 ServiceLocator —— 服务定位器（无 PySide6 依赖）。
其他 MVVM 基础设施（base/commands/bindings）已随 PySide6 UI 重构移除。

子模块：
  - services: ServiceLocator 服务定位器 + register_default_services()
"""

from app.mvvm.services import ServiceLocator, register_default_services

__all__ = ["ServiceLocator", "register_default_services"]
