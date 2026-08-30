"""
工程数据模块
纯数据模块，无 GUI 依赖，包含材料数据库、弹簧表、间隙表、回弹系数表、
边缘余量表、润滑方案表以及工程计算公式函数。
"""

import math
from typing import Any

# ==============================================================================
# 材料数据库
# ==============================================================================
# 密度: g/cm³, 抗剪强度: MPa, 弹性模量: GPa, 屈服强度: MPa
# K因子: 无量纲, 硬化指数 n: 无量纲, 强度系数 K: MPa
MATERIAL_DB: dict[str, dict[str, Any]] = {
    "SPCC": {
        "density": 7.85,
        "shear_strength": 320,
        "elastic_modulus": 206,
        "yield_strength": 210,
        "k_factor": 0.35,
        "hardening_n": 0.22,
        "strength_coeff_k": 530,
        "category": "冷轧钢",
    },
    "Q235": {
        "density": 7.85,
        "shear_strength": 400,
        "elastic_modulus": 206,
        "yield_strength": 235,
        "k_factor": 0.38,
        "hardening_n": 0.20,
        "strength_coeff_k": 630,
        "category": "碳素结构钢",
    },
    "SUS304": {
        "density": 7.93,
        "shear_strength": 520,
        "elastic_modulus": 193,
        "yield_strength": 205,
        "k_factor": 0.40,
        "hardening_n": 0.45,
        "strength_coeff_k": 1275,
        "category": "奥氏体不锈钢",
    },
    "SUS301": {
        "density": 7.93,
        "shear_strength": 530,
        "elastic_modulus": 193,
        "yield_strength": 205,
        "k_factor": 0.42,
        "hardening_n": 0.42,
        "strength_coeff_k": 1300,
        "category": "奥氏体不锈钢",
    },
    "C5191": {
        "density": 8.80,
        "shear_strength": 380,
        "elastic_modulus": 110,
        "yield_strength": 310,
        "k_factor": 0.36,
        "hardening_n": 0.30,
        "strength_coeff_k": 700,
        "category": "磷青铜",
    },
    "AL5052": {
        "density": 2.68,
        "shear_strength": 180,
        "elastic_modulus": 70,
        "yield_strength": 193,
        "k_factor": 0.33,
        "hardening_n": 0.13,
        "strength_coeff_k": 340,
        "category": "铝合金",
    },
    "AL6061": {
        "density": 2.70,
        "shear_strength": 210,
        "elastic_modulus": 69,
        "yield_strength": 276,
        "k_factor": 0.34,
        "hardening_n": 0.15,
        "strength_coeff_k": 410,
        "category": "铝合金",
    },
    "T2紫铜": {
        "density": 8.96,
        "shear_strength": 220,
        "elastic_modulus": 110,
        "yield_strength": 70,
        "k_factor": 0.35,
        "hardening_n": 0.35,
        "strength_coeff_k": 450,
        "category": "紫铜",
    },
    "65Mn": {
        "density": 7.81,
        "shear_strength": 600,
        "elastic_modulus": 206,
        "yield_strength": 430,
        "k_factor": 0.40,
        "hardening_n": 0.16,
        "strength_coeff_k": 980,
        "category": "弹簧钢",
    },
}

