"""智能化 API 共享知识库与辅助函数

从原 smart.py 拆分（smart.py 拆分为 smart_knowledge + 4 个子蓝图模块）：
    - smart_knowledge : 内置手册常量、知识库加载、通用辅助函数
    - smart_recommend  : 参数/材料/模具钢推荐类端点
    - smart_project    : 成本测算/交付预测类端点
    - smart_diagnose   : 统计洞察/系统诊断/修复建议类端点
    - smart_mold_knowledge : 修模缺陷知识库类端点

设计原则（沿用原 smart.py）:
    1. 全部 GET 端点对调用方零副作用,POST 仅做读取型建议计算
    2. 历史数据从 HistoryRepoMixin 取,材料从 MaterialRepoMixin 取
    3. 缺失依赖时降级返回静态手册值,不抛 500
    4. 每个端点返回结构化 JSON,前端可直接渲染为卡片/芯片
"""

from __future__ import annotations

import json
import logging

from flask import request

logger = logging.getLogger(__name__)

# ============================================================
# 内置知识库(手册值,作为后端兜底推荐)
# ============================================================

# 按计算类型 → 默认参数推荐(基于冲压设计手册)
HANDBOOK_PARAMS: dict[str, dict] = {
    "punch_force": {
        "thickness": 1.0, "perimeter": 100, "shear_strength": 320,
        "safety_factor": 1.3, "_hint": "推荐取料厚 1.0mm SPCC,抗剪 320MPa,安全系数 1.3"
    },
    "bending_force": {
        "thickness": 1.0, "width": 30, "bend_length": 20, "tensile_strength": 420,
        "die_coefficient": 1.3, "_hint": "推荐 V 弯 R=t,模数系数 1.3"
    },
    "bend_unfold": {
        "thickness": 1.0, "bend_radius": 1.0, "bend_angle": 90, "k_factor": 0.33,
        "_hint": "中性层系数 K=0.33(软钢),R=t 时推荐"
    },
    "die_life": {
        "die_material": "SKD11", "sheet_material": "SPCC", "thickness": 1.0,
        "speed": 30, "hardness": 60, "_hint": "SKD11+SPCC 标准工况,寿命约 30-50 万次"
    },
    "strip_layout": {
        "thickness": 0.8, "strip_width": 32, "pitch": 20, "margin": 1.5,
        "layout_type": "single", "_hint": "单排搭边 1.5t,材料利用率约 65%"
    },
    "springback": {
        "thickness": 0.8, "bend_radius": 1.0, "bend_angle": 90,
        "material": "C5191", "_hint": "磷青铜回弹 2-3°,需补偿"
    }
}

# 材料 → 工况推荐(反向:用户给工况,推荐材料)
MATERIAL_RECOMMEND: dict[str, list[dict]] = {
    "auto_terminal": [
        {"name": "C5191", "category": "铜合金", "reason": "高强度+良好导电,汽车端子首选"},
        {"name": "C2680", "category": "铜合金", "reason": "易成形+成本适中,常规端子"},
        {"name": "SUS301", "category": "不锈钢", "reason": "弹片接触,高弹性"}
    ],
    "connector": [
        {"name": "C2680", "category": "铜合金", "reason": "连接器端子标准选材"},
        {"name": "C5191", "category": "铜合金", "reason": "高插拔寿命要求"},
        {"name": "SUS304", "category": "不锈钢", "reason": "耐腐蚀环境"}
    ],
    "appliance": [
        {"name": "SPCC", "category": "碳钢", "reason": "家电支架通用,成本最低"},
        {"name": "SECC", "category": "镀锌钢", "reason": "需防腐场景"},
        {"name": "SUS304", "category": "不锈钢", "reason": "高端家电外观件"}
    ],
    "precision_part": [
        {"name": "SUS304", "category": "不锈钢", "reason": "精密件高稳定性"},
        {"name": "C5191", "category": "铜合金", "reason": "精密电子端子"},
        {"name": "SK5", "category": "碳钢工具", "reason": "高硬度弹性件"}
    ]
}

# 模具钢 → 适用工况推荐
DIE_STEEL_RECOMMEND: list[dict] = [
    {"name": "SKD11", "category": "冷作钢", "hardness": "60-62", "scene": "通用冲裁,中小批量(<50万次)", "cost": "中", "wear_resistance": "中"},
    {"name": "DC53", "category": "冷作钢(改进)", "hardness": "62-64", "scene": "中大批量,韧性好于 SKD11", "cost": "中高", "wear_resistance": "高"},
    {"name": "D2", "category": "冷作钢(美标)", "hardness": "58-62", "scene": "厚板冲裁,耐磨", "cost": "中", "wear_resistance": "高"},
    {"name": "Cr12MoV", "category": "冷作钢(国标)", "hardness": "58-62", "scene": "国内通用,成本友好", "cost": "低", "wear_resistance": "中"},
    {"name": "ASP23", "category": "粉末高速钢", "hardness": "62-64", "scene": "高精密+大批量", "cost": "高", "wear_resistance": "极高"},
    {"name": "YG15", "category": "硬质合金", "hardness": "≥80", "scene": "超大批量(>500万次),高速冲压", "cost": "极高", "wear_resistance": "极高"}
]


# ============================================================
# 辅助函数
# ============================================================

def get_db():
    """获取数据库(惰性,失败返回 None)"""
    try:
        from backend.database import get_db as _get_db_
        return _get_db_()
    except Exception as e:
        logger.warning(f"[smart] 获取数据库失败: {e}")
        return None


def parse_json_param(name: str, default):
    """从 query/body 解析 JSON 参数,失败返回默认值"""
    raw = request.args.get(name) or (request.get_json(silent=True) or {}).get(name) if request.method == "POST" else request.args.get(name)
    if not raw:
        return default
    if isinstance(raw, (dict, list)):
        return raw
    try:
        return json.loads(raw)
    except Exception:
        return default


def parse_float_param(name: str, default: float, min_val: float, max_val: float) -> tuple[float, str | None]:
    """安全解析 float 查询参数并校验范围

    Returns:
        (value, error_msg) — error_msg 为 None 表示解析成功
    """
    raw = request.args.get(name, default)
    try:
        value = float(raw)
    except (ValueError, TypeError):
        return default, f"参数 {name} 必须是数字"
    if value < min_val:
        return min_val, f"参数 {name} 不能小于 {min_val}"
    if value > max_val:
        return max_val, f"参数 {name} 不能大于 {max_val}"
    return value, None


def similar_score(a: dict, b: dict) -> float:
    """计算两个参数字典的相似度(0-1)"""
    if not a or not b:
        return 0.0
    keys = set(a.keys()) & set(b.keys())
    if not keys:
        return 0.0
    same = 0
    for k in keys:
        try:
            av, bv = float(a[k]), float(b[k])
            # 数值差异在 20% 内视为相似
            if abs(av - bv) / max(abs(av), abs(bv), 1e-9) < 0.2:
                same += 1
        except (ValueError, TypeError):
            if str(a[k]) == str(b[k]):
                same += 1
    return same / len(keys)
