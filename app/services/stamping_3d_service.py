"""3D 模具冲压服务 —— 封装 backend.stamping_3d

提供：参数化建模、冲压仿真、几何分析、3D 导出。
无状态单例，通过 ServiceLocator.get("stamping_3d") 获取。
"""

from __future__ import annotations

import os
from typing import Any

from core.logger import logger


class Stamping3DService:
    """3D 模具冲压服务"""

    def __init__(self) -> None:
        self._builder = None
        self._simulator = None
        self._analyzer = None
        self._exporter = None

    # ------------------------------------------------------------------
    # 懒加载
    # ------------------------------------------------------------------
    @property
    def builder(self):
        if self._builder is None:
            from backend.stamping_3d import Stamping3DBuilder
            self._builder = Stamping3DBuilder
        return self._builder

    @property
    def simulator(self):
        if self._simulator is None:
            from backend.stamping_3d import StampingSimulator
            self._simulator = StampingSimulator
        return self._simulator

    @property
    def analyzer(self):
        if self._analyzer is None:
            from backend.stamping_3d import GeometryAnalyzer
            self._analyzer = GeometryAnalyzer
        return self._analyzer

    @property
    def exporter(self):
        if self._exporter is None:
            from backend.stamping_3d import Stamping3DExporter
            self._exporter = Stamping3DExporter
        return self._exporter

    # ------------------------------------------------------------------
    # 参数化建模
    # ------------------------------------------------------------------
    def build_model(self, params: dict) -> dict:
        """根据参数构建 3D 模具装配

        Args:
            params: 模具参数（die_type, part_thickness, part_material 等）

        Returns:
            装配数据（components, groups, stats, bounding_box）
        """
        try:
            builder = self.builder(params)
            result = builder.build()
            logger.info(f"3D 建模完成: {result['stats']['total_components']} 组件, "
                        f"{result['stats']['total_weight_g']:.1f}g")
            return result
        except Exception:
            logger.exception("3D 建模失败")
            return {"success": False, "error": "3D 建模失败", "components": []}

    def get_default_config(self) -> dict:
        """获取默认配置"""
        from backend.stamping_3d import get_default_config
        return get_default_config()

    def get_die_types(self) -> list[dict]:
        """获取支持的模具类型列表"""
        return [
            {"key": "blanking", "label": "冲裁模", "desc": "冲孔、落料、切边等冲裁工艺"},
            {"key": "bending", "label": "弯曲模", "desc": "V形、U形、L形弯曲成型"},
            {"key": "drawing", "label": "拉深模", "desc": "圆筒形、盒形拉深成型"},
            {"key": "progressive", "label": "级进模", "desc": "多工位连续冲压"},
            {"key": "compound", "label": "复合模", "desc": "冲孔落料复合工艺"},
        ]

    def get_materials(self) -> list[dict]:
        """获取支持的冲压材料列表"""
        return [
            {"key": "C5191", "name": "磷青铜 C5191", "shear": 380, "tensile": 540, "density": 8.8},
            {"key": "C5210", "name": "磷青铜 C5210", "shear": 400, "tensile": 570, "density": 8.8},
            {"key": "C17200", "name": "铍铜 C17200", "shear": 550, "tensile": 1100, "density": 8.25},
            {"key": "C2680", "name": "黄铜 C2680", "shear": 320, "tensile": 420, "density": 8.5},
            {"key": "SUS301", "name": "不锈钢 SUS301", "shear": 530, "tensile": 750, "density": 7.93},
            {"key": "SUS304", "name": "不锈钢 SUS304", "shear": 520, "tensile": 620, "density": 7.93},
            {"key": "Q235", "name": "碳钢 Q235", "shear": 380, "tensile": 420, "density": 7.85},
            {"key": "SPCC", "name": "冷轧板 SPCC", "shear": 320, "tensile": 380, "density": 7.85},
        ]

    # ------------------------------------------------------------------
    # 冲压仿真
    # ------------------------------------------------------------------
    def simulate(self, params: dict) -> dict:
        """运行冲压过程仿真

        Returns:
            forces（冲裁/弯曲/拉深力）、production（生产指标）、frames（60帧关键帧）、summary
        """
        try:
            sim = self.simulator(params)
            result = sim.run_full_simulation()
            logger.info(f"冲压仿真完成: 最大力 {result['summary']['max_force_kN']}kN, "
                        f"推荐压机 {result['summary']['recommended_press_tons']}吨")
            return result
        except Exception:
            logger.exception("冲压仿真失败")
            return {"success": False, "error": "冲压仿真失败"}

    def calculate_force(self, params: dict) -> dict:
        """仅计算工艺力（不生成帧）"""
        try:
            sim = self.simulator(params)
            die_type = params.get("die_type", "blanking")
            if die_type == "bending":
                return sim.calculate_bending_force()
            elif die_type == "drawing":
                return sim.calculate_drawing_force()
            return sim.calculate_blanking_force()
        except Exception:
            logger.exception("工艺力计算失败")
            return {"error": "工艺力计算失败"}

    # ------------------------------------------------------------------
    # 几何分析
    # ------------------------------------------------------------------
    def analyze_geometry(self, components: list[dict]) -> dict:
        """对装配进行几何分析（包围盒、干涉、质量、间隙）"""
        try:
            analyzer = self.analyzer(components)
            return analyzer.full_analysis()
        except Exception:
            logger.exception("几何分析失败")
            return {"error": "几何分析失败"}

    def check_interference(self, components: list[dict], tolerance: float = 0.01) -> dict:
        """干涉检查"""
        try:
            analyzer = self.analyzer(components)
            return analyzer.check_interference(tolerance)
        except Exception:
            logger.exception("干涉检查失败")
            return {"error": "干涉检查失败"}

    # ------------------------------------------------------------------
    # 3D 导出
    # ------------------------------------------------------------------
    def export_model(self, assembly: dict, format_type: str, output_dir: str,
                     filename: str = "stamping_die") -> dict:
        """导出 3D 模型

        Args:
            assembly: build_model 返回的装配数据
            format_type: stl / obj / threejs
            output_dir: 输出目录
            filename: 文件名（不含扩展名）
        """
        try:
            exporter = self.exporter(assembly)
            result = exporter.export(format_type, output_dir, filename)
            logger.info(f"3D 导出完成: {result['format']} -> {result['path']}")
            return result
        except Exception:
            logger.exception(f"3D 导出失败 [{format_type}]")
            return {"success": False, "error": f"3D 导出失败: {format_type}"}

    def get_export_formats(self) -> list[dict]:
        """获取支持的导出格式"""
        return [
            {"key": "stl", "label": "STL", "desc": "3D 打印通用格式，三角面片", "extension": ".stl"},
            {"key": "obj", "label": "OBJ", "desc": "通用 3D 模型格式，带材质", "extension": ".obj"},
            {"key": "threejs", "label": "Three.js JSON", "desc": "Three.js 场景格式，可直接加载", "extension": ".json"},
        ]

    # ------------------------------------------------------------------
    # 一键全流程
    # ------------------------------------------------------------------
    def full_pipeline(self, params: dict) -> dict:
        """一键全流程：建模 → 仿真 → 分析

        Returns:
            包含 model / simulation / analysis 三部分结果
        """
        model = self.build_model(params)
        if not model.get("success"):
            return {"success": False, "error": "建模失败", "model": model}

        simulation = self.simulate(params)
        analysis = self.analyze_geometry(model.get("components", []))

        return {
            "success": True,
            "model": model,
            "simulation": simulation,
            "analysis": analysis,
            "summary": {
                "components": model["stats"]["total_components"],
                "weight_g": model["stats"]["total_weight_g"],
                "max_force_kN": simulation.get("summary", {}).get("max_force_kN", 0),
                "press_tons": simulation.get("summary", {}).get("recommended_press_tons", 0),
                "interference": analysis.get("interference", {}).get("interference_count", 0),
                "status": analysis.get("overall_status", "unknown"),
            },
        }
