"""
端子精密模具结构设计模块
提供端子专用的模架选型、凸凹模设计、导向卸料系统设计等功能
支持小家电端子高速级进模全结构设计
"""

import math
from dataclasses import dataclass, field
from typing import List, Dict, Optional

from core.logger import logger


@dataclass
class DieConfig:
    """模具配置"""
    strip_width: float = 0.0
    total_length: float = 0.0
    max_punch_force: float = 50.0
    press_speed: int = 400
    material_thickness: float = 0.2
    accuracy_level: str = "precision"  # normal, precision, high_precision
    die_type: str = "progressive"  # progressive, compound, blanking
    terminal_type: str = "faston"  # faston, power_insert, crimp, spring_contact, idc
    production_volume: int = 1000000


@dataclass
class MoldBaseResult:
    """模架选型结果"""
    success: bool = True
    model: str = ""
    type: str = ""
    length: float = 0.0
    width: float = 0.0
    height: float = 0.0
    closing_height: float = 0.0
    upper_base_thickness: float = 0.0
    lower_base_thickness: float = 0.0
    guide_pin_type: str = ""
    guide_pin_diameter: float = 0.0
    guide_pin_quantity: int = 0
    material: str = ""
    weight: float = 0.0
    recommendations: List[str] = field(default_factory=list)
    error: str = ""


@dataclass
class PunchResult:
    """凸模设计结果"""
    success: bool = True
    diameter: float = 0.0
    length: float = 0.0
    material: str = ""
    hardness: str = ""
    fixed_method: str = ""
    safety_factor: float = 0.0
    is_safe: bool = True
    recommendations: List[str] = field(default_factory=list)
    error: str = ""


@dataclass
class DieInsertResult:
    """凹模设计结果"""
    success: bool = True
    outer_dimensions: dict = field(default_factory=dict)
    hole_dimensions: dict = field(default_factory=dict)
    clearance: float = 0.0
    material: str = ""
    hardness: str = ""
    split_structure: bool = False
    recommendations: List[str] = field(default_factory=list)
    error: str = ""


@dataclass
class StripperResult:
    """卸料系统设计结果"""
    success: bool = True
    thickness: float = 0.0
    material: str = ""
    hardness: str = ""
    spring_type: str = ""
    spring_quantity: int = 0
    spring_parameters: dict = field(default_factory=dict)
    recommendations: List[str] = field(default_factory=list)
    error: str = ""


@dataclass
class GuideResult:
    """导向系统设计结果"""
    success: bool = True
    guide_type: str = ""
    main_guide_diameter: float = 0.0
    main_guide_length: float = 0.0
    main_guide_quantity: int = 0
    sub_guide_diameter: float = 0.0
    sub_guide_length: float = 0.0
    sub_guide_quantity: int = 0
    fit_type: str = ""
    recommendations: List[str] = field(default_factory=list)
    error: str = ""