# ==============================================================================
# 弹簧表
# ==============================================================================
# 线径(mm), 外径(mm), 自由长度(mm), 刚度(N/mm), 最大载荷(N)
SPRING_TABLE: list[dict[str, Any]] = [
    # ---- 矩形弹簧 ----
    {"type": "矩形弹簧", "wire_diameter": 2.0, "outer_diameter": 16.0, "free_length": 50.0, "stiffness": 12.5, "max_load": 350},
    {"type": "矩形弹簧", "wire_diameter": 2.5, "outer_diameter": 20.0, "free_length": 60.0, "stiffness": 18.0, "max_load": 550},
    {"type": "矩形弹簧", "wire_diameter": 3.0, "outer_diameter": 25.0, "free_length": 70.0, "stiffness": 25.0, "max_load": 800},
    {"type": "矩形弹簧", "wire_diameter": 4.0, "outer_diameter": 32.0, "free_length": 80.0, "stiffness": 40.0, "max_load": 1300},
    {"type": "矩形弹簧", "wire_diameter": 5.0, "outer_diameter": 40.0, "free_length": 100.0, "stiffness": 60.0, "max_load": 2200},
    {"type": "矩形弹簧", "wire_diameter": 6.0, "outer_diameter": 50.0, "free_length": 125.0, "stiffness": 85.0, "max_load": 3500},
    {"type": "矩形弹簧", "wire_diameter": 8.0, "outer_diameter": 63.0, "free_length": 150.0, "stiffness": 130.0, "max_load": 6000},
    # ---- 圆线弹簧 ----
    {"type": "圆线弹簧", "wire_diameter": 1.0, "outer_diameter": 10.0, "free_length": 30.0, "stiffness": 3.2, "max_load": 60},
    {"type": "圆线弹簧", "wire_diameter": 1.5, "outer_diameter": 14.0, "free_length": 40.0, "stiffness": 6.5, "max_load": 150},
    {"type": "圆线弹簧", "wire_diameter": 2.0, "outer_diameter": 18.0, "free_length": 50.0, "stiffness": 10.0, "max_load": 280},
    {"type": "圆线弹簧", "wire_diameter": 2.5, "outer_diameter": 22.0, "free_length": 60.0, "stiffness": 15.0, "max_load": 450},
    {"type": "圆线弹簧", "wire_diameter": 3.0, "outer_diameter": 28.0, "free_length": 70.0, "stiffness": 22.0, "max_load": 700},
    {"type": "圆线弹簧", "wire_diameter": 4.0, "outer_diameter": 35.0, "free_length": 90.0, "stiffness": 35.0, "max_load": 1200},
    {"type": "圆线弹簧", "wire_diameter": 5.0, "outer_diameter": 45.0, "free_length": 110.0, "stiffness": 55.0, "max_load": 2000},
]

# ==============================================================================
# 间隙表 (mm)
# ==============================================================================
GAP_TABLE: dict[str, dict[str, dict[str, float]]] = {
    "punch": {
        "冷轧钢": {
            "0.5": 0.04, "1.0": 0.06, "1.5": 0.08, "2.0": 0.10,
            "3.0": 0.14, "4.0": 0.18, "6.0": 0.26,
        },
        "不锈钢": {
            "0.5": 0.05, "1.0": 0.07, "1.5": 0.10, "2.0": 0.12,
            "3.0": 0.17, "4.0": 0.22, "6.0": 0.32,
        },
        "铝合金": {
            "0.5": 0.03, "1.0": 0.05, "1.5": 0.07, "2.0": 0.08,
            "3.0": 0.12, "4.0": 0.15, "6.0": 0.22,
        },
        "紫铜": {
            "0.5": 0.04, "1.0": 0.06, "1.5": 0.08, "2.0": 0.10,
            "3.0": 0.14, "4.0": 0.18, "6.0": 0.26,
        },
        "弹簧钢": {
            "0.5": 0.05, "1.0": 0.07, "1.5": 0.10, "2.0": 0.12,
            "3.0": 0.17, "4.0": 0.22, "6.0": 0.32,
        },
    },
    "bend": {
        "通用": {
            "0.5": 0.05, "1.0": 0.10, "1.5": 0.15, "2.0": 0.20,
            "3.0": 0.30, "4.0": 0.40, "6.0": 0.60,
        },
    },
    "draw": {
        "通用": {
            "0.5": 1.10, "1.0": 1.20, "1.5": 1.30, "2.0": 1.40,
            "3.0": 1.60, "4.0": 1.80, "6.0": 2.20,
        },
    },
}

