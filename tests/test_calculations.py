#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
核心计算测试模块
测试 CalculationEngine 和各种计算功能的正确性
"""

import sys
import os
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestCalculationEngine(unittest.TestCase):
    """测试计算引擎"""

    @classmethod
    def setUpClass(cls):
        """初始化计算引擎"""
        from backend.calculation_engine import get_engine

        cls.engine = get_engine()

    def test_punch_force(self):
        """测试冲裁力计算"""
        result = self.engine.calc_punch_force(
            material_shear_strength=350, thickness=2.0, perimeter=100.0, safety_factor=1.3
        )
        # calc_punch_force returns dict with 'punch_force' in kN
        expected = 100 * 2.0 * 350 * 1.3 / 1000  # = 91 kN
        self.assertIsInstance(result, dict)
        self.assertIn("punch_force", result)
        self.assertAlmostEqual(result["punch_force"], expected, delta=1)
        self.assertGreater(result["punch_force"], 0)

    def test_bend_force_v(self):
        """测试V型弯曲力计算"""
        result = self.engine.calc_bend_force(
            material_tensile=400, thickness=2.0, width=50.0, die_opening=16.0, bend_type="V"
        )
        self.assertIsInstance(result, dict)
        self.assertIn("bend_force", result)
        self.assertGreater(result["bend_force"], 0)

    def test_bend_force_u(self):
        """测试U型弯曲力计算"""
        result = self.engine.calc_bend_force(
            material_tensile=400, thickness=2.0, width=50.0, die_opening=16.0, bend_type="U"
        )
        self.assertIsInstance(result, dict)
        self.assertIn("bend_force", result)
        self.assertGreater(result["bend_force"], 0)

    def test_draw_force(self):
        """测试拉伸力计算"""
        result = self.engine.calc_draw_force(
            material_tensile=400, thickness=1.5, blank_diameter=100.0, punch_diameter=60.0
        )
        self.assertIsInstance(result, dict)
        self.assertIn("draw_force", result)
        self.assertGreater(result["draw_force"], 0)

    def test_springback(self):
        """测试回弹计算"""
        result = self.engine.calc_springback(
            material_type="SUS304", thickness=2.0, inner_radius=5.0, bend_angle=90.0
        )
        self.assertIsInstance(result, dict)
        self.assertIn("springback_angle", result)
        self.assertGreaterEqual(result["springback_angle"], 0)
        self.assertLessEqual(result["springback_angle"], 90)

    def test_layout(self):
        """测试排样计算"""
        result = self.engine.calc_layout(
            part_width=50.0, part_length=80.0, strip_width=60.0, edge_margin=2.0, bridge_width=1.5
        )
        self.assertIsInstance(result, dict)
        self.assertIn("material_utilization", result)

    def test_die_size(self):
        """测试凹模尺寸计算"""
        result = self.engine.calc_die_size(
            punch_diameter=10.0, thickness=2.0, material_type="SPCC"
        )
        self.assertIsInstance(result, dict)
        self.assertIn("die_wall_thickness", result)

    def test_punch_length(self):
        """测试凸模长度计算"""
        result = self.engine.calc_punch_length(
            fixed_plate_thickness=20.0,
            pad_plate_thickness=10.0,
            stripper_thickness=15.0,
            safety_distance=5.0,
        )
        expected = 20 + 10 + 15 + 5  # = 50mm
        self.assertIsInstance(result, dict)
        self.assertIn("punch_length", result)
        self.assertAlmostEqual(result["punch_length"], expected, delta=0.1)

    def test_closing_height(self):
        """测试闭合高度计算"""
        result = self.engine.calc_closing_height(
            die_height=50.0, punch_height=60.0, stripper_height=15.0
        )
        self.assertIsInstance(result, dict)
        self.assertIn("closing_height", result)
        self.assertGreater(result["closing_height"], 0)

    def test_punch_strength(self):
        """测试凸模强度校核"""
        result = self.engine.calc_punch_strength(
            punch_diameter=10.0, punch_length=60.0, material_shear=350, punching_force=50000
        )
        self.assertIsInstance(result, dict)

    def test_unified_calculate(self):
        """测试统一计算入口"""
        from backend.calculation_engine import CalcType

        result = self.engine.calculate(
            CalcType.PUNCH_FORCE,
            {
                "material_shear_strength": 350,
                "thickness": 2.0,
                "perimeter": 100.0,
                "safety_factor": 1.3,
            },
        )
        self.assertIsNotNone(result)


class TestUnfoldCalculationEngine(unittest.TestCase):
    """测试折弯展开计算引擎"""

    @classmethod
    def setUpClass(cls):
        from backend.unfold_calculation_engine import UnfoldCalculationEngine

        cls.engine = UnfoldCalculationEngine()

    def test_l_bend(self):
        """测试L型折弯展开"""
        result = self.engine.calc_l_bend(
            material="SPCC", thickness=2.0, leg1=50.0, leg2=30.0, inner_radius=2.0, bend_angle=90.0
        )
        self.assertIsInstance(result, dict)
        self.assertIn("unfolded_length", result)
        self.assertGreater(result["unfolded_length"], 0)

    def test_u_bend(self):
        """测试U型折弯展开"""
        result = self.engine.calc_u_bend(
            material="SPCC", thickness=2.0, base=50.0, legs=30.0, inner_radius=2.0
        )
        self.assertIsInstance(result, dict)
        self.assertGreater(result["unfolded_length"], 0)

    def test_z_bend(self):
        """测试Z型折弯展开"""
        result = self.engine.calc_z_bend(
            material="SPCC", thickness=2.0, top=30.0, middle=20.0, bottom=30.0, inner_radius=2.0
        )
        self.assertIsInstance(result, dict)
        self.assertGreater(result["unfolded_length"], 0)


class TestCommonData(unittest.TestCase):
    """测试公共数据模块"""

    def test_material_db_exists(self):
        """测试材料数据库存在"""
        from core.common_data import MATERIAL_DB

        self.assertIsInstance(MATERIAL_DB, dict)
        self.assertGreater(len(MATERIAL_DB), 0)
        self.assertIn("SPCC", MATERIAL_DB)

    def test_material_properties(self):
        """测试材料属性完整性"""
        from core.common_data import MATERIAL_DB

        for name, props in MATERIAL_DB.items():
            self.assertIn("density", props)
            self.assertIn("shear_strength", props)
            self.assertIn("elastic_modulus", props)
            self.assertIn("yield_strength", props)

    def test_spring_table_exists(self):
        """测试弹簧表存在"""
        from core.common_data import SPRING_TABLE

        self.assertIsInstance(SPRING_TABLE, list)
        self.assertGreater(len(SPRING_TABLE), 0)

    def test_calc_functions(self):
        """测试工程计算公式"""
        from core.common_data import (
            calc_punch_force,
            calc_bend_force,
            calc_draw_force,
            calc_springback,
            calc_layout_parameters,
        )

        # 冲裁力
        f = calc_punch_force(shear_strength=350, thickness=2.0, perimeter=100.0, safety_factor=1.3)
        self.assertGreater(f, 0)

        # 弯曲力
        f = calc_bend_force(tensile_strength=400, thickness=2.0, width=50.0, die_opening=16.0)
        self.assertGreater(f, 0)

        # 拉伸力
        f = calc_draw_force(tensile_strength=400, thickness=1.5, blank_diameter=100.0, punch_diameter=60.0)
        self.assertGreater(f, 0)

        # 回弹
        angle = calc_springback(material_type="SUS304", thickness=2.0, inner_radius=5.0, bend_angle=90.0)
        self.assertGreaterEqual(angle, 0)

        # 排样参数
        result = calc_layout_parameters(
            part_width=50.0, part_length=80.0, strip_width=60.0, edge_margin=2.0, bridge_width=1.5
        )
        self.assertIsInstance(result, dict)


class TestExpressionParser(unittest.TestCase):
    """测试表达式解析器"""

    @classmethod
    def setUpClass(cls):
        from backend.expression_parser import ExpressionParser

        cls.parser = ExpressionParser()

    def test_simple_addition(self):
        result = self.parser.evaluate("2 + 3")
        self.assertEqual(result, 5)

    def test_complex_expression(self):
        result = self.parser.evaluate("(2 + 3) * 4 / 2")
        self.assertEqual(result, 10)

    def test_power(self):
        result = self.parser.evaluate("2 ^ 3")
        self.assertEqual(result, 8)

    def test_sqrt(self):
        result = self.parser.evaluate("sqrt(16)")
        self.assertEqual(result, 4)

    def test_trigonometry(self):
        import math

        result = self.parser.evaluate("sin(pi/2)")
        self.assertAlmostEqual(result, 1.0, delta=0.001)

    def test_with_variables(self):
        result = self.parser.evaluate("a + b * c", {"a": 1, "b": 2, "c": 3})
        self.assertEqual(result, 7)


class TestConfigManager(unittest.TestCase):
    """测试配置管理器"""

    def test_singleton(self):
        from core.config_manager import ConfigManager

        c1 = ConfigManager()
        c2 = ConfigManager()
        self.assertIs(c1, c2)

    def test_default_values(self):
        from core.config_manager import ConfigManager

        config = ConfigManager()
        # 主题字段已迁移到 ui.theme（新系统）
        self.assertEqual(config.get("ui.theme"), "default")
        self.assertEqual(config.get("language"), "zh")
        self.assertEqual(config.get("unit_length"), "mm")

    def test_set_get(self):
        from core.config_manager import ConfigManager

        config = ConfigManager()
        config.set("test_key", "test_value")
        self.assertEqual(config.get("test_key"), "test_value")


class TestDatabase(unittest.TestCase):
    """测试数据库模块"""

    @classmethod
    def setUpClass(cls):
        from backend.database import init_database

        init_database()

    def test_get_db(self):
        from backend.database import get_db

        db = get_db()
        self.assertIsNotNone(db)

    def test_save_and_get_calculation(self):
        from backend.database import get_db

        db = get_db()
        db.save_calculation("PUNCH_FORCE", {"t": 2.0}, {"force": 50000})
        history = db.get_calculation_history(limit=1)
        self.assertGreater(len(history), 0)

    def test_materials(self):
        from backend.database import get_db

        db = get_db()
        materials = db.get_all_materials()
        self.assertIsInstance(materials, list)
        self.assertGreater(len(materials), 0)

    def test_springs(self):
        from backend.database import get_db

        db = get_db()
        springs = db.get_springs()
        self.assertIsInstance(springs, list)
        self.assertGreater(len(springs), 0)


class TestCostEstimator(unittest.TestCase):
    """测试成本估算"""

    def test_estimate(self):
        from backend.cost_estimator import CostEstimator

        estimator = CostEstimator()
        material_cost = estimator.estimate_material_cost(
            material="SPCC", thickness=2.0, area=10000, quantity=1000
        )
        self.assertGreater(material_cost, 0)

        processing_cost = estimator.estimate_processing_cost(
            process_type="punching", complexity="medium", quantity=1000, hourly_rate=200
        )
        self.assertGreater(processing_cost, 0)


class TestSpringbackModel(unittest.TestCase):
    """测试回弹模型"""

    def test_predict(self):
        from backend.springback_model import SpringbackModel

        model = SpringbackModel()
        angle = model.predict_springback(
            material_type="SUS304",
            thickness=2.0,
            inner_radius=5.0,
            bend_angle=90.0,
            tensile_strength=520,
        )
        self.assertGreaterEqual(angle, 0)


class TestMoldBaseSelector(unittest.TestCase):
    """测试模架选型"""

    def test_select(self):
        from backend.mold_base_selector import MoldBaseSelector

        selector = MoldBaseSelector()
        result = selector.select_mold_base(
            die_length=200.0, die_width=150.0, die_height=50.0, mold_base_type="diagonal"
        )
        self.assertIsNotNone(result)


class TestHandbookKnowledge(unittest.TestCase):
    """测试手册知识库"""

    def test_k_factor(self):
        from backend.handbook_knowledge import HandbookKnowledge

        hb = HandbookKnowledge()
        k = hb.get_k_factor("SPCC", 2.0)
        self.assertIsNotNone(k)

    def test_punching_gap(self):
        from backend.handbook_knowledge import HandbookKnowledge

        hb = HandbookKnowledge()
        gap = hb.get_punching_gap("SPCC", 2.0)
        self.assertIsNotNone(gap)


if __name__ == "__main__":
    unittest.main(verbosity=2)