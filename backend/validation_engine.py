"""
数据验证引擎
提供数值验证、材料验证、板厚验证和直径验证功能
"""

from typing import Any, Optional


class ValidationEngine:
    """数据验证引擎"""

    VALID_MATERIALS = [
        "Q235A", "Q345B", "08F", "10钢", "20钢", "45钢", "65Mn",
        "1Cr18Ni9Ti", "304不锈钢", "316不锈钢",
        "H62黄铜", "H68黄铜",
        "2A12(LY12)", "5052铝", "6061铝", "7075铝",
        "TC4钛合金", "Cr12MoV", "SKD11", "DC53"
    ]

    def validate_numeric(self, value: Any, min_val: float = None,
                         max_val: float = None) -> dict:
        """数值验证

        Args:
            value: 待验证的值
            min_val: 最小值
            max_val: 最大值

        Returns:
            验证结果
        """
        try:
            num = float(value)
        except (ValueError, TypeError):
            return {"valid": False, "error": "不是有效的数值", "value": value}

        if min_val is not None and num < min_val:
            return {
                "valid": False,
                "error": f"数值 {num} 小于最小值 {min_val}",
                "value": num,
                "min": min_val
            }

        if max_val is not None and num > max_val:
            return {
                "valid": False,
                "error": f"数值 {num} 大于最大值 {max_val}",
                "value": num,
                "max": max_val
            }

        return {"valid": True, "value": num}

    def validate_material(self, material_name: str) -> dict:
        """材料验证

        Args:
            material_name: 材料名称

        Returns:
            验证结果
        """
        if not material_name or not material_name.strip():
            return {"valid": False, "error": "材料名称不能为空"}

        # 先检查已知材料列表
        if material_name in self.VALID_MATERIALS:
            return {"valid": True, "material": material_name}

        # 再检查数据库
        from backend.database import get_db
        db = get_db()
        materials = db.search_materials(material_name)
        if materials:
            return {"valid": True, "material": material_name, "found_in_db": True}

        return {
            "valid": False,
            "error": f"未找到材料: {material_name}",
            "suggestion": "请检查材料名称是否正确，或在材料库中添加该材料"
        }

    def validate_thickness(self, thickness: any) -> dict:
        """板厚验证

        Args:
            thickness: 板厚值 (mm)

        Returns:
            验证结果
        """
        result = self.validate_numeric(thickness, min_val=0.1, max_val=20.0)
        if not result["valid"]:
            return result

        t = result["value"]
        if t < 0.1:
            return {"valid": False, "error": f"板厚 {t}mm 过小，冲压工艺通常板厚 ≥ 0.1mm", "value": t}
        if t > 20.0:
            return {"valid": False, "error": f"板厚 {t}mm 过大，冲压工艺通常板厚 ≤ 20mm", "value": t}

        return {"valid": True, "value": t, "range": "0.1-20.0mm"}

    def validate_diameter(self, diameter: any) -> dict:
        """直径验证

        Args:
            diameter: 直径值 (mm)

        Returns:
            验证结果
        """
        result = self.validate_numeric(diameter, min_val=0.5, max_val=500.0)
        if not result["valid"]:
            return result

        d = result["value"]
        if d < 0.5:
            return {"valid": False, "error": f"直径 {d}mm 过小", "value": d}
        if d > 500.0:
            return {"valid": False, "error": f"直径 {d}mm 过大", "value": d}

        return {"valid": True, "value": d}

    def validate_length(self, length: any, min_val: float = 0,
                        max_val: float = 2000.0) -> dict:
        """长度验证"""
        return self.validate_numeric(length, min_val=min_val, max_val=max_val)

    def validate_angle(self, angle: any) -> dict:
        """角度验证"""
        return self.validate_numeric(angle, min_val=0, max_val=180)

    def validate_force(self, force: any) -> dict:
        """力值验证"""
        return self.validate_numeric(force, min_val=0, max_val=10000)  # 最大10000kN