# ==============================================================================
# 回弹系数表
# ==============================================================================
# r/t 比值 -> 回弹系数 K
SPRINGBACK_COEFF_TABLE: dict[str, list[tuple[float, float]]] = {
    "冷轧钢": [(0.5, 0.98), (1.0, 0.96), (2.0, 0.93), (3.0, 0.90), (5.0, 0.85), (10.0, 0.78)],
    "不锈钢": [(0.5, 0.97), (1.0, 0.94), (2.0, 0.90), (3.0, 0.86), (5.0, 0.80), (10.0, 0.72)],
    "铝合金": [(0.5, 0.99), (1.0, 0.97), (2.0, 0.95), (3.0, 0.92), (5.0, 0.88), (10.0, 0.82)],
    "紫铜":   [(0.5, 0.99), (1.0, 0.97), (2.0, 0.95), (3.0, 0.92), (5.0, 0.88), (10.0, 0.82)],
    "弹簧钢": [(0.5, 0.96), (1.0, 0.93), (2.0, 0.88), (3.0, 0.84), (5.0, 0.78), (10.0, 0.70)],
}

# ==============================================================================
# 边缘余量表 (mm)
# ==============================================================================
# 板厚(mm) -> 边缘余量
EDGE_MARGIN_TABLE: dict[str, float] = {
    "0.5": 1.5, "1.0": 2.0, "1.5": 2.5, "2.0": 3.0,
    "3.0": 4.0, "4.0": 5.0, "6.0": 7.0,
}

# ==============================================================================
# 润滑方案表
# ==============================================================================
LUBRICATION_TABLE: dict[str, dict[str, Any]] = {
    "冷轧钢":   {"type": "冲压油",    "viscosity": "中粘度", "recommendation": "高润滑冲压油，含极压添加剂"},
    "不锈钢":   {"type": "极压润滑剂", "viscosity": "高粘度", "recommendation": "Cl系或S系极压添加剂，高附着力"},
    "铝合金":   {"type": "挥发性冲压油","viscosity": "低粘度", "recommendation": "轻质矿物油，易于清洗"},
    "紫铜":     {"type": "冲压油",    "viscosity": "中粘度", "recommendation": "含活性硫的冲压油"},
    "弹簧钢":   {"type": "极压润滑剂", "viscosity": "高粘度", "recommendation": "高极压润滑剂，防止模具磨损"},
    "磷青铜":   {"type": "冲压油",    "viscosity": "中粘度", "recommendation": "含润滑添加剂的冲压油"},
}


# ==============================================================================
# 工程计算公式
# ==============================================================================

def calc_punch_force(
    shear_strength: float,
    thickness: float,
    perimeter: float,
    safety_factor: float = 1.3,
) -> float:
    """
    冲裁力计算 (N)

    P = K * L * t * τ

    参数:
        shear_strength: 材料抗剪强度 (MPa)
        thickness: 板厚 (mm)
        perimeter: 冲裁轮廓周长 (mm)
        safety_factor: 安全系数，默认 1.3
    返回:
        冲裁力 (N)
    """
    return safety_factor * perimeter * thickness * shear_strength


def calc_bend_force(
    tensile_strength: float,
    thickness: float,
    width: float,
    die_opening: float = 0.0,
) -> float:
    """
    弯曲力计算 (N)，U形弯曲

    P = (0.7 * K * B * t² * σb) / (R + t)  简化公式
    使用自由弯曲公式: P = (1.3 * B * t² * σb) / V

    参数:
        tensile_strength: 材料抗拉强度 (MPa)，约等于 1.3 * shear_strength
        thickness: 板厚 (mm)
        width: 弯曲宽度 (mm)
        die_opening: 凹模开口 (mm)，默认 8 * thickness
    返回:
        弯曲力 (N)
    """
    if die_opening <= 0:
        die_opening = 8.0 * thickness
    return (1.3 * width * thickness * thickness * tensile_strength) / die_opening


