"""
端子专用工艺计算引擎

职责范围：
    提供端子设计所需的精密展开计算和性能辅助计算功能，
    支持小家电全品类端子：电源插片、快接端子、冷压端子、弹片接触端子等。
    内置铜合金材料数据库（C5191/C5210/C17200/C2680/C70250/SUS301 等）。

与其他模块的关系：
    本模块为【端子行业专用计算层】，与通用冲压计算分离。
    通用冲压模具计算（冲裁力/弯曲力/拉深力等 15 种 CalcType）请见
    backend/calculation_engine.py（CalculationEngine）。

被以下模块使用：
    - backend/ai_workbench.py（AI 工作台调用端子计算）
    - app/services/calculation_service.py（get_terminal_engine 服务封装）
"""

import math
from dataclasses import dataclass, field
from typing import Optional, Union, List, Dict

# ==============================================================================
# 端子材料数据库（端子专用）
# ==============================================================================
TERMINAL_MATERIALS = {
    "C5191": {
        "name": "磷青铜 C5191",
        "density": 8.80,
        "shear_strength": 380,
        "elastic_modulus": 110,
        "yield_strength": 310,
        "k_factor": 0.36,
        "springback_factor": 1.0,
        "hardness": "H",
        "category": "铜合金",
        "conductivity": 18,
        "elongation": 8
    },
    "C5210": {
        "name": "磷青铜 C5210",
        "density": 8.80,
        "shear_strength": 400,
        "elastic_modulus": 110,
        "yield_strength": 340,
        "k_factor": 0.36,
        "springback_factor": 1.05,
        "hardness": "EH",
        "category": "铜合金",
        "conductivity": 16,
        "elongation": 5
    },
    "C17200": {
        "name": "铍铜 C17200",
        "density": 8.25,
        "shear_strength": 550,
        "elastic_modulus": 128,
        "yield_strength": 480,
        "k_factor": 0.38,
        "springback_factor": 1.2,
        "hardness": "H",
        "category": "铜合金",
        "conductivity": 22,
        "elongation": 4
    },
    "C2680": {
        "name": "黄铜 C2680",
        "density": 8.50,
        "shear_strength": 320,
        "elastic_modulus": 105,
        "yield_strength": 200,
        "k_factor": 0.35,
        "springback_factor": 0.9,
        "hardness": "1/2H",
        "category": "铜合金",
        "conductivity": 30,
        "elongation": 35
    },
    "C70250": {
        "name": "铜镍锡 C70250",
        "density": 8.85,
        "shear_strength": 520,
        "elastic_modulus": 120,
        "yield_strength": 450,
        "k_factor": 0.37,
        "springback_factor": 1.15,
        "hardness": "H",
        "category": "铜合金",
        "conductivity": 35,
        "elongation": 6
    },
    "SUS301": {
        "name": "不锈钢 SUS301",
        "density": 7.93,
        "shear_strength": 530,
        "elastic_modulus": 193,
        "yield_strength": 205,
        "k_factor": 0.42,
        "springback_factor": 1.5,
        "hardness": "1/2H",
        "category": "不锈钢",
        "conductivity": 2,
        "elongation": 15
    },
    "SUS304": {
        "name": "不锈钢 SUS304",
        "density": 7.93,
        "shear_strength": 520,
        "elastic_modulus": 193,
        "yield_strength": 205,
        "k_factor": 0.40,
        "springback_factor": 1.4,
        "hardness": "H",
        "category": "不锈钢",
        "conductivity": 2,
        "elongation": 40
    },
    "T2": {
        "name": "紫铜 T2",
        "density": 8.96,
        "shear_strength": 220,
        "elastic_modulus": 110,
        "yield_strength": 70,
        "k_factor": 0.35,
        "springback_factor": 0.7,
        "hardness": "软态",
        "category": "紫铜",
        "conductivity": 100,
        "elongation": 45
    },
    "H62": {
        "name": "黄铜 H62",
        "density": 8.43,
        "shear_strength": 300,
        "elastic_modulus": 100,
        "yield_strength": 180,
        "k_factor": 0.35,
        "springback_factor": 0.85,
        "hardness": "1/2H",
        "category": "铜合金",
        "conductivity": 28,
        "elongation": 30
    },
    "H65": {
        "name": "黄铜 H65",
        "density": 8.40,
        "shear_strength": 320,
        "elastic_modulus": 105,
        "yield_strength": 200,
        "k_factor": 0.35,
        "springback_factor": 0.88,
        "hardness": "1/2H",
        "category": "铜合金",
        "conductivity": 30,
        "elongation": 35
    },
    "SPTE": {
        "name": "镀锡钢带 SPTE",
        "density": 7.85,
        "shear_strength": 350,
        "elastic_modulus": 206,
        "yield_strength": 280,
        "k_factor": 0.40,
        "springback_factor": 1.3,
        "hardness": "H",
        "category": "钢带",
        "conductivity": 8,
        "elongation": 15
    }
}


@dataclass
class UnfoldResult:
    """展开计算结果"""
    success: bool = True
    unfolded_length: float = 0.0
    details: dict = field(default_factory=dict)
    formula: str = ""
    warnings: List[str] = field(default_factory=list)
    error: str = ""


@dataclass
class SpringbackResult:
    """回弹补偿结果"""
    success: bool = True
    springback_angle: float = 0.0
    compensated_angle: float = 0.0
    punch_angle: float = 0.0
    die_angle: float = 0.0
    details: dict = field(default_factory=dict)
    error: str = ""


@dataclass
class ContactForceResult:
    """插拔力计算结果"""
    success: bool = True
    insertion_force: float = 0.0
    retention_force: float = 0.0
    min_retention: float = 0.0
    max_insertion: float = 0.0
    details: dict = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)
    error: str = ""


