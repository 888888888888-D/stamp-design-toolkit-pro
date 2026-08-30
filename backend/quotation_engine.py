"""
报价计算引擎
提供重量计算、材料费、加工费、总价汇总等核心计算功能
"""

from typing import Optional


class QuotationEngine:
    """报价计算引擎"""

    def calc_weight(self, material: dict, thickness: float,
                    area: float, quantity: int = 1) -> dict:
        """重量计算

        Args:
            material: 材料属性 (含density)
            thickness: 板厚 (mm)
            area: 面积 (mm²)
            quantity: 数量

        Returns:
            重量计算结果
        """
        density = material.get("density", 7.85)
        volume_per_piece = area * thickness / 1000  # mm³ → cm³
        weight_per_piece = volume_per_piece * density / 1000  # g → kg
        total_weight = weight_per_piece * quantity

        return {
            "weight_per_piece": round(weight_per_piece, 4),
            "total_weight": round(total_weight, 3),
            "unit": "kg",
            "formula": "W = V × ρ = (A × t) × ρ",
            "parameters": {
                "density": density,
                "thickness": thickness,
                "area": area,
                "quantity": quantity
            }
        }

    def calc_material_cost(self, weight: float, unit_price: float,
                           utilization: float = 0.75) -> dict:
        """材料费计算

        Args:
            weight: 重量 (kg)
            unit_price: 单价 (元/kg)
            utilization: 材料利用率

        Returns:
            材料费计算结果
        """
        raw_cost = weight * unit_price
        actual_cost = raw_cost / utilization if utilization > 0 else raw_cost
        scrap_value = raw_cost * (1 - utilization) * 0.3  # 废料回收价值

        return {
            "material_cost": round(actual_cost, 2),
            "unit": "元",
            "raw_cost": round(raw_cost, 2),
            "scrap_value": round(scrap_value, 2),
            "utilization": utilization,
            "formula": "材料费 = (重量 × 单价) / 利用率",
            "parameters": {
                "weight": weight,
                "unit_price": unit_price,
                "utilization": utilization
            }
        }

    def calc_processing_cost(self, process_type: str, complexity: str,
                             quantity: int = 1,
                             unit_price: Optional[float] = None) -> dict:
        """加工费计算

        Args:
            process_type: 加工类型
            complexity: 复杂度 (simple/medium/complex/very_complex)
            quantity: 数量
            unit_price: 单价 (元/小时)，如不提供使用默认值

        Returns:
            加工费计算结果
        """
        default_rates = {
            "线切割": 60, "CNC加工": 120, "电火花": 80,
            "磨削": 50, "钳工装配": 45, "热处理": 40,
            "表面处理": 35, "普通铣削": 55, "普通车削": 50,
            "钻孔": 40, "焊接": 60, "抛光": 45,
        }
        if unit_price is None:
            unit_price = default_rates.get(process_type, 60)

        complexity_hours = {
            "simple": 1.0, "medium": 3.0, "complex": 8.0, "very_complex": 20.0
        }

        # 修正(P2-4): base_hours已按复杂度区分，去除重复的factor乘子
        base_hours = complexity_hours.get(complexity, 3.0)

        total_hours = base_hours * quantity
        processing_cost = total_hours * unit_price

        return {
            "processing_cost": round(processing_cost, 2),
            "unit": "元",
            "total_hours": round(total_hours, 2),
            "hourly_rate": unit_price,
            "complexity": complexity,
            "process_type": process_type,
            "formula": "加工费 = 工时 × 单价",
            "parameters": {
                "process_type": process_type,
                "complexity": complexity,
                "quantity": quantity,
                "unit_price": unit_price
            }
        }

    def calc_total(self, material_cost: float, processing_cost: float,
                   overhead_rate: float = 0.15,
                   profit_rate: float = 0.20) -> dict:
        """总价汇总

        Args:
            material_cost: 材料费
            processing_cost: 加工费
            overhead_rate: 管理费率
            profit_rate: 利润率

        Returns:
            总价汇总结果
        """
        direct_cost = material_cost + processing_cost
        overhead = direct_cost * overhead_rate
        subtotal = direct_cost + overhead
        profit = subtotal * profit_rate
        total = subtotal + profit

        return {
            "material_cost": round(material_cost, 2),
            "processing_cost": round(processing_cost, 2),
            "direct_cost": round(direct_cost, 2),
            "overhead": round(overhead, 2),
            "overhead_rate": overhead_rate,
            "subtotal": round(subtotal, 2),
            "profit": round(profit, 2),
            "profit_rate": profit_rate,
            "total": round(total, 2),
            "unit": "元",
            "formula": "总价 = (材料费 + 加工费) × (1 + 管理费率) × (1 + 利润率)"
        }