class TerminalDieDesign:
    """端子模具结构设计"""

    def __init__(self):
        self._mold_bases = [
            {"model": "MB-200x160", "type": "四导柱", "length": 200, "width": 160, "closing_height": 180,
             "upper_base": 30, "lower_base": 35, "max_force": 80, "guide_dia": 20, "guide_qty": 4},
            {"model": "MB-250x200", "type": "四导柱", "length": 250, "width": 200, "closing_height": 200,
             "upper_base": 35, "lower_base": 40, "max_force": 120, "guide_dia": 25, "guide_qty": 4},
            {"model": "MB-315x250", "type": "四导柱", "length": 315, "width": 250, "closing_height": 220,
             "upper_base": 40, "lower_base": 45, "max_force": 180, "guide_dia": 28, "guide_qty": 4},
            {"model": "MB-400x315", "type": "四导柱", "length": 400, "width": 315, "closing_height": 260,
             "upper_base": 45, "lower_base": 50, "max_force": 280, "guide_dia": 32, "guide_qty": 4},
            {"model": "MB-500x400", "type": "四导柱", "length": 500, "width": 400, "closing_height": 280,
             "upper_base": 50, "lower_base": 55, "max_force": 400, "guide_dia": 36, "guide_qty": 4},
            {"model": "MB-630x500", "type": "四导柱", "length": 630, "width": 500, "closing_height": 320,
             "upper_base": 55, "lower_base": 60, "max_force": 600, "guide_dia": 40, "guide_qty": 4},
        ]

        self._punch_materials = [
            {"name": "SKD11", "hardness": "HRC60-62", "tensile_strength": 2800, "suitable_for": "通用冲裁"},
            {"name": "ASP-60", "hardness": "HRC64-66", "tensile_strength": 3500, "suitable_for": "高速冲压"},
            {"name": "硬质合金", "hardness": "HRA90-92", "tensile_strength": 2000, "suitable_for": "薄料高速"},
            {"name": "高速钢", "hardness": "HRC62-64", "tensile_strength": 2600, "suitable_for": "长寿命"},
        ]

        self._die_materials = [
            {"name": "Cr12MoV", "hardness": "HRC58-60", "suitable_for": "通用凹模"},
            {"name": "SKD11", "hardness": "HRC60-62", "suitable_for": "精密凹模"},
            {"name": "ASP-60", "hardness": "HRC64-66", "suitable_for": "高速冲压"},
            {"name": "硬质合金", "hardness": "HRA88-90", "suitable_for": "薄料高速"},
        ]

    def select_mold_base(self, config: DieConfig) -> MoldBaseResult:
        """模架选型"""
        try:
            required_length = config.total_length + 100
            required_width = config.strip_width + 60

            candidates = []
            for base in self._mold_bases:
                if (base["length"] >= required_length and
                    base["width"] >= required_width and
                    base["max_force"] >= config.max_punch_force):
                    candidates.append(base)

            if not candidates:
                return MoldBaseResult(
                    success=False,
                    error=f"未找到合适的模架。需求: 长度≥{required_length}mm, 宽度≥{required_width}mm, 吨位≥{config.max_punch_force}kN"
                )

            selected = candidates[0]
            for base in candidates[1:]:
                if base["length"] * base["width"] < selected["length"] * selected["width"]:
                    selected = base

            recommendations = []
            if config.press_speed > 600:
                recommendations.append("建议使用滚珠导柱模架")
            if config.accuracy_level == "high_precision":
                recommendations.append("建议使用精密级导柱导套配合")

            return MoldBaseResult(
                success=True,
                model=selected["model"],
                type=selected["type"],
                length=selected["length"],
                width=selected["width"],
                height=selected["closing_height"],
                closing_height=selected["closing_height"],
                upper_base_thickness=selected["upper_base"],
                lower_base_thickness=selected["lower_base"],
                guide_pin_type="滚珠导柱" if config.press_speed > 400 else "滑动导柱",
                guide_pin_diameter=selected["guide_dia"],
                guide_pin_quantity=selected["guide_qty"],
                material="HT250/QT600",
                weight=round(selected["length"] * selected["width"] * (selected["upper_base"] + selected["lower_base"]) * 7.85 / 1000000, 2),
                recommendations=recommendations
            )
        except Exception:
            logger.exception("模座设计失败")
            return MoldBaseResult(success=False, error="模座设计失败，请稍后重试")

    def design_punch(self, diameter: float, length: float,
                     material_thickness: float, punch_force: float) -> PunchResult:
        """凸模设计"""
        try:
            slenderness_ratio = length / diameter if diameter > 0 else 0
            area = math.pi * (diameter / 2) ** 2
            compressive_stress = punch_force * 1000 / area if area > 0 else 0

            if diameter <= 3:
                material = "硬质合金"
                fixed_method = "铆接"
            elif diameter <= 8:
                material = "ASP-60" if punch_force > 10 else "SKD11"
                fixed_method = "挂台固定"
            else:
                material = "SKD11"
                fixed_method = "压板固定"

            allowable_stress = {
                "SKD11": 2800,
                "ASP-60": 3500,
                "硬质合金": 2000,
                "高速钢": 2600
            }.get(material, 2800)

            safety_factor = allowable_stress / compressive_stress if compressive_stress > 0 else float('inf')
            is_safe = slenderness_ratio <= 8 and compressive_stress <= allowable_stress

            recommendations = []
            if slenderness_ratio > 8:
                recommendations.append(f"长径比 {slenderness_ratio:.1f} > 8，建议增加导向或减小长度")
            if not is_safe:
                recommendations.append(f"压应力 {compressive_stress:.0f}MPa 超过许用应力 {allowable_stress}MPa")
            if diameter < 2 and punch_force > 5:
                recommendations.append("小直径凸模建议使用导向保护套")

            return PunchResult(
                success=True,
                diameter=diameter,
                length=length,
                material=material,
                hardness=self._get_material_hardness(material),
                fixed_method=fixed_method,
                safety_factor=round(safety_factor, 2) if safety_factor != float('inf') else float('inf'),
                is_safe=is_safe,
                recommendations=recommendations
            )
        except Exception:
            logger.exception("凸模设计失败")
            return PunchResult(success=False, error="凸模设计失败，请稍后重试")

    def _get_material_hardness(self, material_name: str) -> str:
        """获取材料硬度"""
        for mat in self._punch_materials:
            if mat["name"] == material_name:
                return mat["hardness"]
        for mat in self._die_materials:
            if mat["name"] == material_name:
                return mat["hardness"]
        return ""

    def design_die_insert(self, punch_diameter: float, material_thickness: float,
                          material_type: str, accuracy_level: str) -> DieInsertResult:
        """凹模镶件设计"""
        try:
            gap_table = {
                "C5191": 0.04,
                "C5210": 0.045,
                "C17200": 0.05,
                "SUS301": 0.055,
                "SUS304": 0.05,
                "C2680": 0.035,
                "T2": 0.035,
            }

            unilateral_gap = gap_table.get(material_type, 0.04) * material_thickness
            die_diameter = punch_diameter + 2 * unilateral_gap

            wall_thickness = max(15, 25 + material_thickness * 10)
            insert_length = max(25, 20 + material_thickness * 20)

            if punch_diameter > 30 or accuracy_level == "high_precision":
                split_structure = True
                material = "硬质合金" if material_thickness <= 0.3 else "ASP-60"
            else:
                split_structure = False
                material = "SKD11"

            recommendations = []
            if punch_diameter < 3:
                recommendations.append("小孔建议使用镶拼结构或硬质合金")
            if material_thickness <= 0.2 and punch_diameter < 5:
                recommendations.append("薄料小孔建议增加漏料锥度")

            return DieInsertResult(
                success=True,
                outer_dimensions={
                    "length": insert_length,
                    "width": insert_length,
                    "height": wall_thickness
                },
                hole_dimensions={
                    "diameter": round(die_diameter, 3),
                    "tolerance": "+0.01/0",
                    "draft_angle": 1.5
                },
                clearance=round(unilateral_gap, 4),
                material=material,
                hardness=self._get_material_hardness(material),
                split_structure=split_structure,
                recommendations=recommendations
            )
        except Exception:
            logger.exception("凹模设计失败")
            return DieInsertResult(success=False, error="凹模设计失败，请稍后重试")

    def design_stripper(self, punch_force: float, strip_width: float,
                       material_thickness: float) -> StripperResult:
        """卸料板设计"""
        try:
            if punch_force <= 30:
                thickness = max(12, 0.5 * (punch_force ** (1 / 3)) + 8)
                material = "45#淬火"
                hardness = "HRC40-45"
            elif punch_force <= 100:
                thickness = max(15, 0.7 * (punch_force ** (1 / 3)) + 5)
                material = "Cr12"
                hardness = "HRC50-55"
            else:
                thickness = max(20, 0.8 * (punch_force ** (1 / 3)) + 5)
                material = "SKD11"
                hardness = "HRC58-60"

            spring_force_required = punch_force * 1000 * 0.08
            spring_constant = 40
            spring_compression = spring_force_required / spring_constant
            spring_free_length = spring_compression + 20

            spring_quantity = max(4, int(strip_width / 60))

            recommendations = []
            if material_thickness <= 0.2:
                recommendations.append("薄料建议使用聚氨酯弹簧或氮气弹簧")
            if strip_width > 200:
                recommendations.append("宽料带建议增加弹簧数量")

            return StripperResult(
                success=True,
                thickness=round(thickness, 2),
                material=material,
                hardness=hardness,
                spring_type="矩形弹簧" if punch_force <= 100 else "氮气弹簧",
                spring_quantity=spring_quantity,
                spring_parameters={
                    "wire_diameter": 4.0,
                    "outer_diameter": 32,
                    "free_length": round(spring_free_length, 2),
                    "stiffness": spring_constant,
                    "max_load": 1300
                },
                recommendations=recommendations
            )
        except Exception:
            logger.exception("卸料板设计失败")
            return StripperResult(success=False, error="卸料板设计失败，请稍后重试")

    def design_guide_system(self, mold_base_length: float, mold_base_width: float,
                           press_speed: int, accuracy_level: str) -> GuideResult:
        """导向系统设计"""
        try:
            if press_speed > 400 or accuracy_level == "high_precision":
                guide_type = "滚珠导柱"
                fit_type = "H7/h6"
            else:
                guide_type = "滑动导柱"
                fit_type = "H7/h6"

            main_guide_diameter = 20
            if mold_base_length > 300:
                main_guide_diameter = 25
            if mold_base_length > 450:
                main_guide_diameter = 32

            main_guide_length = 120
            if mold_base_length > 300:
                main_guide_length = 140
            if mold_base_length > 450:
                main_guide_length = 160

            main_guide_quantity = 4

            sub_guide_diameter = 16 if mold_base_width > 150 else 12
            sub_guide_length = 80 if mold_base_width > 150 else 60
            sub_guide_quantity = 2 if mold_base_width > 150 else 0

            recommendations = []
            if press_speed > 600:
                recommendations.append("高速冲压建议使用四组主导柱")
            if accuracy_level == "high_precision":
                recommendations.append("精密级模具建议增加卸料板小导柱")

            return GuideResult(
                success=True,
                guide_type=guide_type,
                main_guide_diameter=main_guide_diameter,
                main_guide_length=main_guide_length,
                main_guide_quantity=main_guide_quantity,
                sub_guide_diameter=sub_guide_diameter,
                sub_guide_length=sub_guide_length,
                sub_guide_quantity=sub_guide_quantity,
                fit_type=fit_type,
                recommendations=recommendations
            )
        except Exception:
            logger.exception("导柱设计失败")
            return GuideResult(success=False, error="导柱设计失败，请稍后重试")

    def design_floating_system(self, strip_width: float, material_thickness: float,
                              step_distance: float) -> dict:
        """浮升顶料系统设计"""
        pin_diameter = max(4, material_thickness * 8)
        pin_length = max(25, material_thickness * 50 + 15)
        floating_height = material_thickness * 3 + 0.5

        pin_quantity = max(2, int(strip_width / 40))

        return {
            "lift_pin_diameter": round(pin_diameter, 2),
            "lift_pin_length": round(pin_length, 2),
            "lift_pin_quantity": pin_quantity,
            "floating_height": round(floating_height, 3),
            "recommended_material": "SKD11",
            "hardness": "HRC58-60",
            "spring_type": "圆线弹簧",
            "spring_parameters": {
                "wire_diameter": 1.5,
                "outer_diameter": 10,
                "free_length": 30,
                "stiffness": 3.2
            },
            "recommendations": ["建议在导正孔附近布置浮升销", "薄料建议使用气垫浮升"]
        }

    def design_cooling_system(self, press_speed: int, mold_length: float,
                             mold_width: float) -> dict:
        """冷却系统设计"""
        if press_speed <= 300:
            return {
                "need_cooling": False,
                "reason": "冲压速度较低，自然散热即可"
            }

        channel_diameter = 8
        if press_speed > 600:
            channel_diameter = 10

        channel_spacing = 50
        if press_speed > 600:
            channel_spacing = 40

        rows = max(2, int(mold_length / 150))
        cols = max(2, int(mold_width / 150))

        return {
            "need_cooling": True,
            "channel_diameter": channel_diameter,
            "channel_spacing": channel_spacing,
            "rows": rows,
            "cols": cols,
            "total_channels": rows * cols * 2,
            "flow_rate": f"{rows * 0.5}-{rows * 1.0} L/min",
            "recommendations": ["建议使用螺旋式冷却水路", "高速冲压建议增加水路数量"]
        }

    def design_lubrication_system(self, press_speed: int, material_type: str) -> dict:
        """润滑系统设计"""
        if press_speed <= 300:
            lubrication_type = "油雾润滑"
            flow_rate = "0.3-0.8 ml/min"
        elif press_speed <= 600:
            lubrication_type = "油气润滑"
            flow_rate = "0.5-1.5 ml/min"
        else:
            lubrication_type = "微量润滑(MQL)"
            flow_rate = "0.2-0.5 ml/min"

        oil_type = {
            "C5191": "中等粘度冲压油",
            "C5210": "高极压冲压油",
            "C17200": "高极压冲压油",
            "SUS301": "极压切削油",
            "SUS304": "极压切削油",
            "C2680": "低粘度冲压油",
            "T2": "低粘度冲压油",
        }.get(material_type, "中等粘度冲压油")

        nozzle_count = max(2, int(press_speed / 200))

        return {
            "lubrication_type": lubrication_type,
            "oil_type": oil_type,
            "flow_rate": flow_rate,
            "nozzle_count": nozzle_count,
            "nozzle_spacing": "每2-3工位1个",
            "recommendations": ["建议使用可编程润滑系统", "高速冲压建议增加润滑点"]
        }

    def estimate_die_life(self, punch_diameter: float, material_thickness: float,
                          material_type: str, press_speed: int) -> dict:
        """刀口寿命估算"""
        base_life = {
            "C5191": 5000000,
            "C5210": 4000000,
            "C17200": 3000000,
            "SUS301": 2000000,
            "SUS304": 1500000,
            "C2680": 6000000,
            "T2": 8000000,
            "H62": 5500000,
            "H65": 5500000,
            "SPTE": 4500000,
        }.get(material_type, 4000000)

        speed_factor = 1.0
        if press_speed > 400:
            speed_factor = 0.8
        if press_speed > 600:
            speed_factor = 0.6
        if press_speed > 800:
            speed_factor = 0.4

        size_factor = 1.0
        if punch_diameter < 2:
            size_factor = 0.3
        elif punch_diameter < 3:
            size_factor = 0.5
        elif punch_diameter < 6:
            size_factor = 0.7

        thickness_factor = 1.0
        if material_thickness > 0.5:
            thickness_factor = 0.8
        if material_thickness > 0.8:
            thickness_factor = 0.6
        if material_thickness > 1.0:
            thickness_factor = 0.4

        estimated_life = int(base_life * speed_factor * size_factor * thickness_factor)
        sharpening_interval = int(estimated_life / 10)

        return {
            "estimated_total_life": estimated_life,
            "sharpening_interval": sharpening_interval,
            "grinding_cycles": 10,
            "factors": {
                "speed_factor": speed_factor,
                "size_factor": size_factor,
                "thickness_factor": thickness_factor
            },
            "recommendations": ["建议定期检查刃口磨损", "高速冲压建议使用硬质合金刃口"]
        }

    def analyze_wear_parts(self, die_config: DieConfig) -> List[dict]:
        """分析易损件"""
        wear_parts = []

        wear_parts.append({
            "name": "冲头",
            "category": "critical",
            "estimated_life": self.estimate_die_life(
                3.0, die_config.material_thickness, "C5191", die_config.press_speed
            )["estimated_total_life"],
            "replacement_interval": "按刃口磨损情况",
            "material": "SKD11/ASP-60/硬质合金",
            "suggestion": "小直径冲头建议使用硬质合金"
        })

        wear_parts.append({
            "name": "凹模镶件",
            "category": "critical",
            "estimated_life": self.estimate_die_life(
                5.0, die_config.material_thickness, "C5191", die_config.press_speed
            )["estimated_total_life"] * 1.5,
            "replacement_interval": "每10次刃磨后评估",
            "material": "SKD11/硬质合金",
            "suggestion": "高速冲压建议使用硬质合金凹模"
        })

        wear_parts.append({
            "name": "导正针",
            "category": "medium",
            "estimated_life": 2000000,
            "replacement_interval": "每50万次冲压",
            "material": "SKH51/硬质合金",
            "suggestion": "导正针需定期检查导向精度"
        })

        wear_parts.append({
            "name": "弹簧",
            "category": "medium",
            "estimated_life": 5000000,
            "replacement_interval": "每100万次冲压或出现疲劳迹象",
            "material": "65Mn/矩形弹簧",
            "suggestion": "卸料弹簧建议选用矩形弹簧"
        })

        wear_parts.append({
            "name": "浮升销",
            "category": "low",
            "estimated_life": 3000000,
            "replacement_interval": "每80万次冲压",
            "material": "SKD11",
            "suggestion": "保持浮升销润滑"
        })

        wear_parts.append({
            "name": "导柱导套",
            "category": "low",
            "estimated_life": 10000000,
            "replacement_interval": "出现拉伤或间隙过大时",
            "material": "GCr15",
            "suggestion": "高速冲压建议使用滚珠导柱"
        })

        return wear_parts

    def generate_maintenance_schedule(self, die_config: DieConfig) -> dict:
        """生成保养计划"""
        daily_checks = [
            "检查模具表面清洁",
            "检查润滑状态",
            "检查弹簧状态",
            "检查导正针磨损",
            "检查废料排出情况"
        ]

        weekly_checks = [
            "检查刃口磨损情况",
            "检查导柱导套间隙",
            "检查卸料板运动",
            "检查浮升销高度",
            "紧固螺丝检查"
        ]

        monthly_checks = [
            "全面检查刃口尺寸",
            "检查模具平行度",
            "检查导向系统",
            "更换磨损部件",
            "模具整体清洁保养"
        ]

        quarterly_checks = [
            "刃口研磨或更换",
            "弹簧性能检测",
            "导柱导套检查或更换",
            "模具精度检测",
            "全面维护保养"
        ]

        return {
            "daily": daily_checks,
            "weekly": weekly_checks,
            "monthly": monthly_checks,
            "quarterly": quarterly_checks,
            "estimated_die_life": self.estimate_die_life(
                3.0, die_config.material_thickness, "C5191", die_config.press_speed
            )["estimated_total_life"],
            "suggested_retirement": "达到设计寿命或出现严重磨损时"
        }

    def generate_die_bom(self, die_config: DieConfig, station_count: int = 8) -> List[dict]:
        """生成模具BOM清单"""
        bom = []
        item_id = 1

        mold_base = self.select_mold_base(die_config)
        
        bom.append({
            "序号": item_id,
            "名称": "上模座",
            "规格": f"{mold_base.length}×{mold_base.width}×{mold_base.upper_base_thickness}",
            "材质": "HT250/QT600",
            "数量": 1,
            "类型": "模架",
            "备注": "铸铁"
        })
        item_id += 1

        bom.append({
            "序号": item_id,
            "名称": "下模座",
            "规格": f"{mold_base.length}×{mold_base.width}×{mold_base.lower_base_thickness}",
            "材质": "HT250/QT600",
            "数量": 1,
            "类型": "模架",
            "备注": "铸铁"
        })
        item_id += 1

        bom.append({
            "序号": item_id,
            "名称": "上垫板",
            "规格": f"{mold_base.length}×{mold_base.width}×12",
            "材质": "SKD11/DC53",
            "数量": 1,
            "类型": "模板",
            "备注": "HRC58-60"
        })
        item_id += 1

        bom.append({
            "序号": item_id,
            "名称": "凸模固定板",
            "规格": f"{mold_base.length}×{mold_base.width}×25",
            "材质": "45#淬火",
            "数量": 1,
            "类型": "模板",
            "备注": "HRC40-45"
        })
        item_id += 1

        bom.append({
            "序号": item_id,
            "名称": "卸料板",
            "规格": f"{mold_base.length}×{mold_base.width}×15",
            "材质": "Cr12/SKD11",
            "数量": 1,
            "类型": "模板",
            "备注": "HRC50-55"
        })
        item_id += 1

        bom.append({
            "序号": item_id,
            "名称": "凹模固定板",
            "规格": f"{mold_base.length}×{mold_base.width}×20",
            "材质": "45#淬火",
            "数量": 1,
            "类型": "模板",
            "备注": "HRC40-45"
        })
        item_id += 1

        bom.append({
            "序号": item_id,
            "名称": "凹模",
            "规格": f"{mold_base.length}×{mold_base.width}×30",
            "材质": "SKD11",
            "数量": 1,
            "类型": "工作零件",
            "备注": "HRC60-62"
        })
        item_id += 1

        bom.append({
            "序号": item_id,
            "名称": "下垫板",
            "规格": f"{mold_base.length}×{mold_base.width}×12",
            "材质": "SKD11/DC53",
            "数量": 1,
            "类型": "模板",
            "备注": "HRC58-60"
        })
        item_id += 1

        bom.append({
            "序号": item_id,
            "名称": "导柱",
            "规格": f"φ{mold_base.guide_pin_diameter}×{mold_base.guide_pin_diameter * 5}",
            "材质": "GCr15",
            "数量": mold_base.guide_pin_quantity,
            "类型": "导向件",
            "备注": "HRC60-62"
        })
        item_id += 1

        bom.append({
            "序号": item_id,
            "名称": "导套",
            "规格": f"φ{mold_base.guide_pin_diameter + 0.02}×{mold_base.guide_pin_diameter * 3}",
            "材质": "GCr15",
            "数量": mold_base.guide_pin_quantity,
            "类型": "导向件",
            "备注": "HRC58-60"
        })
        item_id += 1

        bom.append({
            "序号": item_id,
            "名称": "卸料板小导柱",
            "规格": "φ16×80",
            "材质": "GCr15",
            "数量": 4,
            "类型": "导向件",
            "备注": "HRC60-62"
        })
        item_id += 1

        bom.append({
            "序号": item_id,
            "名称": "矩形弹簧",
            "规格": "φ32×80",
            "材质": "65Mn",
            "数量": 8,
            "类型": "弹性件",
            "备注": f"根据卸料力选择"
        })
        item_id += 1

        bom.append({
            "序号": item_id,
            "名称": "浮升销",
            "规格": f"φ{max(4, die_config.material_thickness * 8)}×30",
            "材质": "SKD11",
            "数量": max(4, int(die_config.strip_width / 40)),
            "类型": "浮升件",
            "备注": "HRC58-60"
        })
        item_id += 1

        bom.append({
            "序号": item_id,
            "名称": "导正针",
            "规格": "φ3×40",
            "材质": "SKH51/硬质合金",
            "数量": 4,
            "类型": "定位件",
            "备注": "HRC62-64"
        })
        item_id += 1

        bom.append({
            "序号": item_id,
            "名称": "内六角螺丝",
            "规格": "M8×35",
            "材质": "45#",
            "数量": 16,
            "类型": "标准件",
            "备注": ""
        })
        item_id += 1

        bom.append({
            "序号": item_id,
            "名称": "圆柱销",
            "规格": "φ8×25",
            "材质": "45#",
            "数量": 8,
            "类型": "标准件",
            "备注": ""
        })
        item_id += 1

        return bom

    def design_terminal_specific_features(self, die_config: DieConfig) -> dict:
        """端子专用结构设计"""
        features = {}

        if die_config.terminal_type == "faston":
            features = {
                "terminal_type": "FASTON快接端子",
                "special_features": [
                    {
                        "name": "弹爪成型镶件",
                        "description": "带回弹补偿的弹爪成型镶件，确保夹紧力一致性",
                        "material": "SKD11/ASP-60",
                        "hardness": "HRC60-62"
                    },
                    {
                        "name": "自锁倒钩成型",
                        "description": "倒钩成型工位，确保端子保持力",
                        "precision": "±0.02mm"
                    },
                    {
                        "name": "接触凸点成型",
                        "description": "冷镦成型接触凸点，保证接触可靠性",
                        "surface_requirement": "Ra<0.4"
                    }
                ],
                "critical_dimensions": [
                    {"name": "弹爪开口尺寸", "tolerance": "±0.03mm"},
                    {"name": "倒钩角度", "tolerance": "±1°"},
                    {"name": "接触点位置", "tolerance": "±0.05mm"}
                ]
            }

        elif die_config.terminal_type == "power_insert":
            features = {
                "terminal_type": "电源插片端子",
                "special_features": [
                    {
                        "name": "倒刺成型镶件",
                        "description": "倒刺成型，防止端子退出",
                        "angle": "25-35°"
                    },
                    {
                        "name": "平面度整形",
                        "description": "整形工位控制插片平面度",
                        "requirement": "<0.03mm"
                    },
                    {
                        "name": "焊接脚成型",
                        "description": "焊接脚折弯成型",
                        "angle_tolerance": "±0.5°"
                    }
                ],
                "critical_dimensions": [
                    {"name": "插片厚度", "tolerance": "±0.01mm"},
                    {"name": "插片宽度", "tolerance": "±0.02mm"},
                    {"name": "平面度", "tolerance": "<0.03mm"}
                ]
            }

        elif die_config.terminal_type == "crimp":
            features = {
                "terminal_type": "冷压接线端子",
                "special_features": [
                    {
                        "name": "卷圆成型镶件",
                        "description": "3-4步卷圆成型，保证圆度",
                        "roundness_requirement": "<0.05mm"
                    },
                    {
                        "name": "喇叭口成型",
                        "description": "口部喇叭口，便于导线插入",
                        "angle": "15-20°"
                    },
                    {
                        "name": "压线翼成型",
                        "description": "压线翼折弯成型",
                        "crimp_quality": "符合AWG标准"
                    }
                ],
                "critical_dimensions": [
                    {"name": "筒体直径", "tolerance": "±0.05mm"},
                    {"name": "卷圆圆度", "tolerance": "<0.05mm"},
                    {"name": "压接高度", "tolerance": "±0.05mm"}
                ]
            }

        elif die_config.terminal_type == "spring_contact":
            features = {
                "terminal_type": "弹片接触端子",
                "special_features": [
                    {
                        "name": "悬臂梁成型",
                        "description": "悬臂梁结构弹片成型",
                        "spring_back_compensation": "已考虑"
                    },
                    {
                        "name": "接触凸点冷镦",
                        "description": "接触区域冷镦成型凸点",
                        "hardness_requirement": "HV300-350"
                    },
                    {
                        "name": "应力释放槽",
                        "description": "根部应力释放槽设计",
                        "radius": "≥0.5mm"
                    }
                ],
                "critical_dimensions": [
                    {"name": "梁长度", "tolerance": "±0.05mm"},
                    {"name": "接触压力", "tolerance": "±10%"},
                    {"name": "自由高度", "tolerance": "±0.05mm"}
                ]
            }

        elif die_config.terminal_type == "idc":
            features = {
                "terminal_type": "刺破式端子(IDC)",
                "special_features": [
                    {
                        "name": "刺破齿成型",
                        "description": "尖锐刺破齿成型",
                        "angle": "30-45°"
                    },
                    {
                        "name": "压线爪",
                        "description": "压线爪成型",
                        "angle": "15-20°"
                    },
                    {
                        "name": "绝缘位移槽",
                        "description": "绝缘位移槽设计",
                        "precision": "±0.02mm"
                    }
                ],
                "critical_dimensions": [
                    {"name": "刺破齿间距", "tolerance": "±0.02mm"},
                    {"name": "刺破深度", "tolerance": "±0.03mm"},
                    {"name": "齿刃锋利度", "requirement": "Ra<0.2"}
                ]
            }

        else:
            features = {
                "terminal_type": "通用端子",
                "special_features": [],
                "critical_dimensions": []
            }

        return features

    def calculate_die_cost(self, die_config: DieConfig, station_count: int = 8) -> dict:
        """计算模具成本"""
        mold_base_cost = {
            "MB-200x160": 3500,
            "MB-250x200": 4500,
            "MB-315x250": 6000,
            "MB-400x315": 8500,
            "MB-500x400": 12000,
            "MB-630x500": 18000,
        }

        mold_base = self.select_mold_base(die_config)
        base_cost = mold_base_cost.get(mold_base.model, 6000)

        template_cost = station_count * 400
        work_parts_cost = station_count * 600
        standard_parts_cost = 1500
        machining_cost = 8000
        design_cost = 3000
        heat_treatment_cost = 2000
        trial_cost = 3000

        total_cost = (base_cost + template_cost + work_parts_cost + 
                     standard_parts_cost + machining_cost + design_cost + 
                     heat_treatment_cost + trial_cost)

        profit_margin = 0.3
        quotation = total_cost * (1 + profit_margin)

        return {
            "breakdown": {
                "模架": base_cost,
                "模板": template_cost,
                "工作零件": work_parts_cost,
                "标准件": standard_parts_cost,
                "加工费": machining_cost,
                "设计费": design_cost,
                "热处理": heat_treatment_cost,
                "试模费": trial_cost
            },
            "total_cost": round(total_cost, 2),
            "quotation": round(quotation, 2),
            "profit_margin": profit_margin,
            "station_count": station_count
        }