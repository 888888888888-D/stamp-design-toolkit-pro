"""
成本估算引擎
提供模具制造的材料成本、加工成本和总成本估算功能
"""

from dataclasses import dataclass, field
from typing import Optional, Union


@dataclass
class CostEstimateResult:
    material_cost: float = 0.0
    processing_cost: float = 0.0
    total_cost: float = 0.0
    unit_cost: float = 0.0
    details: dict = field(default_factory=dict)
    unit: str = "元"


class CostEstimator:
    """成本估算引擎"""

    PROCESS_HOURLY_RATES = {
        "线切割": 60,
        "CNC加工": 120,
        "电火花": 80,
        "磨削": 50,
        "钳工装配": 45,
        "热处理": 40,
        "表面处理": 35,
        "普通铣削": 55,
        "普通车削": 50,
        "钻孔": 40,
        "焊接": 60,
        "抛光": 45,
    }

    COMPLEXITY_FACTOR = {
        "simple": 1.0,
        "medium": 1.5,
        "complex": 2.5,
        "very_complex": 4.0,
    }

    def estimate_material_cost(self, material, thickness: float,
                               area: float, quantity: int = 1) -> float:
        """材料成本估算

        Args:
            material: 材料属性字典或材料名称字符串
            thickness: 板厚 (mm)
            area: 面积 (mm²)
            quantity: 数量
        """
        if isinstance(material, str):
            from core.common_data import MATERIAL_DB
            if material in MATERIAL_DB:
                material = MATERIAL_DB[material]
            else:
                material = {"density": 7.85, "unit_price": 8.0, "utilization": 0.75}

        density = material.get("density", 7.85)  # g/cm³
        volume = area * thickness / 1000  # cm³
        weight = volume * density / 1000  # kg
        unit_price = material.get("unit_price", 8.0)  # 元/kg
        utilization = material.get("utilization", 0.75)

        material_cost = weight * unit_price * quantity / utilization
        return round(material_cost, 2)

    def estimate_processing_cost(self, process_type: str, complexity: str,
                                 quantity: int = 1,
                                 hourly_rate: Optional[float] = None) -> float:
        """加工成本估算

        Args:
            process_type: 加工类型
            complexity: 复杂度 (simple/medium/complex/very_complex)
            quantity: 数量
            hourly_rate: 小时费率，如不提供则使用默认值
        """
        if hourly_rate is None:
            hourly_rate = self.PROCESS_HOURLY_RATES.get(process_type, 60)

        # 修正(P2-4): base_hours已按复杂度区分，去除重复的factor乘子，与estimate_processing_time口径对齐
        base_hours = {
            "simple": 1.0,
            "medium": 3.0,
            "complex": 8.0,
            "very_complex": 20.0,
        }.get(complexity, 3.0)

        processing_cost = hourly_rate * base_hours * quantity
        return round(processing_cost, 2)

    def estimate_total_cost(self, material_cost: float, processing_cost: float,
                            overhead_rate: float = 0.15,
                            profit_rate: float = 0.20) -> CostEstimateResult:
        """总成本估算

        Args:
            material_cost: 材料成本
            processing_cost: 加工成本
            overhead_rate: 管理费率
            profit_rate: 利润率
        """
        direct_cost = material_cost + processing_cost
        overhead = direct_cost * overhead_rate
        subtotal = direct_cost + overhead
        profit = subtotal * profit_rate
        total = subtotal + profit

        return CostEstimateResult(
            material_cost=round(material_cost, 2),
            processing_cost=round(processing_cost, 2),
            total_cost=round(total, 2),
            unit_cost=round(total, 2),
            details={
                "direct_cost": round(direct_cost, 2),
                "overhead": round(overhead, 2),
                "overhead_rate": overhead_rate,
                "profit": round(profit, 2),
                "profit_rate": profit_rate,
                "formula": "总成本 = (材料费 + 加工费) × (1 + 管理费率) × (1 + 利润率)"
            }
        )

    def estimate_processing_time(self, process_type: str, complexity: str) -> float:
        """估算加工工时"""
        base_hours = {
            "线切割": {"simple": 1.5, "medium": 3.0, "complex": 6.0, "very_complex": 12.0},
            "CNC加工": {"simple": 1.0, "medium": 2.5, "complex": 5.0, "very_complex": 10.0},
            "电火花": {"simple": 2.0, "medium": 4.0, "complex": 8.0, "very_complex": 16.0},
            "磨削": {"simple": 0.5, "medium": 1.5, "complex": 3.0, "very_complex": 6.0},
            "钳工装配": {"simple": 0.5, "medium": 1.0, "complex": 2.0, "very_complex": 4.0},
        }
        return base_hours.get(process_type, {"simple": 1.0, "medium": 2.0,
                                             "complex": 4.0, "very_complex": 8.0}).get(complexity, 2.0)