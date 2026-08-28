"""
折弯展开计算引擎
基于K因子法计算各类折弯的展开长度
"""

import math
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, Union


class UnfoldScenario(Enum):
    L_BEND = "L型折弯"
    U_BEND = "U型折弯"
    Z_BEND = "Z型折弯"
    V_BEND = "V型折弯"
    HEM_BEND = "卷边折弯"
    OFFSET_BEND = "偏移折弯"
    MULTI_BEND = "多道折弯"


@dataclass
class UnfoldResult:
    scenario: UnfoldScenario
    success: bool = True
    unfolded_length: float = 0.0
    details: dict = field(default_factory=dict)
    error: str = ""


class UnfoldCalculationEngine:
    """折弯展开计算引擎"""

    DEFAULT_K_FACTOR = 0.33

    def _resolve_material(self, material: Union[str, dict]) -> dict:
        """解析材料参数，支持字符串材料名或字典"""
        if isinstance(material, str):
            from core.common_data import MATERIAL_DB
            if material in MATERIAL_DB:
                return MATERIAL_DB[material]
            return {"k_factor": self.DEFAULT_K_FACTOR}
        return material

    def _calc_bend_allowance(self, k_factor: float, thickness: float,
                             inner_radius: float, bend_angle: float) -> float:
        """计算弯曲补偿量 (Bend Allowance)

        BA = (π × (R + K × t) × α) / 180
        """
        bend_allowance = (math.pi * (inner_radius + k_factor * thickness) * bend_angle) / 180
        return bend_allowance

    def _calc_bend_deduction(self, k_factor: float, thickness: float,
                             inner_radius: float, bend_angle: float) -> float:
        """计算弯曲扣除量 (Bend Deduction)

        BD = 2 × (R + t) × tan(α/2) - BA
        """
        ba = self._calc_bend_allowance(k_factor, thickness, inner_radius, bend_angle)
        outer_setback = 2 * (inner_radius + thickness) * math.tan(math.radians(bend_angle / 2))
        return outer_setback - ba

    def calc_l_bend(self, material, thickness: float,
                    leg1: float, leg2: float,
                    inner_radius: float, bend_angle: float = 90) -> dict:
        """L型折弯展开计算

        L = A + B - BD
        """
        material = self._resolve_material(material)
        k_factor = material.get("k_factor", self.DEFAULT_K_FACTOR)
        bd = self._calc_bend_deduction(k_factor, thickness, inner_radius, bend_angle)
        unfolded_length = leg1 + leg2 - bd

        return {
            "unfolded_length": round(unfolded_length, 3),
            "leg1": leg1,
            "leg2": leg2,
            "bend_angle": bend_angle,
            "inner_radius": inner_radius,
            "k_factor": k_factor,
            "bend_allowance": round(self._calc_bend_allowance(k_factor, thickness, inner_radius, bend_angle), 3),
            "bend_deduction": round(bd, 3),
            "formula": "L = A + B - BD"
        }

    def calc_u_bend(self, material, thickness: float,
                    base: float, legs: float,
                    inner_radius: float) -> dict:
        """U型折弯展开计算

        L = 底边 + 2 × 竖边 - 2 × BD
        """
        material = self._resolve_material(material)
        k_factor = material.get("k_factor", self.DEFAULT_K_FACTOR)
        bd = self._calc_bend_deduction(k_factor, thickness, inner_radius, 90)
        unfolded_length = base + 2 * legs - 2 * bd

        return {
            "unfolded_length": round(unfolded_length, 3),
            "base": base,
            "legs": legs,
            "inner_radius": inner_radius,
            "k_factor": k_factor,
            "bend_deduction": round(bd, 3),
            "formula": "L = B + 2 × H - 2 × BD"
        }

    def calc_z_bend(self, material, thickness: float,
                    top: float, middle: float, bottom: float,
                    inner_radius: float) -> dict:
        """Z型折弯展开计算

        L = 上边 + 2 × 弯曲段 - 2 × BD
        """
        material = self._resolve_material(material)
        k_factor = material.get("k_factor", self.DEFAULT_K_FACTOR)
        bd = self._calc_bend_deduction(k_factor, thickness, inner_radius, 90)
        unfolded_length = top + middle + bottom - 2 * bd

        return {
            "unfolded_length": round(unfolded_length, 3),
            "top": top,
            "middle": middle,
            "bottom": bottom,
            "inner_radius": inner_radius,
            "k_factor": k_factor,
            "bend_deduction": round(bd, 3),
            "formula": "L = A + B + C - 2 × BD"
        }

    def calc_v_bend(self, material, thickness: float,
                    leg1: float, leg2: float,
                    inner_radius: float, bend_angle: float) -> dict:
        """V型折弯展开计算

        L = A + B - BD (与L型类似，但角度可任意)
        """
        material = self._resolve_material(material)
        k_factor = material.get("k_factor", self.DEFAULT_K_FACTOR)
        bd = self._calc_bend_deduction(k_factor, thickness, inner_radius, bend_angle)
        unfolded_length = leg1 + leg2 - bd

        return {
            "unfolded_length": round(unfolded_length, 3),
            "leg1": leg1,
            "leg2": leg2,
            "bend_angle": bend_angle,
            "inner_radius": inner_radius,
            "k_factor": k_factor,
            "bend_allowance": round(self._calc_bend_allowance(k_factor, thickness, inner_radius, bend_angle), 3),
            "bend_deduction": round(bd, 3),
            "formula": "L = A + B - BD"
        }

    def calc_hem_bend(self, material, thickness: float,
                      length: float, hem_type: str = "flat") -> dict:
        """卷边折弯展开计算

        flat卷边: L = A + 1.5t
        open卷边: L = A + 2t
        """
        material = self._resolve_material(material)
        k_factor = material.get("k_factor", self.DEFAULT_K_FACTOR)
        if hem_type == "flat":
            hem_allowance = 1.5 * thickness
        elif hem_type == "open":
            hem_allowance = 2.0 * thickness
        else:
            hem_allowance = 1.5 * thickness

        unfolded_length = length + hem_allowance

        return {
            "unfolded_length": round(unfolded_length, 3),
            "length": length,
            "hem_type": hem_type,
            "hem_allowance": round(hem_allowance, 3),
            "k_factor": k_factor,
            "formula": f"L = A + {hem_allowance/thickness}t"
        }

    def calc_offset_bend(self, material, thickness: float,
                         leg1: float, offset: float, leg2: float,
                         inner_radius: float) -> dict:
        """偏移折弯展开计算

        L = A + 2×B + C - 2×BD
        """
        material = self._resolve_material(material)
        k_factor = material.get("k_factor", self.DEFAULT_K_FACTOR)
        bd = self._calc_bend_deduction(k_factor, thickness, inner_radius, 45)
        unfolded_length = leg1 + 2 * offset + leg2 - 2 * bd

        return {
            "unfolded_length": round(unfolded_length, 3),
            "leg1": leg1,
            "offset": offset,
            "leg2": leg2,
            "inner_radius": inner_radius,
            "k_factor": k_factor,
            "bend_deduction": round(bd, 3),
            "formula": "L = A + 2×B + C - 2×BD"
        }