class TerminalCalculationEngine:
    """端子专用工艺计算引擎"""

    def __init__(self):
        self._materials = TERMINAL_MATERIALS

    def _get_material(self, material: Union[str, dict]) -> dict:
        """解析材料参数"""
        if isinstance(material, str):
            return self._materials.get(material, self._materials["C5191"])
        return material

    def _calc_bend_allowance(self, k_factor: float, thickness: float,
                             inner_radius: float, bend_angle: float) -> float:
        """计算弯曲补偿量 (Bend Allowance)"""
        return (math.pi * (inner_radius + k_factor * thickness) * bend_angle) / 180

    def _calc_bend_deduction(self, k_factor: float, thickness: float,
                             inner_radius: float, bend_angle: float) -> float:
        """计算弯曲扣除量 (Bend Deduction)"""
        ba = self._calc_bend_allowance(k_factor, thickness, inner_radius, bend_angle)
        outer_setback = 2 * (inner_radius + thickness) * math.tan(math.radians(bend_angle / 2))
        return outer_setback - ba

    # ==========================================================================
    # 精密展开计算
    # ==========================================================================

    def calc_l_bend(self, material: Union[str, dict], thickness: float,
                    leg1: float, leg2: float, inner_radius: float,
                    bend_angle: float = 90) -> UnfoldResult:
        """L型折弯展开计算"""
        mat = self._get_material(material)
        k_factor = mat.get("k_factor", 0.35)
        bd = self._calc_bend_deduction(k_factor, thickness, inner_radius, bend_angle)
        unfolded_length = leg1 + leg2 - bd

        return UnfoldResult(
            success=True,
            unfolded_length=round(unfolded_length, 4),
            details={
                "leg1": leg1,
                "leg2": leg2,
                "bend_angle": bend_angle,
                "inner_radius": inner_radius,
                "k_factor": k_factor,
                "bend_allowance": round(self._calc_bend_allowance(k_factor, thickness, inner_radius, bend_angle), 4),
                "bend_deduction": round(bd, 4),
                "material": mat["name"]
            },
            formula="L = A + B - BD"
        )

    def calc_u_bend(self, material: Union[str, dict], thickness: float,
                    base: float, legs: float, inner_radius: float) -> UnfoldResult:
        """U型折弯展开计算"""
        mat = self._get_material(material)
        k_factor = mat.get("k_factor", 0.35)
        bd = self._calc_bend_deduction(k_factor, thickness, inner_radius, 90)
        unfolded_length = base + 2 * legs - 2 * bd

        return UnfoldResult(
            success=True,
            unfolded_length=round(unfolded_length, 4),
            details={
                "base": base,
                "legs": legs,
                "inner_radius": inner_radius,
                "k_factor": k_factor,
                "bend_deduction": round(bd, 4),
                "material": mat["name"]
            },
            formula="L = B + 2 × H - 2 × BD"
        )

    def calc_z_bend(self, material: Union[str, dict], thickness: float,
                    top: float, middle: float, bottom: float,
                    inner_radius: float) -> UnfoldResult:
        """Z型折弯展开计算"""
        mat = self._get_material(material)
        k_factor = mat.get("k_factor", 0.35)
        bd = self._calc_bend_deduction(k_factor, thickness, inner_radius, 90)
        unfolded_length = top + middle + bottom - 2 * bd

        return UnfoldResult(
            success=True,
            unfolded_length=round(unfolded_length, 4),
            details={
                "top": top,
                "middle": middle,
                "bottom": bottom,
                "inner_radius": inner_radius,
                "k_factor": k_factor,
                "bend_deduction": round(bd, 4),
                "material": mat["name"]
            },
            formula="L = A + B + C - 2 × BD"
        )

    def calc_hemming(self, material: Union[str, dict], thickness: float,
                     length: float, hem_type: str = "flat") -> UnfoldResult:
        """卷边折弯展开计算"""
        mat = self._get_material(material)
        if hem_type == "flat":
            hem_allowance = 1.5 * thickness
        elif hem_type == "open":
            hem_allowance = 2.0 * thickness
        else:
            hem_allowance = 1.5 * thickness

        unfolded_length = length + hem_allowance

        return UnfoldResult(
            success=True,
            unfolded_length=round(unfolded_length, 4),
            details={
                "length": length,
                "hem_type": hem_type,
                "hem_allowance": round(hem_allowance, 4),
                "material": mat["name"]
            },
            formula=f"L = A + {hem_allowance/thickness}t"
        )

    def calc_curl(self, material: Union[str, dict], thickness: float,
                  straight_length: float, inner_diameter: float) -> UnfoldResult:
        """卷圆展开计算"""
        mat = self._get_material(material)
        k_factor = mat.get("k_factor", 0.35)
        neutral_radius = inner_diameter / 2 + k_factor * thickness
        circumference = math.pi * (inner_diameter + 2 * k_factor * thickness)
        unfolded_length = straight_length + circumference / 2

        return UnfoldResult(
            success=True,
            unfolded_length=round(unfolded_length, 4),
            details={
                "straight_length": straight_length,
                "inner_diameter": inner_diameter,
                "neutral_radius": round(neutral_radius, 4),
                "circumference": round(circumference, 4),
                "k_factor": k_factor,
                "material": mat["name"]
            },
            formula="L = 直线段 + π × (D + 2Kt)"
        )

    def calc_rib(self, material: Union[str, dict], thickness: float,
                 length: float, rib_height: float) -> UnfoldResult:
        """压筋展开计算"""
        mat = self._get_material(material)
        rib_allowance = rib_height * 1.6
        unfolded_length = length + rib_allowance

        return UnfoldResult(
            success=True,
            unfolded_length=round(unfolded_length, 4),
            details={
                "length": length,
                "rib_height": rib_height,
                "rib_allowance": round(rib_allowance, 4),
                "material": mat["name"]
            },
            formula="L = 长度 + 1.6 × 筋高"
        )

    def calc_emboss(self, material: Union[str, dict], thickness: float,
                    base_length: float, boss_height: float) -> UnfoldResult:
        """凸包展开计算"""
        mat = self._get_material(material)
        boss_allowance = boss_height * 1.4
        unfolded_length = base_length + boss_allowance

        return UnfoldResult(
            success=True,
            unfolded_length=round(unfolded_length, 4),
            details={
                "base_length": base_length,
                "boss_height": boss_height,
                "boss_allowance": round(boss_allowance, 4),
                "material": mat["name"]
            },
            formula="L = 基础长度 + 1.4 × 凸包高度"
        )

    def calc_eyelet(self, material: Union[str, dict], thickness: float,
                    base_length: float, hole_diameter: float) -> UnfoldResult:
        """鱼眼展开计算"""
        mat = self._get_material(material)
        eyelet_allowance = math.pi * hole_diameter / 2
        unfolded_length = base_length + eyelet_allowance

        return UnfoldResult(
            success=True,
            unfolded_length=round(unfolded_length, 4),
            details={
                "base_length": base_length,
                "hole_diameter": hole_diameter,
                "eyelet_allowance": round(eyelet_allowance, 4),
                "material": mat["name"]
            },
            formula="L = 基础长度 + π × D / 2"
        )

    def calc_piercing(self, material: Union[str, dict], thickness: float,
                      base_length: float, pierce_depth: float) -> UnfoldResult:
        """刺破展开计算"""
        mat = self._get_material(material)
        piercing_allowance = pierce_depth * 1.2
        unfolded_length = base_length + piercing_allowance

        return UnfoldResult(
            success=True,
            unfolded_length=round(unfolded_length, 4),
            details={
                "base_length": base_length,
                "pierce_depth": pierce_depth,
                "piercing_allowance": round(piercing_allowance, 4),
                "material": mat["name"]
            },
            formula="L = 基础长度 + 1.2 × 刺破深度"
        )

    def calc_flange(self, material: Union[str, dict], thickness: float,
                    base_length: float, flange_height: float,
                    inner_radius: float) -> UnfoldResult:
        """翻边抽芽展开计算"""
        mat = self._get_material(material)
        k_factor = mat.get("k_factor", 0.35)
        bend_allowance = self._calc_bend_allowance(k_factor, thickness, inner_radius, 90)
        unfolded_length = base_length + flange_height - bend_allowance

        return UnfoldResult(
            success=True,
            unfolded_length=round(unfolded_length, 4),
            details={
                "base_length": base_length,
                "flange_height": flange_height,
                "inner_radius": inner_radius,
                "k_factor": k_factor,
                "bend_allowance": round(bend_allowance, 4),
                "material": mat["name"]
            },
            formula="L = 基础长度 + 翻边高度 - BA"
        )

    # ==========================================================================
    # 回弹补偿计算
    # ==========================================================================

    def calc_springback(self, material: Union[str, dict], thickness: float,
                        inner_radius: float, target_angle: float) -> SpringbackResult:
        """回弹补偿计算"""
        mat = self._get_material(material)
        E = mat.get("elastic_modulus", 110) * 1000
        sigma_s = mat.get("yield_strength", 310)
        springback_factor = mat.get("springback_factor", 1.0)

        rt_ratio = inner_radius / thickness if thickness > 0 else 0

        if rt_ratio <= 0.5:
            springback_angle = 5.0 * springback_factor
        elif rt_ratio <= 1.0:
            springback_angle = 3.5 * springback_factor
        elif rt_ratio <= 2.0:
            springback_angle = 2.0 * springback_factor
        elif rt_ratio <= 3.0:
            springback_angle = 1.2 * springback_factor
        elif rt_ratio <= 5.0:
            springback_angle = 0.8 * springback_factor
        else:
            springback_angle = 0.5 * springback_factor

        punch_angle = target_angle + springback_angle
        die_angle = target_angle

        return SpringbackResult(
            success=True,
            springback_angle=round(springback_angle, 2),
            compensated_angle=round(punch_angle, 2),
            punch_angle=round(punch_angle, 2),
            die_angle=round(die_angle, 2),
            details={
                "rt_ratio": round(rt_ratio, 2),
                "material": mat["name"],
                "springback_factor": springback_factor,
                "elastic_modulus": E,
                "yield_strength": sigma_s
            }
        )

    # ==========================================================================
    # 端子性能辅助计算
    # ==========================================================================

    def calc_contact_force(self, material: Union[str, dict], thickness: float,
                           contact_width: float, normal_force: float,
                           friction_coeff: float = 0.15,
                           num_contacts: int = 2, stroke: float = 6.0) -> ContactForceResult:
        """插拔力估算"""
        mat = self._get_material(material)

        insertion_force = normal_force * friction_coeff * num_contacts
        retention_force = normal_force * num_contacts

        min_retention = 1.0
        max_insertion = 50.0

        warnings = []
        if retention_force < min_retention:
            warnings.append(f"保持力 {retention_force:.2f}N 低于最小值 {min_retention}N")
        if insertion_force > max_insertion:
            warnings.append(f"插入力 {insertion_force:.2f}N 超过最大值 {max_insertion}N")

        return ContactForceResult(
            success=True,
            insertion_force=round(insertion_force, 2),
            retention_force=round(retention_force, 2),
            min_retention=min_retention,
            max_insertion=max_insertion,
            details={
                "normal_force": normal_force,
                "friction_coeff": friction_coeff,
                "num_contacts": num_contacts,
                "stroke": stroke,
                "material": mat["name"],
                "thickness": thickness,
                "contact_width": contact_width
            },
            warnings=warnings
        )

    def calc_piercing_force(self, material: Union[str, dict], thickness: float,
                            wire_diameter: float, num_pins: int = 2) -> dict:
        """刺破力计算"""
        mat = self._get_material(material)
        shear_strength = mat.get("shear_strength", 380)

        perimeter = math.pi * wire_diameter
        piercing_force = perimeter * thickness * shear_strength * num_pins * 1.3 / 1000  # 含安全系数1.3

        wire_retention_force = piercing_force * 0.6

        return {
            "piercing_force": round(piercing_force, 2),
            "wire_retention_force": round(wire_retention_force, 2),
            "unit": "kN",
            "recommended_pin_diameter": round(wire_diameter * 0.8, 2),
            "clearance": round(thickness * 0.05, 3),
            "material": mat["name"],
            "formula": "F = π × d × t × τ × n / 1000"
        }

    def calc_contact_resistance(self, material: Union[str, dict],
                                plating: str = "tin", plating_thickness: float = 0.005,
                                contact_area: float = 1.0) -> dict:
        """接触电阻参考"""
        mat = self._get_material(material)

        plating_resistivity = {
            "tin": 0.00015,
            "nickel": 0.00007,
            "gold": 0.00002,
            "silver": 0.000016,
            "palladium": 0.00012
        }

        resistivity = plating_resistivity.get(plating, 0.00015)

        r_coating = resistivity / (plating_thickness * contact_area) if plating_thickness > 0 else 0
        r_base = 0.000017 / contact_area

        total_resistance = r_coating + r_base + 2.0

        plating_info = {
            "tin": {"description": "镀锡", "contact_resistance": "中等", "cost": "低"},
            "nickel": {"description": "镀镍", "contact_resistance": "低", "cost": "中等"},
            "gold": {"description": "镀金", "contact_resistance": "极低", "cost": "高"},
            "silver": {"description": "镀银", "contact_resistance": "极低", "cost": "高"},
            "palladium": {"description": "镀钯", "contact_resistance": "低", "cost": "高"}
        }

        return {
            "contact_resistance": round(total_resistance, 3),
            "unit": "mΩ",
            "plating": plating_info.get(plating, {"description": plating, "contact_resistance": "未知", "cost": "未知"}),
            "plating_thickness": plating_thickness,
            "contact_area": contact_area,
            "material": mat["name"],
            "contributions": {
                "coating_resistance": round(r_coating, 3),
                "base_resistance": round(r_base, 3),
                "constriction_resistance": 2.0
            }
        }

    def calc_curl_roundness(self, material: Union[str, dict], thickness: float,
                            inner_diameter: float) -> dict:
        """卷圆圆度校验"""
        mat = self._get_material(material)
        springback_factor = mat.get("springback_factor", 1.0)

        rt_ratio = inner_diameter / thickness if thickness > 0 else 0  # 修正(P0-7): inner_radius→inner_diameter
        diameter_variation = (inner_diameter * springback_factor * 0.02) / (rt_ratio + 1)
        outer_diameter = inner_diameter + 2 * thickness

        quality_level = "优秀" if diameter_variation < 0.01 else "良好" if diameter_variation < 0.02 else "一般"

        return {
            "inner_diameter": inner_diameter,
            "outer_diameter": round(outer_diameter, 3),
            "thickness": thickness,
            "rt_ratio": round(rt_ratio, 2),
            "diameter_variation": round(diameter_variation, 4),
            "springback_factor": springback_factor,
            "material": mat["name"],
            "quality_level": quality_level,
            "suggestion": "回弹较小，圆度较好" if quality_level in ["优秀", "良好"] else "建议增加校正工位"
        }

    # ==========================================================================
    # 通用工程计算
    # ==========================================================================

    def calc_punch_force(self, material: Union[str, dict], thickness: float,
                         perimeter: float, safety_factor: float = 1.3) -> dict:
        """冲裁力计算"""
        mat = self._get_material(material)
        shear_strength = mat.get("shear_strength", 380)

        punch_force = perimeter * thickness * shear_strength * safety_factor / 1000
        unload_force = punch_force * 0.05
        eject_force = punch_force * 0.07
        total_force = punch_force + unload_force + eject_force

        return {
            "punch_force": round(punch_force, 2),
            "unload_force": round(unload_force, 2),
            "eject_force": round(eject_force, 2),
            "total_force": round(total_force, 2),
            "unit": "kN",
            "material": mat["name"],
            "formula": "F = L × t × τ × K / 1000"
        }

    def calc_pressure_center(self, punch_positions: List[dict]) -> dict:
        """压力中心计算"""
        if not punch_positions:
            return {"error": "未提供冲头位置"}

        total_force = sum(p.get("force", 1) for p in punch_positions)
        if total_force == 0:
            return {"error": "总冲压力为零"}

        cx = sum(p.get("x", 0) * p.get("force", 1) for p in punch_positions) / total_force
        cy = sum(p.get("y", 0) * p.get("force", 1) for p in punch_positions) / total_force

        max_x = max(p.get("x", 0) for p in punch_positions)
        min_x = min(p.get("x", 0) for p in punch_positions)
        max_y = max(p.get("y", 0) for p in punch_positions)
        min_y = min(p.get("y", 0) for p in punch_positions)

        center_x = (max_x + min_x) / 2
        center_y = (max_y + min_y) / 2

        offset_x = cx - center_x
        offset_y = cy - center_y
        offset_distance = math.sqrt(offset_x ** 2 + offset_y ** 2)

        is_balanced = offset_distance < 5.0

        return {
            "pressure_center": {"x": round(cx, 2), "y": round(cy, 2)},
            "geometric_center": {"x": round(center_x, 2), "y": round(center_y, 2)},
            "offset": {"x": round(offset_x, 2), "y": round(offset_y, 2), "distance": round(offset_distance, 2)},
            "is_balanced": is_balanced,
            "suggestion": "压力中心良好" if is_balanced else f"存在偏载，偏移量 {offset_distance:.2f}mm，建议调整"
        }

    def get_all_materials(self) -> dict:
        """获取所有端子材料"""
        return self._materials

    # ==========================================================================
    # 端子专属计算（小家电端子专用）
    # ==========================================================================

    def calc_power_insert(self, material: Union[str, dict], thickness: float,
                          insert_width: float, insert_length: float,
                          bend_angles: List[float], bend_radii: List[float]) -> dict:
        """电源插片端子综合计算"""
        mat = self._get_material(material)
        
        results = {
            "type": "power_insert",
            "material": mat["name"],
            "thickness": thickness,
            "insert_width": insert_width,
            "insert_length": insert_length
        }

        # 修正(P2-5): 展开计算改用弯曲扣除(BD)法，与calc_l_bend/calc_u_bend/calc_z_bend一致
        # insert_length为成型后各段直线长度之和，每处折弯扣除一次BD
        k_factor = mat.get("k_factor", 0.35)
        unfolded_length = insert_length
        for i, angle in enumerate(bend_angles):
            r = bend_radii[i] if i < len(bend_radii) else thickness * 0.5
            bd = self._calc_bend_deduction(k_factor, thickness, r, angle)
            unfolded_length -= bd

        springback_results = []
        for i, angle in enumerate(bend_angles):
            r = bend_radii[i] if i < len(bend_radii) else thickness * 0.5
            sb = self.calc_springback(material, thickness, r, angle)
            springback_results.append(sb)

        min_creepage_distance = max(3.0, thickness * 10)
        clearance_distance = max(2.0, thickness * 8)

        punch_force = self.calc_punch_force(material, thickness, 
                                             2 * (insert_width + insert_length))

        results.update({
            "unfolded_length": round(unfolded_length, 4),
            "springback_details": springback_results,
            "creepage_distance": round(min_creepage_distance, 2),
            "clearance_distance": round(clearance_distance, 2),
            "punch_force": punch_force,
            "planarity_requirement": "<0.03mm",
            "recommendations": [
                "建议采用双侧载体保证送料精度",
                "添加整形工位控制平面度",
                "倒刺成型需控制角度在25-35°之间"
            ]
        })

        return results

    def calc_faston_terminal(self, material: Union[str, dict], thickness: float,
                            contact_width: float, spring_length: float,
                            slot_width: float, num_contacts: int = 2) -> dict:
        """FASTON快接端子计算"""
        mat = self._get_material(material)
        E = mat.get("elastic_modulus", 110) * 1000
        sigma_s = mat.get("yield_strength", 310)

        deflection = slot_width / 2
        # 修正(P0-10): 原公式缺梁宽b，标准悬臂梁F=E·b·t³·δ/(4L³)
        beam_width = mat.get("beam_width", thickness * 3)  # 默认料宽取3倍厚度
        contact_force = (E * beam_width * thickness ** 3 * deflection) / (4 * spring_length ** 3)
        contact_force *= num_contacts

        # 修正(P1-17): 原σ=6Etδ/L²偏大4倍，标准σ=3Etδ/(2L²)
        stress_max = (3 * E * thickness * deflection) / (2 * spring_length ** 2)

        insertion_force = contact_force * 0.15 * num_contacts
        retention_force = contact_force * 0.8

        fatigue_cycles = self._estimate_fatigue_life(stress_max, sigma_s)

        springback_result = self.calc_springback(material, thickness, thickness * 0.5, 90)

        return {
            "type": "faston_terminal",
            "material": mat["name"],
            "contact_force": round(contact_force, 2),
            "insertion_force": round(insertion_force, 2),
            "retention_force": round(retention_force, 2),
            "max_stress": round(stress_max, 0),
            "yield_strength": sigma_s,
            "safety_factor": round(sigma_s / stress_max, 2) if stress_max > 0 else 9999.99,
            "fatigue_life": fatigue_cycles,
            "springback_angle": round(springback_result.springback_angle, 2),
            "compensated_angle": round(springback_result.compensated_angle, 2),
            "recommendations": [
                "建议弹爪根部增加圆角过渡减少应力集中",
                "保证接触区域表面粗糙度Ra<0.4",
                "建议采用镀锡或镀银处理"
            ],
            "warnings": [] if stress_max < sigma_s else ["应力超过屈服强度，建议增加料厚或调整结构"]
        }

    def calc_crimp_terminal(self, material: Union[str, dict], thickness: float,
                            wire_diameter: float, barrel_diameter: float,
                            barrel_length: float) -> dict:
        """冷压接线端子计算"""
        mat = self._get_material(material)
        shear_strength = mat.get("shear_strength", 380)

        crimp_perimeter = math.pi * barrel_diameter
        crimp_force = crimp_perimeter * thickness * shear_strength / 1000

        pullout_force = crimp_force * 0.7

        unfolded_length = barrel_length + math.pi * barrel_diameter / 2

        springback_factor = mat.get("springback_factor", 1.0)
        diameter_variation = barrel_diameter * springback_factor * 0.02

        return {
            "type": "crimp_terminal",
            "material": mat["name"],
            "barrel_diameter": barrel_diameter,
            "unfolded_length": round(unfolded_length, 4),
            "crimp_force": round(crimp_force, 2),
            "pullout_force": round(pullout_force, 2),
            "diameter_variation": round(diameter_variation, 4),
            "recommendations": [
                "建议卷圆分3-4步成型",
                "口部设计喇叭口便于导线插入",
                "保证压接后筒体圆度误差<0.05mm"
            ],
            "quality_check": {
                "pullout_min": 150 if wire_diameter > 1.0 else 80,
                "crimp_height": barrel_diameter * 0.65,
                "insulation_crimp": "建议带绝缘尾翼"
            }
        }

    def calc_spring_contact(self, material: Union[str, dict], thickness: float,
                           beam_length: float, beam_width: float,
                           deflection: float, contact_radius: float = 0.1) -> dict:
        """弹片接触端子计算"""
        mat = self._get_material(material)
        E = mat.get("elastic_modulus", 110) * 1000
        sigma_s = mat.get("yield_strength", 310)

        moment_of_inertia = (beam_width * thickness ** 3) / 12
        
        contact_force = (3 * E * moment_of_inertia * deflection) / (beam_length ** 3)
        
        stress_max = (3 * E * thickness * deflection) / (2 * beam_length ** 2)  # 修正(P1-17): 偏大4倍
        
        safety_factor = sigma_s / stress_max if stress_max > 0 else 9999.99

        fatigue_cycles = self._estimate_fatigue_life(stress_max, sigma_s)

        hertz_stress = self._calc_hertz_stress(contact_force, contact_radius, thickness, E)

        springback_result = self.calc_springback(material, thickness, thickness * 0.5, 90)

        return {
            "type": "spring_contact",
            "material": mat["name"],
            "contact_force": round(contact_force, 2),
            "max_stress": round(stress_max, 0),
            "yield_strength": sigma_s,
            "safety_factor": round(safety_factor, 2),
            "fatigue_life": fatigue_cycles,
            "hertz_stress": round(hertz_stress, 0),
            "springback_angle": round(springback_result.springback_angle, 2),
            "recommendations": [
                "建议采用悬臂梁结构",
                "接触区域建议冷镦成型凸点",
                "控制材料硬化程度避免脆断"
            ],
            "warnings": [] if safety_factor >= 1.2 else ["安全系数不足，建议增加厚度"]
        }

    def calc_idc_terminal(self, material: Union[str, dict], thickness: float,
                         wire_diameter: float, num_pins: int = 2,
                         piercing_depth: float = 0.3) -> dict:
        """刺破式端子(IDC)计算"""
        mat = self._get_material(material)
        shear_strength = mat.get("shear_strength", 380)

        piercing_perimeter = math.pi * wire_diameter
        piercing_force = piercing_perimeter * thickness * shear_strength * num_pins * 1.3 / 1000  # 含安全系数1.3

        wire_retention_force = piercing_force * 0.6

        # 修正(P1-22): 原面积thickness*0.5无物理意义，应为刺破齿截面积
        tooth_section_area = thickness * wire_diameter  # 刺破齿截面积≈料厚×线径
        stress_max = (piercing_force * 1000) / tooth_section_area if tooth_section_area > 0 else 0

        return {
            "type": "idc_terminal",
            "material": mat["name"],
            "piercing_force": round(piercing_force, 2),
            "wire_retention_force": round(wire_retention_force, 2),
            "max_stress": round(stress_max, 0),
            "recommendations": [
                "刺破齿刃口角度建议30-45°",
                "保证齿形对称性",
                "压线爪成型角度建议15-20°"
            ],
            "quality_check": {
                "piercing_depth": piercing_depth,
                "wire_retention_min": 50,
                "insulation_penetration": "必须完全刺破"
            }
        }

    def calc_ground_terminal(self, material: Union[str, dict], thickness: float,
                            hole_diameter: float, contact_area: float,
                            screw_torque: float = 1.5) -> dict:
        """接地端子计算"""
        mat = self._get_material(material)

        # 修正(P1-20): 增加除零保护
        bearing_area = hole_diameter * thickness
        bearing_stress = (screw_torque * 1000) / bearing_area if bearing_area > 0 else 0

        ground_resistance = 2.0 / contact_area

        unfolded_length = contact_area ** 0.5 * 4

        return {
            "type": "ground_terminal",
            "material": mat["name"],
            "bearing_stress": round(bearing_stress, 0),
            "ground_resistance": round(ground_resistance, 3),
            "max_allowable_resistance": 0.1,
            "unfolded_length": round(unfolded_length, 2),
            "recommendations": [
                "保证接地电阻<0.1Ω",
                "导电接触面需去毛刺处理",
                "螺丝孔建议加倒角"
            ],
            "warnings": [] if ground_resistance < 0.1 else ["接地电阻超标"]
        }

    def calc_thermostat_terminal(self, material: Union[str, dict], thickness: float,
                                contact_area: float, operating_temp: float = 125) -> dict:
        """温控器端子计算"""
        mat = self._get_material(material)
        E = mat.get("elastic_modulus", 110) * 1000
        alpha = 17e-6

        thermal_expansion = alpha * operating_temp * contact_area ** 0.5

        contact_resistance = self.calc_contact_resistance(material, "tin", 0.005, contact_area)

        return {
            "type": "thermostat_terminal",
            "material": mat["name"],
            "thermal_expansion": round(thermal_expansion, 4),
            "contact_resistance": round(contact_resistance["contact_resistance"], 3),
            "operating_temperature": operating_temp,
            "recommendations": [
                "建议采用耐高温镀层",
                "保证触点焊接强度",
                "考虑高温蠕变影响"
            ],
            "material_recommendation": "建议使用C17200铍铜" if operating_temp > 150 else "建议使用C5191磷青铜"
        }

    # ==========================================================================
    # v2 新增端子计算方法（覆盖 P0 端子库扩展的 6 种新端子类型）
    # ==========================================================================

    def calc_pin_header_terminal(self, material: Union[str, dict], thickness: float,
                                  pin_pitch: float, pin_count: int,
                                  pin_length: float, pin_width: float = 0.5) -> dict:
        """PCB排针/排母端子计算：多Pin共面度、引脚直线度、SMT共面。

        Args:
            material: 材料牌号或字典
            thickness: 料厚(mm)
            pin_pitch: Pin距(mm)，常用 2.0/2.54/3.96
            pin_count: Pin数
            pin_length: 引脚长度(mm)
            pin_width: 引脚宽度(mm)，默认0.5
        """
        mat = self._get_material(material)
        E = mat.get("elastic_modulus", 110) * 1000
        sigma_s = mat.get("yield_strength", 310)

        # 共面度:多Pin冲压累积误差,经验公式 sqrt(pin_count)*0.02
        coplanarity = max(0.05, math.sqrt(pin_count) * 0.02)
        # Pin距累积误差
        pitch_accumulated_error = pin_pitch * 0.005 * pin_count
        # 引脚压入力(单Pin):悬臂梁挠度0.1mm
        single_insertion_force = (3 * E * pin_width * thickness ** 3 * 0.1) / (4 * pin_length ** 3)
        total_insertion_force = single_insertion_force * pin_count
        # 引脚最大应力(装配时挠度0.1mm)
        stress_max = (3 * E * thickness * 0.1) / (2 * pin_length ** 2)
        safety_factor = sigma_s / stress_max if stress_max > 0 else 9999.99
        fatigue_cycles = self._estimate_fatigue_life(stress_max, sigma_s)
        # 展开长度:单Pin展开 = 引脚长 + 连接带 + 折弯补偿
        unfolded_length_per_pin = pin_length * 2 + pin_pitch * 0.6

        return {
            "type": "pin_header_terminal",
            "material": mat["name"],
            "pin_pitch": pin_pitch,
            "pin_count": pin_count,
            "coplanarity": round(coplanarity, 3),
            "coplanarity_limit": 0.1,
            "pitch_accumulated_error": round(pitch_accumulated_error, 4),
            "single_insertion_force": round(single_insertion_force, 3),
            "total_insertion_force": round(total_insertion_force, 2),
            "max_stress": round(stress_max, 0),
            "yield_strength": sigma_s,
            "safety_factor": round(safety_factor, 2),
            "fatigue_life": fatigue_cycles,
            "unfolded_length_per_pin": round(unfolded_length_per_pin, 3),
            "recommendations": [
                f"共面度需≤0.1mm,当前估算{coplanarity:.3f}mm" + ("（合格）" if coplanarity <= 0.1 else "（需整形工位）"),
                "多Pin并排冲压需保证Pin距精度,建议增加整形工位",
                "定位孔需精确导正,避免累积误差",
                "SMT共面度需控制在引脚锡膏厚度内"
            ],
            "warnings": [] if coplanarity <= 0.1 else ["共面度超差,需增加整形工位"],
        }

    def calc_waterproof_connector(self, material: Union[str, dict], thickness: float,
                                   seal_groove_width: float, seal_groove_depth: float,
                                   seal_cross_section: float = 1.5,
                                   target_ip: str = "IP67") -> dict:
        """防水连接器端子计算：IP67密封压力、插拔力、防水圈压缩比。

        Args:
            material: 材料牌号或字典
            thickness: 料厚(mm)
            seal_groove_width: 密封圈槽宽(mm)
            seal_groove_depth: 密封圈槽深(mm，即密封圈压缩后高度)
            seal_cross_section: 密封圈截面直径(mm，O-ring线径)，默认1.5
            target_ip: 目标防护等级,默认IP67
        """
        mat = self._get_material(material)
        E = mat.get("elastic_modulus", 110) * 1000

        # 密封圈压缩比:(截面直径 - 槽深) / 截面直径
        seal_compression_ratio = (seal_cross_section - seal_groove_depth) / seal_cross_section if seal_cross_section > 0 else 0
        seal_compression_ratio = max(0, min(0.4, seal_compression_ratio))
        # 密封压力:压缩比 × 橡胶弹性模量(经验7MPa) × 接触面积(槽宽×密封圈周长,这里用槽宽×槽深近似)
        seal_contact_area = 2 * seal_groove_width * seal_groove_depth  # 上下两面接触
        seal_pressure = seal_compression_ratio * 7  # MPa,与接触面积无关(单位压力)
        # 插拔力:密封圈摩擦力 + 端子弹爪力
        seal_friction = seal_pressure * seal_contact_area * 0.3  # 摩擦系数0.3
        terminal_force = (3 * E * thickness ** 3 * 0.2) / (4 * 8 ** 3)  # 默认弹爪挠度0.2mm
        insertion_force = seal_friction + terminal_force
        # IP67水压要求:1m水深30分钟 ≈ 0.01MPa,密封压力需≥0.05MPa
        ip_required_pressure = {"IP67": 0.05, "IP68": 0.10, "IP66": 0.03}.get(target_ip, 0.05)

        return {
            "type": "waterproof_connector",
            "material": mat["name"],
            "target_ip": target_ip,
            "seal_cross_section": seal_cross_section,
            "seal_groove_depth": seal_groove_depth,
            "seal_compression_ratio": round(seal_compression_ratio, 3),
            "seal_compression_range": "0.15~0.25",
            "seal_pressure": round(seal_pressure, 3),
            "ip_required_pressure": ip_required_pressure,
            "seal_contact_area": round(seal_contact_area, 2),
            "insertion_force": round(insertion_force, 2),
            "recommendations": [
                f"密封圈压缩比建议15%~25%,当前{seal_compression_ratio*100:.1f}%" + ("（合格）" if 0.15 <= seal_compression_ratio <= 0.25 else "（需调整槽深或密封圈线径）"),
                "密封圈槽表面粗糙度需Ra<0.8",
                "端子镀层需耐腐蚀(镀镍或镀金)",
                "需做IP67实测验证(1m水深30分钟)",
            ],
            "warnings": (
                [] if seal_pressure >= ip_required_pressure
                else [f"密封压力{seal_pressure:.3f}MPa 低于{target_ip}要求{ip_required_pressure}MPa"]
            ),
        }

    def calc_locked_faston(self, material: Union[str, dict], thickness: float,
                            contact_width: float, spring_length: float,
                            slot_width: float, lock_angle: float = 32,
                            lock_height: float = 0.4) -> dict:
        """带锁插簧端子计算：锁扣倒扣力、插拔寿命、震动衰减。

        Args:
            material: 材料牌号或字典
            thickness: 料厚(mm)
            contact_width: 接触宽度(mm)
            spring_length: 弹爪长度(mm)
            slot_width: 插片槽宽(mm)
            lock_angle: 锁扣倒扣角度(°),默认32
            lock_height: 倒扣高度(mm),默认0.4
        """
        # 复用 FASTON 计算接触力
        base = self.calc_faston_terminal(material, thickness, contact_width,
                                          spring_length, slot_width, num_contacts=2)
        mat = self._get_material(material)
        E = mat.get("elastic_modulus", 110) * 1000
        sigma_s = mat.get("yield_strength", 310)

        # 锁扣倒扣力:悬臂梁挠度=倒扣高度,接触面摩擦系数0.4
        lock_beam_force = (3 * E * contact_width * thickness ** 3 * lock_height) / (4 * spring_length ** 3)
        # 倒扣面法向力 = 锁扣力 × cos(倒扣角),切向摩擦力 = 法向力 × tan(摩擦角+倒扣角)
        lock_normal_force = lock_beam_force * math.cos(math.radians(lock_angle))
        retention_force = lock_normal_force * math.tan(math.radians(lock_angle + 20))  # 摩擦角~20°
        # 锁扣根部应力集中系数经验2.5
        lock_root_stress = (3 * E * thickness * lock_height) / (2 * spring_length ** 2) * 2.5
        # 震动衰减:锁扣增加保持力30%~50%
        vibration_retention_boost = 0.4

        result = dict(base)
        result.update({
            "type": "locked_faston",
            "lock_angle": lock_angle,
            "lock_height": lock_height,
            "lock_beam_force": round(lock_beam_force, 2),
            "retention_force_with_lock": round(retention_force, 2),
            "lock_root_stress": round(lock_root_stress, 0),
            "lock_root_safety_factor": round(sigma_s / lock_root_stress, 2) if lock_root_stress > 0 else 9999.99,
            "vibration_retention_boost": vibration_retention_boost,
            "recommendations": [
                f"倒扣角度建议30~35°,当前{lock_angle}°" + ("（合格）" if 30 <= lock_angle <= 35 else "（建议调整）"),
                f"倒扣根部R角≥0.3mm防应力集中(当前应力{lock_root_stress:.0f}MPa)",
                "倒扣高度公差±0.02mm",
                "锁扣需做插拔寿命≥500次验证",
            ],
            "warnings": (
                [] if lock_root_stress < sigma_s
                else ["锁扣根部应力超屈服,需增大R角或加厚"]
            ),
        })
        return result

    def calc_high_temp_terminal(self, material: Union[str, dict], thickness: float,
                                 contact_width: float, spring_length: float,
                                 slot_width: float, operating_temp: float = 200) -> dict:
        """耐高温端子计算：热膨胀补偿、高温接触力衰减、镀层扩散。

        Args:
            material: 材料牌号或字典(SUS301/C17200/SPTE_Ni)
            thickness: 料厚(mm)
            contact_width: 接触宽度(mm)
            spring_length: 弹爪长度(mm)
            slot_width: 插片槽宽(mm)
            operating_temp: 工作温度(℃),默认200
        """
        # 复用 FASTON 计算常温接触力
        base = self.calc_faston_terminal(material, thickness, contact_width,
                                          spring_length, slot_width, num_contacts=2)
        mat = self._get_material(material)
        E = mat.get("elastic_modulus", 110) * 1000

        # 热膨胀补偿:不锈钢α=17e-6,黄铜α=20e-6,温升ΔT
        alpha = 17e-6 if "SUS" in mat["name"] or "镀镍" in mat["name"] else 20e-6
        thermal_expansion = alpha * operating_temp * spring_length
        # 高温弹性模量衰减:200℃时E下降约15%
        E_high = E * (1 - 0.15 * operating_temp / 200) if operating_temp <= 200 else E * 0.7
        contact_force_high = base["contact_force"] * (E_high / E)
        # 高温接触力衰减比
        force_decay_ratio = 1 - (contact_force_high / base["contact_force"]) if base["contact_force"] > 0 else 0
        # 镀层扩散:锡层在150℃以上扩散加速,200℃寿命约2000h
        coating_life_hours = max(500, 5000 - (operating_temp - 150) * 30) if operating_temp > 150 else 10000

        result = dict(base)
        result.update({
            "type": "high_temp_terminal",
            "operating_temp": operating_temp,
            "thermal_expansion": round(thermal_expansion, 4),
            "E_high_temp": round(E_high, 0),
            "contact_force_high_temp": round(contact_force_high, 2),
            "force_decay_ratio": round(force_decay_ratio, 3),
            "coating_life_hours": coating_life_hours,
            "recommendations": [
                f"高温接触力衰减{force_decay_ratio*100:.1f}%,需常温接触力裕度≥20%",
                f"热膨胀补偿量{thermal_expansion:.4f}mm,弹爪设计需预留",
                f"镀层寿命约{coating_life_hours}h(200℃),建议镀镍层≥3μm",
                "建议使用SUS301/C17200/镀镍钢带等耐高温材料",
            ],
            "warnings": (
                [] if force_decay_ratio < 0.2
                else [f"高温接触力衰减{force_decay_ratio*100:.1f}%超20%,需增大常温接触力裕度"]
            ),
        })
        return result

    def calc_dual_wire_terminal(self, material: Union[str, dict], thickness: float,
                                  wire1_diameter: float, wire2_diameter: float,
                                  barrel_length: float) -> dict:
        """双线管型插簧计算：双线压接力平衡、导电面积。

        Args:
            material: 材料牌号或字典
            thickness: 料厚(mm)
            wire1_diameter: 第一根线径(mm)
            wire2_diameter: 第二根线径(mm)
            barrel_length: 压线筒长度(mm)
        """
        mat = self._get_material(material)
        shear_strength = mat.get("shear_strength", 380)

        # 双线总截面积
        area1 = math.pi * (wire1_diameter / 2) ** 2
        area2 = math.pi * (wire2_diameter / 2) ** 2
        total_area = area1 + area2
        # 压线筒直径取双线等效直径 + 10%余量
        equiv_diameter = math.sqrt(4 * total_area / math.pi) * 1.1
        # 压接周长 = 双线周长(压接后椭圆近似)
        crimp_perimeter = math.pi * equiv_diameter
        crimp_force = crimp_perimeter * thickness * shear_strength / 1000
        # 双线压接平衡:线径差越小越平衡,差比>20%需特殊设计
        diameter_diff_ratio = abs(wire1_diameter - wire2_diameter) / max(wire1_diameter, wire2_diameter)
        balance_ok = diameter_diff_ratio <= 0.2
        # 拉脱力:压接力×0.6(双线经验系数较单线低)
        pullout_force = crimp_force * 0.6
        # 导电面积:双线总截面积
        conductivity = mat.get("conductivity", 17)
        current_capacity = total_area * conductivity * 2  # 经验A/mm² × 导电率系数

        return {
            "type": "dual_wire_terminal",
            "material": mat["name"],
            "wire1_diameter": wire1_diameter,
            "wire2_diameter": wire2_diameter,
            "total_wire_area": round(total_area, 4),
            "equiv_barrel_diameter": round(equiv_diameter, 3),
            "crimp_force": round(crimp_force, 2),
            "pullout_force": round(pullout_force, 2),
            "diameter_diff_ratio": round(diameter_diff_ratio, 3),
            "balance_status": "良好" if balance_ok else "失衡",
            "current_capacity_est": round(current_capacity, 1),
            "unfolded_length": round(barrel_length + math.pi * equiv_diameter / 2, 3),
            "recommendations": [
                f"双线径差比{diameter_diff_ratio*100:.1f}%" + ("（平衡良好）" if balance_ok else "（失衡,需特殊压线筒设计）"),
                "压线筒内壁需滚花增强摩擦力",
                "双线压接需做单线拉力测试",
                "建议压接高度=筒径×0.65",
            ],
            "warnings": (
                [] if balance_ok
                else [f"双线径差比{diameter_diff_ratio*100:.1f}%超20%,需特殊压线筒设计"]
            ),
        }

    def calc_safety_ground_terminal(self, material: Union[str, dict], thickness: float,
                                     contact_area: float, screw_torque: float = 1.5,
                                     standard: str = "GB4706.1") -> dict:
        """安规接地端子计算：接地电阻、温升、GB4706.1合规校核。

        Args:
            material: 材料牌号或字典
            thickness: 料厚(mm)
            contact_area: 接触面积(mm²)
            screw_torque: 螺丝扭矩(N·m),默认1.5
            standard: 安规标准,默认GB4706.1
        """
        # 复用基础接地端子计算
        base = self.calc_ground_terminal(material, thickness,
                                          hole_diameter=6.0,  # 默认M6接地螺丝
                                          contact_area=contact_area,
                                          screw_torque=screw_torque)
        mat = self._get_material(material)
        conductivity = mat.get("conductivity", 17)

        # GB4706.1 接地连续性要求:25A电流下接地电阻≤0.1Ω
        ground_resistance = base["ground_resistance"]
        # 接触面积合规校核:GB4706.1要求≥20mm²
        area_ok = contact_area >= 20
        # 温升估算:经验热阻模型,接地端子典型热阻1.5K/W(含端子+引线散热)
        current_rated = 25.0
        power_loss = current_rated ** 2 * ground_resistance
        thermal_resistance = 1.5  # K/W,经验值(端子+引线综合散热)
        temp_rise = power_loss * thermal_resistance
        temp_rise_limit = 60  # K (GB4706.1温升限值)
        # 拉力测试要求:GB4706.1要求≥100N拉力不脱落
        pullout_required = 100
        # 盐雾试验:接地端子需通过48h中性盐雾
        corrosion_resistance = "需盐雾试验48h"

        return {
            "type": "safety_ground_terminal",
            "material": mat["name"],
            "standard": standard,
            "contact_area": contact_area,
            "area_required": 20,
            "area_compliance": "合格" if area_ok else "不合格",
            "ground_resistance": ground_resistance,
            "resistance_limit": 0.1,
            "resistance_compliance": "合格" if ground_resistance <= 0.1 else "不合格",
            "rated_current": current_rated,
            "power_loss": round(power_loss, 3),
            "temp_rise": round(temp_rise, 1),
            "temp_rise_limit": temp_rise_limit,
            "temp_compliance": "合格" if temp_rise <= temp_rise_limit else "不合格",
            "pullout_required": pullout_required,
            "corrosion_resistance": corrosion_resistance,
            "recommendations": [
                f"接触面积需≥20mm²,当前{contact_area}mm²" + ("（合格）" if area_ok else "（不合格）"),
                f"接地电阻需≤0.1Ω,当前{ground_resistance:.3f}Ω" + ("（合格）" if ground_resistance <= 0.1 else "（不合格）"),
                f"温升{temp_rise:.1f}K ≤ {temp_rise_limit}K" + ("（合格）" if temp_rise <= temp_rise_limit else "（不合格）"),
                "螺丝孔需倒角去毛刺,接触面需铣平",
                "需做盐雾试验48h验证耐腐蚀",
                "满足GB4706.1接地连续性要求",
            ],
            "warnings": (
                []
                if area_ok and ground_resistance <= 0.1 and temp_rise <= temp_rise_limit
                else [f"GB4706.1合规校核未通过:面积{'合格' if area_ok else '不合格'},电阻{'合格' if ground_resistance <= 0.1 else '不合格'},温升{'合格' if temp_rise <= temp_rise_limit else '不合格'}"]
            ),
        }

    def _estimate_fatigue_life(self, stress_max: float, yield_strength: float) -> int:
        """估算疲劳寿命"""
        stress_ratio = stress_max / yield_strength
        
        if stress_ratio < 0.3:
            return 1000000
        elif stress_ratio < 0.4:
            return 500000
        elif stress_ratio < 0.5:
            return 200000
        elif stress_ratio < 0.6:
            return 100000
        else:
            return 50000

    def _calc_hertz_stress(self, force: float, contact_radius: float, thickness: float,
                           elastic_modulus: float = 110000) -> float:
        """计算赫兹接触应力

        修正(P2-3): 弹性模量不再硬编码，由调用方按材料传入（MPa）。
        """
        E = elastic_modulus
        nu = 0.3

        numerator = 3 * force * (1 - nu ** 2)
        denominator = 2 * math.pi * contact_radius ** 2

        return (numerator / denominator) ** (2/3) * (E / (1 - nu ** 2)) ** (1/3) if denominator > 0 else 0

    # ==========================================================================
    # 公差链分析
    # ==========================================================================

    def analyze_tolerance_chain(self, dimensions: List[dict]) -> dict:
        """公差链分析"""
        nominal = sum(d.get("nominal", 0) for d in dimensions)
        upper_tolerance = sum(d.get("upper", 0) for d in dimensions)
        lower_tolerance = sum(d.get("lower", 0) for d in dimensions)

        return {
            "nominal": round(nominal, 4),
            "upper_limit": round(nominal + upper_tolerance, 4),
            "lower_limit": round(nominal + lower_tolerance, 4),
            "total_tolerance": round(upper_tolerance - lower_tolerance, 4),
            "dimensions": dimensions,
            "analysis": "公差链闭合" if abs(upper_tolerance - lower_tolerance) < 0.1 else "公差累积较大，需优化"  # 修正(P0-8): total_tolerance变量未定义
        }

    def allocate_tolerance(self, total_tolerance: float, num_features: int,
                          critical_features: List[int] = None) -> dict:
        """公差分配"""
        if critical_features is None:
            critical_features = []

        allocations = []
        critical_count = len(critical_features)
        normal_count = num_features - critical_count

        critical_tolerance = total_tolerance * 0.6 / critical_count if critical_count > 0 else 0
        normal_tolerance = total_tolerance * 0.4 / normal_count if normal_count > 0 else 0

        for i in range(num_features):
            if i in critical_features:
                allocations.append({
                    "feature": i + 1,
                    "tolerance": round(critical_tolerance, 4),
                    "type": "critical",
                    "it_grade": "IT7"
                })
            else:
                allocations.append({
                    "feature": i + 1,
                    "tolerance": round(normal_tolerance, 4),
                    "type": "normal",
                    "it_grade": "IT8"
                })

        return {
            "total_tolerance": total_tolerance,
            "allocations": allocations,
            "critical_count": critical_count,
            "normal_count": normal_count
        }


_terminal_engine_instance = None


def get_terminal_engine() -> TerminalCalculationEngine:
    """获取端子计算引擎单例"""
    global _terminal_engine_instance
    if _terminal_engine_instance is None:
        _terminal_engine_instance = TerminalCalculationEngine()
    return _terminal_engine_instance