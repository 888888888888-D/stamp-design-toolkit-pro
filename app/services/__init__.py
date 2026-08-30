"""Service 层 v1.0

封装 backend 调用，为 ViewModel 提供业务无关的接口。

子模块：
  - calculation_service: 计算引擎服务
  - material_service:     材料库服务
  - quotation_service:    报价管理服务
  - project_service:      项目管理服务
  - drawing_service:      图纸管理服务
  - ai_service:           AI 集成服务
  - system_service:       系统管理服务（含备份/导出/通知/审核）
  - statistics_service:   统计分析服务
  - history_service:      历史分析服务
  - cad_service:          CAD 绘图服务

设计原则：
  1. Service 是无状态的单例（首次访问时初始化 backend）
  2. ViewModel 通过 ServiceLocator.get(name) 获取 Service
  3. Service 方法返回 dict / list / 基础类型，不返回 backend 对象
  4. Service 不持有 Qt 对象，便于单元测试
"""

from app.services.ai_service import AIService
from app.services.cad_service import CADService
from app.services.calculation_service import CalculationService
from app.services.drawing_service import DrawingService
from app.services.history_service import HistoryService
from app.services.material_service import MaterialService
from app.services.project_service import ProjectService
from app.services.quotation_service import QuotationService
from app.services.stamping_3d_service import Stamping3DService
from app.services.statistics_service import StatisticsService
from app.services.system_service import SystemService

__all__ = [
    "CalculationService",
    "MaterialService",
    "QuotationService",
    "ProjectService",
    "DrawingService",
    "AIService",
    "SystemService",
    "StatisticsService",
    "HistoryService",
    "CADService",
    "Stamping3DService",
]
