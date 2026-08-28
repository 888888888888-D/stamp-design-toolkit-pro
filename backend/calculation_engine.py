"""
通用冲压模具核心计算引擎

职责范围：
    提供冲压模具设计中通用的各类力学计算功能（15 种 CalcType），
    包括冲裁力、弯曲力、拉深力、弹簧回弹、排样、模座尺寸等。

与其他模块的关系：
    本模块为【通用计算层】，不包含任何特定行业（端子/家具/汽车）专用逻辑。
    端子专用计算请见 backend/calculation/engine.py（TerminalCalculationEngine），
    该模块包含铜合金材料数据库与端子展开精密计算。

被以下模块使用：
    - backend/ai_workbench.py（AI 工作台调用通用计算）
    - app/services/calculation_service.py（服务层封装）
    - backend/tools/toolbox_engine.py（工具箱引擎）
    - tests/test_calculations.py（单元测试）
"""

import math
from enum import Enum
from dataclasses import dataclass, field
from typing import Any, Optional

from core.constants import (
    N_TO_KN,
    DEFAULT_SAFETY_FACTOR,
    SAFETY_FACTOR_BEND,
    UNLOAD_FORCE_RATIO,
    EJECT_FORCE_RATIO,
    BEND_V_COEFF,
    BEND_U_COEFF,
)


class CalcType(Enum):
    PUNCH_FORCE = "punch_force"
    BEND_FORCE = "bend_force"
    DRAW_FORCE = "draw_force"
    SPRINGBACK = "springback"
    LAYOUT = "layout"
    DIE_SIZE = "die_size"
    PUNCH_LENGTH = "punch_length"
    CLOSING_HEIGHT = "closing_height"
    PUNCH_STRENGTH = "punch_strength"
    GUIDE_CLEARANCE = "guide_clearance"
    STRIPPER_THICKNESS = "stripper_thickness"
    SPRING_FORCE = "spring_force"
    COINING_FORCE = "coining_force"
    FLANGE_FORCE = "flange_force"
    RIB_FORCE = "rib_force"


@dataclass
class CalcInput:
    calc_type: CalcType
    params: dict = field(default_factory=dict)


@dataclass
class CalcResult:
    calc_type: CalcType
    success: bool = True
    values: dict = field(default_factory=dict)
    formulas: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    error: str = ""


