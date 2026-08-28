#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ValidationEngine 单元测试。

覆盖范围（P0 - 计算输入安全关键模块）:
    - validate_numeric: 数值转换、范围校验、边界值
    - validate_material: 已知材料、数据库查询、空值处理
    - validate_thickness: 板厚范围（0.1-20.0mm）
    - validate_diameter: 直径范围（0.5-500.0mm）
    - validate_length / validate_angle / validate_force: 通用范围校验
"""

from __future__ import annotations

import pytest

from backend.validation_engine import ValidationEngine


@pytest.fixture
def engine():
    """每个测试用例独享的 ValidationEngine 实例（无状态，可复用）。"""
    return ValidationEngine()


# ==================== validate_numeric ====================

class TestValidateNumeric:
    """数值验证。"""

    def test_valid_integer_string(self, engine):
        result = engine.validate_numeric("42")
        assert result["valid"] is True
        assert result["value"] == 42.0

    def test_valid_float_string(self, engine):
        result = engine.validate_numeric("3.14")
        assert result["valid"] is True
        assert result["value"] == pytest.approx(3.14)

    def test_valid_float_value(self, engine):
        result = engine.validate_numeric(3.14)
        assert result["valid"] is True
        assert result["value"] == pytest.approx(3.14)

    def test_valid_negative_value(self, engine):
        result = engine.validate_numeric(-5)
        assert result["valid"] is True
        assert result["value"] == -5.0

    def test_valid_zero(self, engine):
        result = engine.validate_numeric(0)
        assert result["valid"] is True
        assert result["value"] == 0.0

    def test_invalid_string(self, engine):
        result = engine.validate_numeric("not a number")
        assert result["valid"] is False
        assert "不是有效的数值" in result["error"]
        assert result["value"] == "not a number"

    def test_invalid_none(self, engine):
        result = engine.validate_numeric(None)
        assert result["valid"] is False
        assert "不是有效的数值" in result["error"]

    def test_invalid_empty_string(self, engine):
        result = engine.validate_numeric("")
        assert result["valid"] is False

    def test_invalid_list(self, engine):
        result = engine.validate_numeric([1, 2, 3])
        assert result["valid"] is False

    def test_below_min_returns_error(self, engine):
        result = engine.validate_numeric(5, min_val=10)
        assert result["valid"] is False
        assert "小于最小值" in result["error"]
        assert result["min"] == 10

    def test_above_max_returns_error(self, engine):
        result = engine.validate_numeric(100, max_val=50)
        assert result["valid"] is False
        assert "大于最大值" in result["error"]
        assert result["max"] == 50

    def test_within_range_returns_success(self, engine):
        result = engine.validate_numeric(15, min_val=10, max_val=20)
        assert result["valid"] is True
        assert result["value"] == 15.0

    def test_boundary_min_inclusive(self, engine):
        """min_val 应是闭区间（包含边界）。"""
        result = engine.validate_numeric(10, min_val=10, max_val=20)
        assert result["valid"] is True

    def test_boundary_max_inclusive(self, engine):
        """max_val 应是闭区间（包含边界）。"""
        result = engine.validate_numeric(20, min_val=10, max_val=20)
        assert result["valid"] is True

    def test_no_range_constraint(self, engine):
        """不提供 min/max 时任何有效数值都应通过。"""
        result = engine.validate_numeric(999999)
        assert result["valid"] is True


# ==================== validate_material ====================

class TestValidateMaterial:
    """材料验证。"""

    def test_known_material_passes(self, engine):
        """VALID_MATERIALS 列表内的材料应通过校验。"""
        result = engine.validate_material("Q235A")
        assert result["valid"] is True
        assert result["material"] == "Q235A"

    def test_known_material_no_db_lookup(self, engine):
        """已知材料不应触发数据库查询（found_in_db 字段不应出现）。"""
        result = engine.validate_material("08F")
        assert result["valid"] is True
        assert "found_in_db" not in result

    def test_empty_name_rejected(self, engine):
        result = engine.validate_material("")
        assert result["valid"] is False
        assert "不能为空" in result["error"]

    def test_whitespace_only_name_rejected(self, engine):
        result = engine.validate_material("   ")
        assert result["valid"] is False
        assert "不能为空" in result["error"]

    def test_none_name_rejected(self, engine):
        result = engine.validate_material(None)
        assert result["valid"] is False
        assert "不能为空" in result["error"]

    def test_unknown_material_falls_back_to_db(self, engine, fresh_db):
        """非内置材料应回退到数据库查询；DB 无记录时返回失败。"""
        result = engine.validate_material("NONEXISTENT_MAT_XYZ")
        assert result["valid"] is False
        assert "未找到材料" in result["error"]
        assert "suggestion" in result

    def test_material_found_in_db(self, engine, fresh_db):
        """数据库中有记录的材料应通过校验，并标记 found_in_db=True。"""
        # 先在数据库插入一个测试材料
        conn = fresh_db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO materials (name, density, shear_strength, category) "
            "VALUES (?, ?, ?, ?)",
            ("TEST_DB_MAT", 7.85, 350, "测试"),
        )
        conn.commit()

        result = engine.validate_material("TEST_DB_MAT")
        assert result["valid"] is True
        assert result.get("found_in_db") is True


# ==================== validate_thickness ====================

class TestValidateThickness:
    """板厚验证（0.1-20.0mm）。"""

    def test_valid_thickness(self, engine):
        result = engine.validate_thickness(1.5)
        assert result["valid"] is True
        assert result["value"] == 1.5
        assert "0.1-20.0mm" in result["range"]

    def test_min_boundary_0_1(self, engine):
        """0.1mm 是下限（闭区间）。"""
        result = engine.validate_thickness(0.1)
        assert result["valid"] is True

    def test_max_boundary_20(self, engine):
        """20.0mm 是上限（闭区间）。"""
        result = engine.validate_thickness(20.0)
        assert result["valid"] is True

    def test_too_thin_rejected(self, engine):
        """板厚 < 0.1mm 应被拒绝。"""
        # 注意：validate_numeric 会先拦截 < 0.1 的情况
        result = engine.validate_thickness(0.05)
        assert result["valid"] is False
        assert "小于最小值" in result["error"]

    def test_too_thick_rejected(self, engine):
        """板厚 > 20.0mm 应被拒绝。"""
        result = engine.validate_thickness(25.0)
        assert result["valid"] is False
        assert "大于最大值" in result["error"]

    def test_invalid_type_rejected(self, engine):
        result = engine.validate_thickness("abc")
        assert result["valid"] is False
        assert "不是有效的数值" in result["error"]

    def test_string_value_accepted(self, engine):
        """字符串数字应被转换并接受。"""
        result = engine.validate_thickness("2.5")
        assert result["valid"] is True
        assert result["value"] == 2.5


# ==================== validate_diameter ====================

class TestValidateDiameter:
    """直径验证（0.5-500.0mm）。"""

    def test_valid_diameter(self, engine):
        result = engine.validate_diameter(100)
        assert result["valid"] is True
        assert result["value"] == 100.0

    def test_min_boundary_0_5(self, engine):
        result = engine.validate_diameter(0.5)
        assert result["valid"] is True

    def test_max_boundary_500(self, engine):
        result = engine.validate_diameter(500.0)
        assert result["valid"] is True

    def test_too_small_rejected(self, engine):
        result = engine.validate_diameter(0.1)
        assert result["valid"] is False
        assert "小于最小值" in result["error"]

    def test_too_large_rejected(self, engine):
        result = engine.validate_diameter(1000)
        assert result["valid"] is False
        assert "大于最大值" in result["error"]

    def test_invalid_type_rejected(self, engine):
        result = engine.validate_diameter(None)
        assert result["valid"] is False


# ==================== validate_length / angle / force ====================

class TestValidateLength:
    """长度验证。"""

    def test_default_range(self, engine):
        result = engine.validate_length(100)
        assert result["valid"] is True
        assert result["value"] == 100.0

    def test_custom_range(self, engine):
        result = engine.validate_length(50, min_val=10, max_val=200)
        assert result["valid"] is True

    def test_below_default_min(self, engine):
        """默认 min_val=0，负数应被拒绝。"""
        result = engine.validate_length(-1)
        assert result["valid"] is False


class TestValidateAngle:
    """角度验证（0-180 度）。"""

    def test_valid_angle(self, engine):
        result = engine.validate_angle(90)
        assert result["valid"] is True

    def test_min_boundary(self, engine):
        result = engine.validate_angle(0)
        assert result["valid"] is True

    def test_max_boundary(self, engine):
        result = engine.validate_angle(180)
        assert result["valid"] is True

    def test_negative_rejected(self, engine):
        result = engine.validate_angle(-1)
        assert result["valid"] is False

    def test_too_large_rejected(self, engine):
        result = engine.validate_angle(181)
        assert result["valid"] is False


class TestValidateForce:
    """力值验证（0-10000 kN）。"""

    def test_valid_force(self, engine):
        result = engine.validate_force(500)
        assert result["valid"] is True

    def test_min_boundary(self, engine):
        result = engine.validate_force(0)
        assert result["valid"] is True

    def test_max_boundary(self, engine):
        result = engine.validate_force(10000)
        assert result["valid"] is True

    def test_negative_rejected(self, engine):
        result = engine.validate_force(-1)
        assert result["valid"] is False

    def test_too_large_rejected(self, engine):
        result = engine.validate_force(10001)
        assert result["valid"] is False


# ==================== VALID_MATERIALS 常量完整性 ====================

class TestValidMaterialsConstant:
    """VALID_MATERIALS 列表完整性检查。"""

    def test_contains_carbon_steel(self, engine):
        assert "Q235A" in engine.VALID_MATERIALS
        assert "45钢" in engine.VALID_MATERIALS

    def test_contains_stainless_steel(self, engine):
        assert "304不锈钢" in engine.VALID_MATERIALS

    def test_contains_aluminum(self, engine):
        assert "6061铝" in engine.VALID_MATERIALS

    def test_contains_tool_steel(self, engine):
        assert "Cr12MoV" in engine.VALID_MATERIALS
        assert "SKD11" in engine.VALID_MATERIALS

    def test_list_not_empty(self, engine):
        assert len(engine.VALID_MATERIALS) > 0