def calc_draw_force(
    tensile_strength: float,
    thickness: float,
    blank_diameter: float,
    punch_diameter: float,
    draw_coefficient: float = 0.0,
) -> float:
    """
    拉伸力计算 (N)

    P = π * dp * t * σb * K

    参数:
        tensile_strength: 材料抗拉强度 (MPa)
        thickness: 板厚 (mm)
        blank_diameter: 毛坯直径 (mm)
        punch_diameter: 凸模直径 (mm)
        draw_coefficient: 拉伸系数 (m = dp/D)，未提供时自动计算
    返回:
        拉伸力 (N)
    """
    if draw_coefficient <= 0:
        draw_coefficient = punch_diameter / blank_diameter if blank_diameter > 0 else 0.55

    # 修正系数 K 根据拉伸系数 m 估算
    if draw_coefficient >= 0.75:
        k = 0.40
    elif draw_coefficient >= 0.65:
        k = 0.55
    elif draw_coefficient >= 0.55:
        k = 0.70
    elif draw_coefficient >= 0.50:
        k = 0.85
    else:
        k = 1.00

    return math.pi * punch_diameter * thickness * tensile_strength * k


def calc_springback(
    bend_radius: float = 0.0,
    thickness: float = 1.0,
    elastic_modulus: float = 0.0,
    yield_strength: float = 0.0,
    material_type: str = "",
    inner_radius: float = 0.0,
    bend_angle: float = 90.0,
) -> float:
    """
    回弹量计算（角度修正系数）

    基于 r/t 比值和材料属性估算回弹量。
    返回回弹角 Δα (度)。

    简化公式: Δα = (3 * σs * r) / (E * t) * (180 / π)

    支持两种调用方式：
    1. 传具体属性: calc_springback(bend_radius, thickness, elastic_modulus, yield_strength)
    2. 传材料名: calc_springback(material_type="SUS304", thickness=2.0, inner_radius=5.0, bend_angle=90.0)

    参数:
        bend_radius: 弯曲半径 (mm)
        thickness: 板厚 (mm)
        elastic_modulus: 弹性模量 (GPa)
        yield_strength: 屈服强度 (MPa)
        material_type: 材料类型（如 "SUS304"）
        inner_radius: 弯曲内半径 (mm)
        bend_angle: 弯曲角度 (°)
    返回:
        回弹角度 (度)
    """
    # 如果提供了 material_type，从 MATERIAL_DB 查找属性
    if material_type and material_type in MATERIAL_DB:
        mat = MATERIAL_DB[material_type]
        elastic_modulus = mat["elastic_modulus"]
        yield_strength = mat["yield_strength"]
        if inner_radius > 0:
            bend_radius = inner_radius

    if thickness <= 0:
        return 0.0
    ratio = bend_radius / thickness
    delta_rad = (3.0 * yield_strength * ratio) / (elastic_modulus * 1000.0)
    return delta_rad * (180.0 / math.pi)


def calc_layout_parameters(
    part_length: float,
    part_width: float,
    thickness: float = 0.0,
    edge_margin: float = 0.0,
    bridge_width: float = 0.0,
    strip_width: float = 0.0,
) -> dict[str, float]:
    """
    排样参数计算

    参数:
        part_length: 零件长度 (mm)
        part_width: 零件宽度 (mm)
        thickness: 板厚 (mm)，未提供 strip_width 时用于自动计算
        edge_margin: 边缘余量 (mm)，未提供时按板厚自动估算
        bridge_width: 搭边宽度 (mm)，未提供时按板厚自动估算
        strip_width: 条料宽度 (mm)，直接指定时优先使用
    返回:
        dict: 包含步距、条料宽度、材料利用率等
    """
    if edge_margin <= 0:
        edge_margin = max(1.5, thickness * 1.0)
    if bridge_width <= 0:
        bridge_width = max(1.0, thickness * 0.8)

    step = part_length + bridge_width
    if strip_width <= 0:
        strip_width = part_width + 2.0 * edge_margin

    piece_area = part_length * part_width
    strip_area_per_piece = step * strip_width
    utilization = piece_area / strip_area_per_piece if strip_area_per_piece > 0 else 0.0

    return {
        "step": round(step, 2),
        "strip_width": round(strip_width, 2),
        "bridge_width": round(bridge_width, 2),
        "edge_margin": round(edge_margin, 2),
        "utilization": round(utilization, 4),
    }
