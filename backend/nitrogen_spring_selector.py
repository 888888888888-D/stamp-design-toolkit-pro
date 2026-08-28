"""
氮气弹簧选型模块
内置常用规格数据，支持按力值和按尺寸两种选型方式
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class NitrogenSpring:
    model: str
    initial_force: float  # N
    stroke: float  # mm
    total_length: float  # mm
    cylinder_diameter: float  # mm
    rod_diameter: float  # mm
    max_pressure: float  # MPa
    mounting_type: str = "法兰安装"


class NitrogenSpringSelector:
    """氮气弹簧选型"""

    SPRING_CATALOG = [
        NitrogenSpring("X170-025", 1700, 25, 95, 19, 8, 15, "法兰安装"),
        NitrogenSpring("X170-038", 1700, 38, 138, 19, 8, 15, "法兰安装"),
        NitrogenSpring("X170-050", 1700, 50, 172, 19, 8, 15, "法兰安装"),
        NitrogenSpring("X350-025", 3500, 25, 108, 25, 10, 15, "法兰安装"),
        NitrogenSpring("X350-038", 3500, 38, 145, 25, 10, 15, "法兰安装"),
        NitrogenSpring("X350-050", 3500, 50, 180, 25, 10, 15, "法兰安装"),
        NitrogenSpring("X350-075", 3500, 75, 255, 25, 10, 15, "法兰安装"),
        NitrogenSpring("X750-025", 7500, 25, 120, 32, 12, 15, "法兰安装"),
        NitrogenSpring("X750-050", 7500, 50, 200, 32, 12, 15, "法兰安装"),
        NitrogenSpring("X750-080", 7500, 80, 290, 32, 12, 15, "法兰安装"),
        NitrogenSpring("X750-100", 7500, 100, 350, 32, 12, 15, "法兰安装"),
        NitrogenSpring("X1500-025", 15000, 25, 140, 38, 16, 15, "法兰安装"),
        NitrogenSpring("X1500-050", 15000, 50, 220, 38, 16, 15, "法兰安装"),
        NitrogenSpring("X1500-080", 15000, 80, 310, 38, 16, 15, "法兰安装"),
        NitrogenSpring("X1500-100", 15000, 100, 370, 38, 16, 15, "法兰安装"),
        NitrogenSpring("X3000-025", 30000, 25, 155, 50, 20, 15, "法兰安装"),
        NitrogenSpring("X3000-050", 30000, 50, 240, 50, 20, 15, "法兰安装"),
        NitrogenSpring("X3000-080", 30000, 80, 330, 50, 20, 15, "法兰安装"),
        NitrogenSpring("X3000-100", 30000, 100, 395, 50, 20, 15, "法兰安装"),
        NitrogenSpring("X5000-050", 50000, 50, 260, 63, 25, 15, "法兰安装"),
        NitrogenSpring("X5000-080", 50000, 80, 355, 63, 25, 15, "法兰安装"),
        NitrogenSpring("X5000-100", 50000, 100, 420, 63, 25, 15, "法兰安装"),
        NitrogenSpring("X7500-050", 75000, 50, 275, 75, 30, 15, "法兰安装"),
        NitrogenSpring("X7500-080", 75000, 80, 370, 75, 30, 15, "法兰安装"),
        NitrogenSpring("X7500-100", 75000, 100, 440, 75, 30, 15, "法兰安装"),
    ]

    def select_by_force(self, required_force: float, stroke: float) -> list:
        """按力值选型

        Args:
            required_force: 所需力值 (N)
            stroke: 所需行程 (mm)

        Returns:
            匹配的氮气弹簧列表
        """
        safety_factor = 1.3
        target_force = required_force * safety_factor

        matches = []
        for spring in self.SPRING_CATALOG:
            if spring.initial_force >= target_force and spring.stroke >= stroke:
                matches.append({
                    "model": spring.model,
                    "initial_force": spring.initial_force,
                    "stroke": spring.stroke,
                    "total_length": spring.total_length,
                    "cylinder_diameter": spring.cylinder_diameter,
                    "rod_diameter": spring.rod_diameter,
                    "force_margin": round((spring.initial_force - target_force) / target_force * 100, 1),
                    "stroke_margin": round((spring.stroke - stroke) / stroke * 100, 1) if stroke > 0 else 0,
                    "mounting_type": spring.mounting_type
                })

        matches.sort(key=lambda x: x["initial_force"])
        return matches

    def select_by_dimensions(self, max_diameter: float, max_length: float,
                             required_force: float) -> list:
        """按尺寸选型

        Args:
            max_diameter: 最大允许直径 (mm)
            max_length: 最大允许长度 (mm)
            required_force: 所需力值 (N)

        Returns:
            匹配的氮气弹簧列表
        """
        matches = []
        for spring in self.SPRING_CATALOG:
            if (spring.cylinder_diameter <= max_diameter and
                    spring.total_length <= max_length and
                    spring.initial_force >= required_force):
                matches.append({
                    "model": spring.model,
                    "initial_force": spring.initial_force,
                    "stroke": spring.stroke,
                    "total_length": spring.total_length,
                    "cylinder_diameter": spring.cylinder_diameter,
                    "rod_diameter": spring.rod_diameter,
                    "mounting_type": spring.mounting_type
                })

        matches.sort(key=lambda x: x["cylinder_diameter"])
        return matches

    def get_preload_force(self, model: str, preload: float) -> float:
        """计算预压力"""
        for spring in self.SPRING_CATALOG:
            if spring.model == model:
                return spring.initial_force * (1 + preload / spring.stroke * 0.1)
        return 0.0