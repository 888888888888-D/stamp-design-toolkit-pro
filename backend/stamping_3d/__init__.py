"""3D 模具冲压模块 —— 参数化建模 / 冲压仿真 / 几何分析 / 3D 导出

与项目现有体系的关系：
  - 不依赖 FreeCAD，纯 Python 生成可被前端 Three.js 直接消费的装配数据
  - 复用 backend.punch_die_generator 的组件选型逻辑与 core.terminal_data 材料库
  - 通过 app.services.stamping_3d_service 暴露给 webapp.api.stamping_3d 蓝图
"""

from .model_builder import Stamping3DBuilder, DieType, get_default_config
from .stamping_simulation import StampingSimulator
from .geometry_utils import GeometryAnalyzer
from .exporter import Stamping3DExporter

__all__ = [
    "Stamping3DBuilder",
    "DieType",
    "get_default_config",
    "StampingSimulator",
    "GeometryAnalyzer",
    "Stamping3DExporter",
]
