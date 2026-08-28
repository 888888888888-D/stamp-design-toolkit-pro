"""冲压过程仿真引擎

计算冲压工艺的力-位移曲线、能量消耗、温度变化、生产节拍等参数，
并生成可用于前端动画的关键帧数据。
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any


# 材料抗剪强度 (MPa)
SHEAR_STRENGTH: dict[str, float] = {
    "C5191": 380, "C5210": 400, "C17200": 550, "C2680": 320,
    "SUS301": 530, "SUS304": 520, "Q235": 380, "SPCC": 320,
    "08F": 260, "10#": 300, "20#": 340, "45#": 450,
    "65Mn": 550, "60Si2Mn": 600,
}

# 材料抗拉强度 (MPa)
TENSILE_STRENGTH: dict[str, float] = {
    "C5191": 540, "C5210": 570, "C17200": 1100, "C2680": 420,
    "SUS301": 750, "SUS304": 620, "Q235": 420, "SPCC": 380,
    "08F": 320, "10#": 340, "20#": 420, "45#": 600,
}

# 材料弹性模量 (GPa)
ELASTIC_MODULUS: dict[str, float] = {
    "C5191": 110, "C5210": 110, "C17200": 128, "C2680": 105,
    "SUS301": 193, "SUS304": 193, "Q235": 210, "SPCC": 210,
    "08F": 200, "10#": 206, "20#": 206, "45#": 210,
}


@dataclass
class SimulationFrame:
    """仿真关键帧"""
    time: float          # 时间 (s)
    stroke: float        # 滑块位移 (mm)，0=上止点，正值向下
    punch_force: float   # 冲压力 (kN)
    stripper_force: float  # 卸料力 (kN)
    punch_position: float  # 凸模Y位置 (mm)
    stripper_position: float  # 卸料板Y位置 (mm)
    phase: str           # 阶段: open / approach / contact / cutting / stripping / return
    stress: float = 0.0  # 最大等效应力 (MPa)
    temperature: float = 25.0  # 刃口温度 (°C)


class StampingSimulator:
    """冲压过程仿真器"""

    def __init__(self, config: dict | None = None):
        self.config = config or {}
        self.material = self.config.get("part_material", "SPCC")
        self.thickness = float(self.config.get("part_thickness", 1.0))
        self.punch_diameter = float(self.config.get("punch_diameter", 10))
        self.spm = float(self.config.get("spm", 200))
        self.stripper_stroke = float(self.config.get("stripper_stroke", 12))
        self.die_type = self.config.get("die_type", "blanking")

    # ------------------------------------------------------------------
    # 核心计算
    # ------------------------------------------------------------------
    def calculate_blanking_force(self) -> dict:
        """计算冲裁力（平刃口凸模）"""
        tau = SHEAR_STRENGTH.get(self.material, 320)  # MPa = N/mm²
        t = self.thickness
        d = self.punch_diameter
        # 冲裁周长
        perimeter = math.pi * d
        # 冲裁力 F = L * t * τ (N)
        F_blank = perimeter * t * tau / 1000  # kN
        # 卸料力 (10-20% 冲裁力)
        F_strip = F_blank * 0.15
        # 推件力 (10-15%)
        F_push = F_blank * 0.12
        # 总压力
        F_total = F_blank + F_strip + F_push
        # 冲裁功 W = F * s (J)，s 约为板厚的 0.5-0.7 倍
        work = F_blank * 1000 * t * 0.6 / 1000  # J
        return {
            "blanking_force_kN": round(F_blank, 2),
            "stripping_force_kN": round(F_strip, 2),
            "pushing_force_kN": round(F_push, 2),
            "total_force_kN": round(F_total, 2),
            "work_per_stroke_J": round(work, 2),
            "shear_strength_MPa": tau,
            "perimeter_mm": round(perimeter, 2),
        }

    def calculate_bending_force(self) -> dict:
        """计算弯曲力（V形自由弯曲）"""
        sigma_b = TENSILE_STRENGTH.get(self.material, 380)
        t = self.thickness
        bend_r = float(self.config.get("bend_radius", 2.0))
        bend_angle = float(self.config.get("bend_angle", 90))
        # 假设弯曲件宽度
        bend_width = float(self.config.get("bend_width", 50))
        # V形弯曲力 F = 0.6 * K * B * t² * σb / (r + t)
        # K 系数：自由弯曲 0.6，校正弯曲 1.3
        K = 0.6
        F_bend = K * bend_width * t ** 2 * sigma_b / (bend_r + t) / 1000  # kN
        # 回弹角估算
        E = ELASTIC_MODULUS.get(self.material, 210) * 1000  # MPa
        springback = bend_angle * (sigma_b * (bend_r + t)) / (E * bend_r) * 0.5
        return {
            "bending_force_kN": round(F_bend, 2),
            "springback_angle_deg": round(springback, 2),
            "min_bend_radius": round(t * 0.5, 2),
            "bend_width_mm": bend_width,
        }

    def calculate_drawing_force(self) -> dict:
        """计算拉深力"""
        sigma_b = TENSILE_STRENGTH.get(self.material, 380)
        t = self.thickness
        d = float(self.config.get("draw_diameter", 30))
        # 拉深力 F = π * d * t * σb * K
        # K 系数：首次拉深 0.75-0.95
        K = 0.85
        F_draw = math.pi * d * t * sigma_b * K / 1000  # kN
        # 压边力 (20-30% 拉深力)
        F_binder = F_draw * 0.25
        # 极限拉深比
        m = 0.55  # 首次拉深极限
        max_diameter = d / m
        return {
            "drawing_force_kN": round(F_draw, 2),
            "binder_force_kN": round(F_binder, 2),
            "total_force_kN": round(F_draw + F_binder, 2),
            "limit_drawing_ratio": m,
            "max_blank_diameter_mm": round(max_diameter, 2),
            "thinning_rate_percent": round(t * 0.1 / d * 100, 2),
        }

    def calculate_production_metrics(self) -> dict:
        """计算生产指标"""
        spm = self.spm
        cycle_time = 60 / spm  # s
        # 有效生产时间（85% OEE）
        oee = 0.85
        hourly_output = spm * 60 * oee
        daily_output = hourly_output * 8
        # 能耗
        forces = self.calculate_blanking_force()
        work = forces["work_per_stroke_J"]
        power_kw = work * spm / 60 / 1000 * 1.5  # 1.5 效率系数
        return {
            "spm": spm,
            "cycle_time_s": round(cycle_time, 3),
            "hourly_output": round(hourly_output),
            "daily_output_8h": round(daily_output),
            "energy_per_stroke_J": round(work, 2),
            "power_kW": round(power_kw, 3),
            "oee_percent": oee * 100,
        }

    # ------------------------------------------------------------------
    # 仿真关键帧生成
    # ------------------------------------------------------------------
    def generate_frames(self, frame_count: int = 60) -> list[dict]:
        """生成冲压循环仿真关键帧"""
        frames = []
        forces = self.calculate_blanking_force()
        F_max = forces["blanking_force_kN"]
        F_strip = forces["stripping_force_kN"]
        cycle = 60 / self.spm  # 一个循环时间
        total_stroke = self.stripper_stroke + self.thickness * 3 + 10  # 总行程

        for i in range(frame_count):
            t_norm = i / (frame_count - 1)  # 0~1
            time = t_norm * cycle

            # 滑块运动：正弦曲线（曲柄滑块近似）
            # 0-0.25: 上止点→下止点（下行）
            # 0.25-0.5: 下止点→上止点（上行）
            # 0.5-1.0: 上止点停留（送料时间）
            if t_norm < 0.5:
                crank_angle = t_norm * 2 * math.pi  # 0~π
                stroke = total_stroke * (1 - math.cos(crank_angle)) / 2
            else:
                stroke = 0

            # 阶段判断
            if stroke < 1:
                phase = "open"
                punch_force = 0
                stripper_force = 0
            elif stroke < self.stripper_stroke:
                phase = "approach"
                punch_force = 0
                stripper_force = F_strip * (stroke / self.stripper_stroke)
            elif stroke < self.stripper_stroke + self.thickness * 0.5:
                phase = "contact"
                progress = (stroke - self.stripper_stroke) / (self.thickness * 0.5)
                punch_force = F_max * progress
                stripper_force = F_strip
            elif stroke < self.stripper_stroke + self.thickness * 1.2:
                phase = "cutting"
                # 冲裁阶段：力先升后降
                progress = (stroke - self.stripper_stroke - self.thickness * 0.5) / (self.thickness * 0.7)
                punch_force = F_max * (1 - 0.3 * progress) if progress < 1 else F_max * 0.7
                stripper_force = F_strip
            else:
                phase = "stripping"
                punch_force = max(0, F_max * 0.3 * (1 - (stroke - self.stripper_stroke - self.thickness * 1.2) / 10))
                stripper_force = F_strip * 0.5

            # 凸模位置（相对于初始位置，向下为负）
            punch_pos = -stroke
            # 卸料板位置
            stripper_pos = -min(stroke, self.stripper_stroke)

            # 应力估算
            stress = punch_force / (math.pi * self.punch_diameter * self.thickness) * 1000 if punch_force > 0 else 0

            # 温度估算（绝热剪切带温升）
            if phase == "cutting":
                temp_rise = 200 * (punch_force / F_max)
            else:
                temp_rise = 0
            temperature = 25 + temp_rise

            frames.append(SimulationFrame(
                time=round(time, 4),
                stroke=round(stroke, 3),
                punch_force=round(punch_force, 3),
                stripper_force=round(stripper_force, 3),
                punch_position=round(punch_pos, 3),
                stripper_position=round(stripper_pos, 3),
                phase=phase,
                stress=round(stress, 1),
                temperature=round(temperature, 1),
            ).__dict__)

        return frames

    # ------------------------------------------------------------------
    # 完整仿真报告
    # ------------------------------------------------------------------
    def run_full_simulation(self) -> dict:
        """运行完整冲压仿真"""
        result = {
            "material": self.material,
            "thickness_mm": self.thickness,
            "die_type": self.die_type,
        }

        if self.die_type == "bending":
            result["forces"] = self.calculate_bending_force()
        elif self.die_type == "drawing":
            result["forces"] = self.calculate_drawing_force()
        else:
            result["forces"] = self.calculate_blanking_force()

        result["production"] = self.calculate_production_metrics()
        result["frames"] = self.generate_frames(60)

        # 关键指标
        result["summary"] = {
            "max_force_kN": result["forces"].get("total_force_kN", result["forces"].get("blanking_force_kN", 0)),
            "cycle_time_s": result["production"]["cycle_time_s"],
            "hourly_output": result["production"]["hourly_output"],
            "power_kW": result["production"]["power_kW"],
            "recommended_press_tons": round(result["forces"].get("total_force_kN", 10) / 9.81 * 1.3, 1),
        }

        return result