class CalculationEngine:
    """冲压模具核心计算引擎"""

    # ================================================================
    # 冲压力计算
    # ================================================================
    def calc_punch_force(self, material_shear_strength: float, thickness: float,
                         perimeter: float, safety_factor: float = DEFAULT_SAFETY_FACTOR) -> dict:
        """冲裁力计算: F = L × t × τ × K

        Returns:
            dict: 包含 punch_force, unload_force, eject_force, total_force 等
        """
        punch_force = perimeter * thickness * material_shear_strength * safety_factor / N_TO_KN  # N -> kN
        unload_force = punch_force * UNLOAD_FORCE_RATIO  # 卸料力约为冲裁力的5%
        eject_force = punch_force * EJECT_FORCE_RATIO    # 推件力约为冲裁力的7%
        total_force = punch_force + unload_force + eject_force

        return {
            "punch_force": round(punch_force, 2),
            "punch_force_unit": "kN",
            "unload_force": round(unload_force, 2),
            "eject_force": round(eject_force, 2),
            "total_force": round(total_force, 2),
            "total_force_kN": round(total_force, 2),
            "formula": "F = L × t × τ × K / 1000",
            "parameters": {
                "material_shear_strength": material_shear_strength,
                "thickness": thickness,
                "perimeter": perimeter,
                "safety_factor": safety_factor,
            }
        }

    # ================================================================
    # 弯曲力计算
    # ================================================================
    def calc_bend_force(self, material_tensile: float, thickness: float,
                        width: float, die_opening: float, bend_type: str = 'V') -> dict:
        """弯曲力计算

        V型弯曲: F = (0.6 × K × b × t² × σb) / (r + t)
        U型弯曲: F = (0.7 × K × b × t × σb)

        Returns:
            dict: 包含弯曲力、单位、公式等
        """
        k = SAFETY_FACTOR_BEND  # 安全系数
        if bend_type.upper() == 'V':
            k_val = BEND_V_COEFF
            force = (k_val * k * width * thickness ** 2 * material_tensile) / (die_opening + thickness) / N_TO_KN
            formula = f"F = (0.6 × K × b × t² × σb) / (V + t) / 1000"
        elif bend_type.upper() == 'U':
            k_val = BEND_U_COEFF
            force = (k_val * k * width * thickness * material_tensile) / N_TO_KN
            formula = "F = (0.7 × K × b × t × σb) / 1000"
        else:
            k_val = BEND_V_COEFF
            force = (k_val * k * width * thickness ** 2 * material_tensile) / (die_opening + thickness) / N_TO_KN
            formula = f"F = (0.6 × K × b × t² × σb) / (V + t) / 1000"

        return {
            "bend_force": round(force, 2),
            "bend_force_unit": "kN",
            "bend_type": bend_type,
            "formula": formula,
            "parameters": {
                "material_tensile": material_tensile,
                "thickness": thickness,
                "width": width,
                "die_opening": die_opening,
                "bend_type": bend_type,
            }
        }

    # ================================================================
    # 拉伸力计算
    # ================================================================
    def calc_draw_force(self, material_tensile: float, thickness: float,
                        blank_diameter: float, punch_diameter: float) -> dict:
        """拉伸力计算: F = π × d × t × σb × K

        Returns:
            dict: 包含拉伸力、拉伸系数、修正系数等
        """
        draw_ratio = punch_diameter / blank_diameter if blank_diameter > 0 else 0
        # 修正(P0-5): 拉伸比m越小(变形越难)K应越大，原映射方向反转
        if draw_ratio > 0.55:
            k_factor = 0.65    # 易拉伸，K小
        elif draw_ratio > 0.50:
            k_factor = 0.72
        elif draw_ratio > 0.45:
            k_factor = 0.79
        else:
            k_factor = 0.86    # 难拉伸，K大

        draw_force = math.pi * punch_diameter * thickness * material_tensile * k_factor / 1000

        return {
            "draw_force": round(draw_force, 2),
            "draw_force_unit": "kN",
            "draw_ratio": round(draw_ratio, 3),
            "k_factor": k_factor,
            "formula": "F = π × d × t × σb × K / 1000",
            "parameters": {
                "material_tensile": material_tensile,
                "thickness": thickness,
                "blank_diameter": blank_diameter,
                "punch_diameter": punch_diameter,
            }
        }

    # ================================================================
    # 回弹计算
    # ================================================================
    def calc_springback(self, material_type: str, thickness: float,
                        inner_radius: float, bend_angle: float) -> dict:
        """回弹计算

        回弹角度 Δα = (α × K × σs × r) / (E × t)

        Returns:
            dict: 包含回弹角度、回弹后角度等
        """
        material_props = {
            "碳钢": {"E": 206000, "sigma_s": 300, "k": 0.015},
            "不锈钢": {"E": 193000, "sigma_s": 350, "k": 0.018},
            "铝合金": {"E": 70000, "sigma_s": 200, "k": 0.012},
            "铜合金": {"E": 105000, "sigma_s": 200, "k": 0.014},
            "钛合金": {"E": 110000, "sigma_s": 800, "k": 0.020},
        }

        if material_type not in material_props:
            from core.common_data import MATERIAL_DB
            if material_type in MATERIAL_DB:
                mat = MATERIAL_DB[material_type]
                E = mat["elastic_modulus"] * 1000
                sigma_s = mat["yield_strength"]
                k = 0.015
            else:
                props = material_props["碳钢"]
                E = props["E"]
                sigma_s = props["sigma_s"]
                k = props["k"]
        else:
            props = material_props[material_type]
            E = props["E"]
            sigma_s = props["sigma_s"]
            k = props["k"]

        if thickness > 0:
            springback_angle = (bend_angle * k * sigma_s * inner_radius) / (E * thickness)
        else:
            springback_angle = 0

        rt_ratio = inner_radius / thickness if thickness > 0 else 0

        return {
            "springback_angle": round(springback_angle, 3),
            "springback_angle_unit": "°",
            "actual_angle": round(bend_angle - springback_angle, 3),
            "actual_angle_unit": "°",
            "rt_ratio": round(rt_ratio, 2),
            "material_type": material_type,
            "formula": "Δα = (α × K × σs × r) / (E × t)",
            "parameters": {
                "material_type": material_type,
                "thickness": thickness,
                "inner_radius": inner_radius,
                "bend_angle": bend_angle,
            }
        }

    # ================================================================
    # 排样计算
    # ================================================================
    def calc_layout(self, part_width: float, part_length: float,
                    strip_width: float, edge_margin: float, bridge_width: float) -> dict:
        """排样计算"""
        step_distance = part_length + bridge_width
        # 修正(P2-7): 防止 part_width + bridge_width 为零时除零
        denom = part_width + bridge_width
        parts_per_row = int((strip_width - 2 * edge_margin + bridge_width) / denom) if denom > 0 else 1
        if parts_per_row < 1:
            parts_per_row = 1

        part_area = part_width * part_length
        used_area = part_area * parts_per_row
        total_area = step_distance * strip_width
        utilization = used_area / total_area * 100 if total_area > 0 else 0

        return {
            "step_distance": round(step_distance, 2),
            "parts_per_row": parts_per_row,
            "utilization_rate": round(utilization, 2),
            "material_utilization": round(utilization, 2),
            "utilization_rate_unit": "%",
            "part_area": round(part_area, 2),
            "total_area": round(total_area, 2),
            "formula": "排样利用率 = 零件面积 / (步距 × 条料宽度) × 100%",
            "parameters": {
                "part_width": part_width,
                "part_length": part_length,
                "strip_width": strip_width,
                "edge_margin": edge_margin,
                "bridge_width": bridge_width,
            }
        }

    # ================================================================
    # 凹模尺寸计算
    # ================================================================
    def calc_die_size(self, punch_diameter: float, thickness: float,
                      material_type: str = "碳钢") -> dict:
        """凹模尺寸计算"""
        gap_table = {
            "碳钢": [0.04, 0.06, 0.08, 0.10, 0.12, 0.15, 0.18, 0.22],
            "不锈钢": [0.05, 0.07, 0.09, 0.12, 0.15, 0.18, 0.22, 0.26],
            "铝合金": [0.03, 0.04, 0.06, 0.08, 0.10, 0.12, 0.15, 0.18],
            "铜合金": [0.03, 0.05, 0.07, 0.09, 0.11, 0.14, 0.17, 0.20],
        }

        gaps = gap_table.get(material_type, gap_table["碳钢"])
        # 修正(P0-9): 原int(thickness)-1导致t≥1.0mm取值下移一档，间隙偏小30-50%
        # 间隙表档位: [≤0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, ≥5.0]mm
        import bisect
        thickness_tiers = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0]
        t_idx = bisect.bisect_right(thickness_tiers, thickness - 0.001)
        t_idx = min(t_idx, len(gaps) - 1)
        unilateral_gap = gaps[t_idx]

        die_diameter = punch_diameter + 2 * unilateral_gap
        die_wall_thickness = max(20, 30 + thickness * 5)

        return {
            "die_diameter": round(die_diameter, 3),
            "unilateral_gap": unilateral_gap,
            "die_wall_thickness": round(die_wall_thickness, 1),
            "unit": "mm",
            "formula": "凹模直径 = 凸模直径 + 2 × 单边间隙",
            "parameters": {
                "punch_diameter": punch_diameter,
                "thickness": thickness,
                "material_type": material_type,
            }
        }

    # ================================================================
    # 凸模长度计算
    # ================================================================
    def calc_punch_length(self, fixed_plate_thickness: float,
                          pad_plate_thickness: float, stripper_thickness: float,
                          safety_distance: float = 10.0) -> dict:
        """凸模长度计算"""
        total_length = fixed_plate_thickness + pad_plate_thickness + stripper_thickness + safety_distance

        return {
            "punch_length": round(total_length, 2),
            "unit": "mm",
            "formula": "L = 固定板厚度 + 垫板厚度 + 卸料板厚度 + 安全距离",
            "components": {
                "fixed_plate": fixed_plate_thickness,
                "pad_plate": pad_plate_thickness,
                "stripper": stripper_thickness,
                "safety_distance": safety_distance,
            }
        }

    # ================================================================
    # 闭合高度计算
    # ================================================================
    def calc_closing_height(self, die_height: float, punch_height: float,
                            stripper_height: float) -> dict:
        """闭合高度计算"""
        closing_height = die_height + punch_height + stripper_height

        return {
            "closing_height": round(closing_height, 2),
            "unit": "mm",
            "formula": "H = 凹模高度 + 凸模高度 + 卸料板高度",
            "components": {
                "die_height": die_height,
                "punch_height": punch_height,
                "stripper_height": stripper_height,
            }
        }

    # ================================================================
    # 凸模强度校核
    # ================================================================
    # 凸模材料许用压应力(MPa) - 修正(P1-19): 原代码误用板料抗剪强度当凸模许用应力
    PUNCH_ALLOWABLE_STRESS = {
        "SKD11": 1800, "DC53": 1900, "SKH51": 2000,
        "Cr12MoV": 1700, "ASP60": 2200, "默认": 1500,
    }

    def calc_punch_strength(self, punch_diameter: float, punch_length: float,
                            material_shear: float, punching_force: float,
                            punch_material: str = "默认") -> dict:
        """凸模强度校核

        修正(P1-19): 凸模许用压应力应使用凸模材料本身属性，而非板料抗剪强度×1.5
        """
        area = math.pi * (punch_diameter / 2) ** 2
        compressive_stress = punching_force * 1000 / area if area > 0 else 0
        # 修正: 使用凸模材料的许用压应力
        allowable_stress = self.PUNCH_ALLOWABLE_STRESS.get(punch_material, self.PUNCH_ALLOWABLE_STRESS["默认"])
        slenderness_ratio = punch_length / punch_diameter if punch_diameter > 0 else 0
        is_safe = compressive_stress <= allowable_stress and slenderness_ratio <= 10

        return {
            "is_safe": is_safe,
            "compressive_stress": round(compressive_stress, 2),
            "compressive_stress_unit": "MPa",
            "allowable_stress": round(allowable_stress, 2),
            "punch_material": punch_material,
            "slenderness_ratio": round(slenderness_ratio, 2),
            "formula": "σ = F / A, λ = L / d",
            "parameters": {
                "punch_diameter": punch_diameter,
                "punch_length": punch_length,
                "material_shear": material_shear,
                "punching_force": punching_force,
                "punch_material": punch_material,
            }
        }

    # ================================================================
    # 导柱/导套间隙计算
    # ================================================================
    def calc_guide_clearance(self, guide_diameter: float,
                             fit_type: str = 'H7/h6') -> dict:
        """导柱/导套间隙计算"""
        fit_clearances = {
            'H7/h6': (0.008, 0.025),
            'H7/g6': (0.012, 0.035),
            'H7/f7': (0.020, 0.050),
        }

        min_clearance, max_clearance = fit_clearances.get(fit_type, fit_clearances['H7/h6'])

        return {
            "min_clearance": min_clearance,
            "max_clearance": max_clearance,
            "fit_type": fit_type,
            "guide_diameter": guide_diameter,
            "unit": "mm",
            "standard": "GB/T 2861",
            "formula": "根据配合类型查表确定"
        }

    # ================================================================
    # 卸料板厚度计算
    # ================================================================
    def calc_stripper_thickness(self, punching_force: float,
                                stripper_type: str = 'fixed') -> dict:
        """卸料板厚度计算"""
        # 修正(P2-8): 负力值在Python中会产生复数，取绝对值保护
        abs_force = abs(punching_force)
        if stripper_type == 'fixed':
            thickness = 0.7 * (abs_force ** (1 / 3))
        else:
            thickness = 0.5 * (abs_force ** (1 / 3)) + 10

        return {
            "stripper_thickness": round(thickness, 2),
            "unit": "mm",
            "stripper_type": stripper_type,
            "formula": "固定: H = 0.7 × ³√F  弹性: H = 0.5 × ³√F + 10",
            "recommended": max(15, round(thickness / 5) * 5)
        }

    # ================================================================
    # 弹簧力计算
    # ================================================================
    def calc_spring_force(self, required_force: float, stroke: float,
                          spring_type: str = 'rectangular') -> dict:
        """弹簧力计算"""
        spring_force = required_force * 1.3
        preload = stroke * 0.1
        spring_constant = spring_force / stroke if stroke > 0 else 0

        return {
            "spring_force": round(spring_force, 2),
            "spring_force_unit": "N",
            "preload": round(preload, 2),
            "spring_constant": round(spring_constant, 4),
            "spring_constant_unit": "N/mm",
            "spring_type": spring_type,
            "formula": "F_spring = 1.3 × F_required",
            "parameters": {
                "required_force": required_force,
                "stroke": stroke,
            }
        }

    # ================================================================
    # 压印力计算
    # ================================================================
    def calc_coining_force(self, material_tensile: float, thickness: float,
                           coining_area: float, coining_depth: float = 0.5,
                           coining_ratio: float = 0.3) -> dict:
        """压印力计算: F = σb × A × K_coining

        压印是通过模具使材料产生局部塑性变形的工艺，
        所需力与材料抗拉强度、压印面积和压印深度比有关。

        Args:
            material_tensile: 材料抗拉强度 (MPa)
            thickness: 板料厚度 (mm)
            coining_area: 压印面积 (mm²)
            coining_depth: 压印深度 (mm)
            coining_ratio: 压印深度比 (压印深度/料厚)

        Returns:
            dict: 包含压印力、单位面积压印力等
        """
        # 压印力 = 抗拉强度 × 面积 × 系数(与压印深度比相关)
        # 深度比越大，所需力越大
        depth_factor = 1.0 + coining_ratio * 2.0  # 深度影响系数
        coining_force = material_tensile * coining_area * depth_factor / 1000  # N -> kN

        # 单位面积压印力
        unit_pressure = coining_force * 1000 / coining_area if coining_area > 0 else 0

        # 压印深度是否合理
        max_depth = thickness * 0.5  # 最大压印深度建议为料厚的50%
        depth_warning = ""
        if coining_depth > max_depth:
            depth_warning = f"压印深度({coining_depth}mm)超过建议最大值({max_depth:.2f}mm)，可能导致材料断裂"

        return {
            "coining_force": round(coining_force, 2),
            "coining_force_unit": "kN",
            "unit_pressure": round(unit_pressure, 2),
            "unit_pressure_unit": "MPa",
            "depth_factor": round(depth_factor, 3),
            "coining_ratio": coining_ratio,
            "warning": depth_warning,
            "formula": "F = σb × A × (1 + 2K_depth)",
            "parameters": {
                "material_tensile": material_tensile,
                "thickness": thickness,
                "coining_area": coining_area,
                "coining_depth": coining_depth,
                "coining_ratio": coining_ratio,
            }
        }

    # ================================================================
    # 翻边力计算
    # ================================================================
    def calc_flange_force(self, material_tensile: float, thickness: float,
                          hole_diameter: float, flange_height: float,
                          safety_factor: float = 1.3) -> dict:
        """翻边力计算: F = π × d × t × σb × K

        翻边是在预先冲孔的板料上，沿孔周围形成凸缘的成形工艺。

        Args:
            material_tensile: 材料抗拉强度 (MPa)
            thickness: 板料厚度 (mm)
            hole_diameter: 预冲孔直径 (mm)
            flange_height: 翻边高度 (mm)
            safety_factor: 安全系数

        Returns:
            dict: 包含翻边力、翻边系数等
        """
        # 翻边系数 K = d/D (预冲孔直径/翻边后孔直径)
        # 翻边后孔径 ≈ 预冲孔径 + 2×翻边高度
        flange_diameter = hole_diameter + 2 * flange_height
        flange_ratio = hole_diameter / flange_diameter if flange_diameter > 0 else 0

        # 翻边力计算
        flange_force = math.pi * hole_diameter * thickness * material_tensile * (1 - flange_ratio) * safety_factor / 1000

        # 翻边系数判断
        if flange_ratio > 0.8:
            process_quality = "良好"
        elif flange_ratio > 0.6:
            process_quality = "可行"
        else:
            process_quality = "困难，可能需要多道工序"

        # 最小翻边系数参考
        min_ratio_table = {
            "碳钢": 0.65, "不锈钢": 0.60, "铝合金": 0.70, "铜合金": 0.68
        }

        return {
            "flange_force": round(flange_force, 2),
            "flange_force_unit": "kN",
            "flange_ratio": round(flange_ratio, 3),
            "flange_diameter": round(flange_diameter, 2),
            "process_quality": process_quality,
            "formula": "F = π × d × t × σb × (1 - K) × K_safety / 1000",
            "parameters": {
                "material_tensile": material_tensile,
                "thickness": thickness,
                "hole_diameter": hole_diameter,
                "flange_height": flange_height,
                "safety_factor": safety_factor,
            }
        }

    # ================================================================
    # 压筋力计算
    # ================================================================
    def calc_rib_force(self, material_tensile: float, thickness: float,
                       rib_width: float, rib_length: float,
                       rib_height: float = 1.0,
                       safety_factor: float = 1.3) -> dict:
        """压筋力计算: F = σb × A_rib × K

        压筋是在板料上压出加强筋的成形工艺，
        所需力与筋的截面积和材料强度相关。

        Args:
            material_tensile: 材料抗拉强度 (MPa)
            thickness: 板料厚度 (mm)
            rib_width: 筋宽 (mm)
            rib_length: 筋长 (mm)
            rib_height: 筋高 (mm)
            safety_factor: 安全系数

        Returns:
            dict: 包含压筋力、筋截面积等
        """
        # 筋的近似截面积（梯形截面估算）
        rib_section_area = (rib_width + rib_width * 0.6) / 2 * rib_height  # 梯形面积

        # 压筋变形面积
        deform_area = rib_section_area * rib_length / rib_height if rib_height > 0 else 0

        # 压筋力 = 材料抗拉强度 × 变形截面积 × 系数
        # 系数与筋高/料厚比相关
        height_ratio = rib_height / thickness if thickness > 0 else 0
        form_factor = 1.0 + height_ratio * 0.5  # 成形系数

        rib_force = material_tensile * rib_section_area * form_factor * safety_factor * rib_length / 1000

        # 筋高是否合理
        max_height = thickness * 2.0  # 筋高一般不超过料厚的2倍
        height_warning = ""
        if rib_height > max_height:
            height_warning = f"筋高({rib_height}mm)超过建议最大值({max_height:.2f}mm)"

        return {
            "rib_force": round(rib_force, 2),
            "rib_force_unit": "kN",
            "rib_section_area": round(rib_section_area, 3),
            "rib_section_area_unit": "mm²",
            "height_ratio": round(height_ratio, 2),
            "form_factor": round(form_factor, 3),
            "warning": height_warning,
            "formula": "F = σb × A_section × K_form × K_safety × L / 1000",
            "parameters": {
                "material_tensile": material_tensile,
                "thickness": thickness,
                "rib_width": rib_width,
                "rib_length": rib_length,
                "rib_height": rib_height,
                "safety_factor": safety_factor,
            }
        }

    # ================================================================
    # 统一计算入口
    # ================================================================
    def calculate(self, calc_type: CalcType, params: dict) -> CalcResult:
        """统一计算入口"""
        calc_map = {
            CalcType.PUNCH_FORCE: lambda: self.calc_punch_force(
                params.get("material_shear_strength", 300),
                params.get("thickness", 1.0),
                params.get("perimeter", 100),
                params.get("safety_factor", 1.3)
            ),
            CalcType.BEND_FORCE: lambda: self.calc_bend_force(
                params.get("material_tensile", 400),
                params.get("thickness", 1.0),
                params.get("width", 50),
                params.get("die_opening", 8),
                params.get("bend_type", "V")
            ),
            CalcType.DRAW_FORCE: lambda: self.calc_draw_force(
                params.get("material_tensile", 400),
                params.get("thickness", 1.0),
                params.get("blank_diameter", 100),
                params.get("punch_diameter", 50)
            ),
            CalcType.SPRINGBACK: lambda: self.calc_springback(
                params.get("material_type", "碳钢"),
                params.get("thickness", 1.0),
                params.get("inner_radius", 5.0),
                params.get("bend_angle", 90)
            ),
            CalcType.LAYOUT: lambda: self.calc_layout(
                params.get("part_width", 50),
                params.get("part_length", 100),
                params.get("strip_width", 200),
                params.get("edge_margin", 3),
                params.get("bridge_width", 3)
            ),
            CalcType.DIE_SIZE: lambda: self.calc_die_size(
                params.get("punch_diameter", 10),
                params.get("thickness", 1.0),
                params.get("material_type", "碳钢")
            ),
            CalcType.PUNCH_LENGTH: lambda: self.calc_punch_length(
                params.get("fixed_plate_thickness", 20),
                params.get("pad_plate_thickness", 10),
                params.get("stripper_thickness", 15),
                params.get("safety_distance", 10)
            ),
            CalcType.CLOSING_HEIGHT: lambda: self.calc_closing_height(
                params.get("die_height", 50),
                params.get("punch_height", 40),
                params.get("stripper_height", 15)
            ),
            CalcType.PUNCH_STRENGTH: lambda: self.calc_punch_strength(
                params.get("punch_diameter", 10),
                params.get("punch_length", 60),
                params.get("material_shear", 300),
                params.get("punching_force", 50)
            ),
            CalcType.GUIDE_CLEARANCE: lambda: self.calc_guide_clearance(
                params.get("guide_diameter", 25),
                params.get("fit_type", "H7/h6")
            ),
            CalcType.STRIPPER_THICKNESS: lambda: self.calc_stripper_thickness(
                params.get("punching_force", 50) * 1000,  # 修正(P1-18): kN→N转换，公式期望N
                params.get("stripper_type", "fixed")
            ),
            CalcType.SPRING_FORCE: lambda: self.calc_spring_force(
                params.get("required_force", 500),
                params.get("stroke", 10),
                params.get("spring_type", "rectangular")
            ),
            CalcType.COINING_FORCE: lambda: self.calc_coining_force(
                params.get("material_tensile", 400),
                params.get("thickness", 1.0),
                params.get("coining_area", 100),
                params.get("coining_depth", 0.5),
                params.get("coining_ratio", 0.3)
            ),
            CalcType.FLANGE_FORCE: lambda: self.calc_flange_force(
                params.get("material_tensile", 400),
                params.get("thickness", 1.0),
                params.get("hole_diameter", 20),
                params.get("flange_height", 5),
                params.get("safety_factor", 1.3)
            ),
            CalcType.RIB_FORCE: lambda: self.calc_rib_force(
                params.get("material_tensile", 400),
                params.get("thickness", 1.0),
                params.get("rib_width", 5),
                params.get("rib_length", 50),
                params.get("rib_height", 1.0),
                params.get("safety_factor", 1.3)
            ),
        }

        # C08：输入哈希缓存，相同入参直接命中，避免重复计算
        from core.calc_cache import make_cache_key, default_cache
        cache_key = make_cache_key(calc_type, params)
        cached = default_cache.get(cache_key)
        if cached is not None:
            return cached

        try:
            if calc_type in calc_map:
                values = calc_map[calc_type]()
                result = CalcResult(calc_type=calc_type, success=True, values=values)
            else:
                result = CalcResult(calc_type=calc_type, success=False,
                                  error=f"不支持的计算类型: {calc_type}")
        except Exception:
            from core.logger import logger
            logger.exception(f"计算失败: {calc_type}")
            result = CalcResult(calc_type=calc_type, success=False, error="计算失败，请稍后重试")
            return result

        # 仅缓存成功结果；失败结果不缓存，便于瞬态错误重试
        # 任务三：带 category 标签，便于按类型失效（材料库更新时仅清材料相关）
        default_cache.put(cache_key, result, category="calculation")
        return result


_engine_instance = None


def get_engine() -> CalculationEngine:
    global _engine_instance
    if _engine_instance is None:
        _engine_instance = CalculationEngine()
    return _engine_instance