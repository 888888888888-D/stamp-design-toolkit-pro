#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""QuotationEngine 单元测试。

覆盖范围（P0 - 报价计算核心引擎）:
    - calc_weight: 重量计算（密度/板厚/面积/数量）
    - calc_material_cost: 材料费（含利用率/废料回收）
    - calc_processing_cost: 加工费（含默认费率/复杂度）
    - calc_total: 总价汇总（含管理费/利润）
"""

from __future__ import annotations

import pytest

from backend.quotation_engine import QuotationEngine


@pytest.fixture
def engine():
    return QuotationEngine()


# ==================== calc_weight ====================

class TestCalcWeight:
    """重量计算：W = V × ρ = (A × t) × ρ。"""

    def test_basic_calculation(self, engine):
        """标准碳钢计算：密度 7.85, 板厚 1mm, 面积 1000mm², 数量 1。"""
        result = engine.calc_weight({"density": 7.85}, thickness=1.0, area=1000.0)
        # volume = 1000 * 1 / 1000 = 1 cm³
        # weight = 1 * 7.85 / 1000 = 0.00785 kg
        # round(0.00785, 4) 在 Python 中因浮点表示为 0.0078
        assert result["weight_per_piece"] == 0.0078
        assert result["total_weight"] == 0.008
        assert result["unit"] == "kg"

    def test_quantity_multiplier(self, engine):
        """数量应乘到总重量上（基于未四舍五入的原始值比较）。"""
        r1 = engine.calc_weight({"density": 7.85}, thickness=1.0, area=1000.0, quantity=1)
        r10 = engine.calc_weight({"density": 7.85}, thickness=1.0, area=1000.0, quantity=10)
        # 总重量 = weight_per_piece * quantity，各自独立四舍五入
        # r1: round(0.00785, 3) = 0.008, r10: round(0.0785, 3) = 0.078
        # 由于四舍五入发生在不同阶段，直接比较 r1*10 会有舍入误差，
        # 改为验证 r10 约等于 10 倍单件重量（基于参数回显的精确值）
        expected = r1["parameters"]["area"] * r1["parameters"]["thickness"] / 1000 \
                   * r1["parameters"]["density"] / 1000 * 10
        assert r10["total_weight"] == pytest.approx(expected, abs=0.001)

    def test_default_density_when_missing(self, engine):
        """material 无 density 字段时应使用默认值 7.85。"""
        result = engine.calc_weight({}, thickness=1.0, area=1000.0)
        assert result["parameters"]["density"] == 7.85

    def test_returns_formula_and_parameters(self, engine):
        """返回结果应包含公式和参数回显。"""
        result = engine.calc_weight({"density": 8.0}, thickness=2.0, area=500.0, quantity=3)
        assert "formula" in result
        assert "W = V × ρ" in result["formula"]
        assert result["parameters"] == {
            "density": 8.0, "thickness": 2.0, "area": 500.0, "quantity": 3
        }

    def test_zero_thickness(self, engine):
        """板厚为 0 时重量应为 0。"""
        result = engine.calc_weight({"density": 7.85}, thickness=0, area=1000.0)
        assert result["weight_per_piece"] == 0.0
        assert result["total_weight"] == 0.0

    def test_zero_area(self, engine):
        """面积为 0 时重量应为 0。"""
        result = engine.calc_weight({"density": 7.85}, thickness=1.0, area=0)
        assert result["weight_per_piece"] == 0.0

    def test_precision_rounding(self, engine):
        """weight_per_piece 应保留 4 位小数，total_weight 保留 3 位。"""
        result = engine.calc_weight({"density": 7.85}, thickness=1.0, area=333.3, quantity=1)
        # 验证小数位数不超过 4/3
        assert round(result["weight_per_piece"], 4) == result["weight_per_piece"]
        assert round(result["total_weight"], 3) == result["total_weight"]


# ==================== calc_material_cost ====================

class TestCalcMaterialCost:
    """材料费计算：(重量 × 单价) / 利用率。"""

    def test_basic_calculation(self, engine):
        result = engine.calc_material_cost(weight=10.0, unit_price=5.0, utilization=0.75)
        # raw = 10 * 5 = 50
        # actual = 50 / 0.75 = 66.67
        assert result["material_cost"] == pytest.approx(66.67, abs=0.01)
        assert result["raw_cost"] == 50.0
        assert result["unit"] == "元"

    def test_default_utilization(self, engine):
        """默认利用率 0.75。"""
        result = engine.calc_material_cost(weight=10.0, unit_price=5.0)
        assert result["utilization"] == 0.75
        assert result["material_cost"] == pytest.approx(66.67, abs=0.01)

    def test_zero_utilization_uses_raw_cost(self, engine):
        """利用率为 0 时应直接用 raw_cost（避免除零）。"""
        result = engine.calc_material_cost(weight=10.0, unit_price=5.0, utilization=0)
        assert result["material_cost"] == 50.0  # 等于 raw_cost

    def test_scrap_value_calculation(self, engine):
        """废料回收价值 = raw_cost × (1 - 利用率) × 0.3。"""
        result = engine.calc_material_cost(weight=10.0, unit_price=5.0, utilization=0.75)
        # scrap = 50 * 0.25 * 0.3 = 3.75
        assert result["scrap_value"] == 3.75

    def test_full_utilization(self, engine):
        """利用率 100% 时废料价值为 0。"""
        result = engine.calc_material_cost(weight=10.0, unit_price=5.0, utilization=1.0)
        assert result["scrap_value"] == 0.0
        assert result["material_cost"] == 50.0

    def test_returns_formula_and_parameters(self, engine):
        result = engine.calc_material_cost(weight=10.0, unit_price=5.0)
        assert "formula" in result
        assert "利用率" in result["formula"]
        assert result["parameters"]["weight"] == 10.0
        assert result["parameters"]["unit_price"] == 5.0


# ==================== calc_processing_cost ====================

class TestCalcProcessingCost:
    """加工费计算：工时 × 单价。"""

    def test_basic_with_default_rate(self, engine):
        """使用默认费率（线切割 60 元/小时）。"""
        result = engine.calc_processing_cost("线切割", "simple", quantity=1)
        # base_hours=1.0, total_hours=1.0, cost = 1 * 60 = 60
        assert result["processing_cost"] == 60.0
        assert result["hourly_rate"] == 60
        assert result["total_hours"] == 1.0

    def test_custom_unit_price(self, engine):
        """自定义单价应覆盖默认费率。"""
        result = engine.calc_processing_cost("线切割", "simple", quantity=1, unit_price=100)
        assert result["hourly_rate"] == 100
        assert result["processing_cost"] == 100.0

    def test_complexity_levels(self, engine):
        """不同复杂度对应不同基础工时。"""
        complexities = {
            "simple": 1.0,
            "medium": 3.0,
            "complex": 8.0,
            "very_complex": 20.0,
        }
        for level, hours in complexities.items():
            result = engine.calc_processing_cost("CNC加工", level, quantity=1)
            assert result["total_hours"] == hours

    def test_unknown_complexity_defaults_to_medium(self, engine):
        """未知复杂度应回退到 medium (3.0 工时)。"""
        result = engine.calc_processing_cost("CNC加工", "unknown_level", quantity=1)
        assert result["total_hours"] == 3.0

    def test_unknown_process_type_default_rate(self, engine):
        """未知加工类型应使用默认费率 60。"""
        result = engine.calc_processing_cost("未知工艺", "simple", quantity=1)
        assert result["hourly_rate"] == 60

    def test_quantity_multiplier(self, engine):
        """数量应乘到总工时上。"""
        r1 = engine.calc_processing_cost("CNC加工", "medium", quantity=1)
        r5 = engine.calc_processing_cost("CNC加工", "medium", quantity=5)
        assert r5["total_hours"] == r1["total_hours"] * 5
        assert r5["processing_cost"] == r1["processing_cost"] * 5

    def test_all_default_rates_available(self, engine):
        """所有预设工艺都应有默认费率。"""
        process_types = ["线切割", "CNC加工", "电火花", "磨削", "钳工装配",
                         "热处理", "表面处理", "普通铣削", "普通车削",
                         "钻孔", "焊接", "抛光"]
        for pt in process_types:
            result = engine.calc_processing_cost(pt, "simple", quantity=1)
            assert result["hourly_rate"] > 0
            assert result["processing_cost"] > 0

    def test_returns_formula_and_parameters(self, engine):
        result = engine.calc_processing_cost("CNC加工", "complex", quantity=2, unit_price=120)
        assert "formula" in result
        assert "工时" in result["formula"]
        assert result["parameters"]["process_type"] == "CNC加工"
        assert result["parameters"]["complexity"] == "complex"
        assert result["parameters"]["quantity"] == 2


# ==================== calc_total ====================

class TestCalcTotal:
    """总价汇总：(材料费 + 加工费) × (1 + 管理费率) × (1 + 利润率)。"""

    def test_basic_calculation(self, engine):
        """默认管理费率 15%、利润率 20%。"""
        result = engine.calc_total(material_cost=100.0, processing_cost=50.0)
        # direct = 150
        # overhead = 150 * 0.15 = 22.5
        # subtotal = 172.5
        # profit = 172.5 * 0.20 = 34.5
        # total = 207.0
        assert result["direct_cost"] == 150.0
        assert result["overhead"] == 22.5
        assert result["subtotal"] == 172.5
        assert result["profit"] == 34.5
        assert result["total"] == 207.0

    def test_custom_rates(self, engine):
        """自定义管理费率和利润率。"""
        result = engine.calc_total(100.0, 50.0, overhead_rate=0.1, profit_rate=0.3)
        # direct = 150, overhead = 15, subtotal = 165, profit = 49.5, total = 214.5
        assert result["overhead"] == 15.0
        assert result["profit"] == 49.5
        assert result["total"] == 214.5

    def test_zero_rates(self, engine):
        """管理费率和利润率都为 0 时，总价 = 直接成本。"""
        result = engine.calc_total(100.0, 50.0, overhead_rate=0, profit_rate=0)
        assert result["total"] == 150.0
        assert result["overhead"] == 0.0
        assert result["profit"] == 0.0

    def test_zero_costs(self, engine):
        """材料和加工费都为 0 时总价应为 0。"""
        result = engine.calc_total(0, 0)
        assert result["total"] == 0.0
        assert result["direct_cost"] == 0.0

    def test_returns_formula_and_metadata(self, engine):
        result = engine.calc_total(100.0, 50.0)
        assert "formula" in result
        assert "管理费率" in result["formula"]
        assert result["overhead_rate"] == 0.15
        assert result["profit_rate"] == 0.20
        assert result["unit"] == "元"

    def test_rounding_to_two_decimals(self, engine):
        """所有金额应保留 2 位小数。"""
        result = engine.calc_total(33.333, 22.222, overhead_rate=0.15, profit_rate=0.20)
        for key in ("material_cost", "processing_cost", "direct_cost",
                    "overhead", "subtotal", "profit", "total"):
            value = result[key]
            assert round(value, 2) == value
