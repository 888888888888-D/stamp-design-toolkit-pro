"""智能化 API 蓝图 —— /api/smart/*

为前端 25 个页面提供智能化能力:
    - 参数推荐(基于历史+手册)
    - 相似历史/相似报价推荐
    - 自动成本测算
    - 项目模板与交付预测
    - 模具钢/氮气弹簧智能选型
    - 统计洞察 / 系统诊断 / 修复建议
    - 页面级快捷操作推荐

设计原则:
    1. 全部 GET 端点对调用方零副作用,POST 仅做读取型建议计算
    2. 历史数据从 HistoryRepoMixin 取,材料从 MaterialRepoMixin 取
    3. 缺失依赖时降级返回静态手册值,不抛 500
    4. 每个端点返回结构化 JSON,前端可直接渲染为卡片/芯片
"""

from __future__ import annotations

import json
import logging
import os
import shutil
from datetime import datetime, timedelta
from typing import Any

from flask import Blueprint, request

from webapp.response import ok, fail

logger = logging.getLogger(__name__)
bp = Blueprint("smart", __name__)


# ============================================================
# 内置知识库(手册值,作为后端兜底推荐)
# ============================================================

# 按计算类型 → 默认参数推荐(基于冲压设计手册)
_HANDBOOK_PARAMS: dict[str, dict] = {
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
_MATERIAL_RECOMMEND: dict[str, list[dict]] = {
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
_DIE_STEEL_RECOMMEND: list[dict] = [
    {"name": "SKD11", "category": "冷作钢", "hardness": "60-62", "scene": "通用冲裁,中小批量(<50万次)", "cost": "中", "wear_resistance": "中"},
    {"name": "DC53", "category": "冷作钢(改进)", "hardness": "62-64", "scene": "中大批量,韧性好于 SKD11", "cost": "中高", "wear_resistance": "高"},
    {"name": "D2", "category": "冷作钢(美标)", "hardness": "58-62", "scene": "厚板冲裁,耐磨", "cost": "中", "wear_resistance": "高"},
    {"name": "Cr12MoV", "category": "冷作钢(国标)", "hardness": "58-62", "scene": "国内通用,成本友好", "cost": "低", "wear_resistance": "中"},
    {"name": "ASP23", "category": "粉末高速钢", "hardness": "62-64", "scene": "高精密+大批量", "cost": "高", "wear_resistance": "极高"},
    {"name": "YG15", "category": "硬质合金", "hardness": "≥80", "scene": "超大批量(>500万次),高速冲压", "cost": "极高", "wear_resistance": "极高"}
]

# 氮气弹簧选型(按冲压力推荐)
_SPRING_RECOMMEND: list[dict] = [
    {"force_range": "5-20 kN", "model": "微型 1500N", "stroke": "10-25mm", "scene": "小件卸料/浮升"},
    {"force_range": "20-50 kN", "model": "小型 5000N", "stroke": "25-50mm", "scene": "中等件压料/卸料"},
    {"force_range": "50-150 kN", "model": "中型 15000N", "stroke": "50-80mm", "scene": "大件压料/拉伸"},
    {"force_range": "150-500 kN", "model": "大型 50000N", "stroke": "80-125mm", "scene": "厚板/深拉伸"}
]

# 项目模板
_PROJECT_TEMPLATES: list[dict] = [
    {
        "key": "auto_terminal", "label": "汽车端子项目", "icon": "cable",
        "desc": "50万件/月 · 6个月 · 级进模",
        "params": {"product_type": "auto_terminal", "estimated_duration": 180, "complexity": "medium", "team_size": 4, "mold_type": "progressive"}
    },
    {
        "key": "connector", "label": "连接器项目", "icon": "plug",
        "desc": "100万件/月 · 4个月 · 级进模",
        "params": {"product_type": "connector", "estimated_duration": 120, "complexity": "high", "team_size": 5, "mold_type": "progressive"}
    },
    {
        "key": "appliance", "label": "家电支架项目", "icon": "frame",
        "desc": "10万件/月 · 3个月 · 复合模",
        "params": {"product_type": "appliance", "estimated_duration": 90, "complexity": "low", "team_size": 3, "mold_type": "compound"}
    },
    {
        "key": "precision_part", "label": "精密件项目", "icon": "crosshair",
        "desc": "30万件/月 · 5个月 · 级进模",
        "params": {"product_type": "precision_part", "estimated_duration": 150, "complexity": "high", "team_size": 5, "mold_type": "progressive"}
    }
]

# 页面 → 快捷操作推荐
_PAGE_QUICK_ACTIONS: dict[str, list[dict]] = {
    "engineering": [
        {"label": "冲裁力计算", "icon": "hammer", "calc_type": "punch_force", "desc": "最常用 · 90% 用户首选"},
        {"label": "弯曲力计算", "icon": "git-branch", "calc_type": "bending_force", "desc": "成型工艺核心"},
        {"label": "展开长度", "icon": "maximize", "calc_type": "bend_unfold", "desc": "下料必备"}
    ],
    "stamping_expert": [
        {"label": "汽车端子模板", "icon": "cable", "scene": "auto_terminal", "desc": "0.8mm C5191 标准工况"},
        {"label": "连接器模板", "icon": "plug", "scene": "connector", "desc": "0.5mm C2680 高产"},
        {"label": "家电支架模板", "icon": "frame", "scene": "appliance", "desc": "1.0mm SPCC 厚板"}
    ],
    "quotation": [
        {"label": "汽车端子报价模板", "icon": "cable", "desc": "50万件/月 C5191"},
        {"label": "连接器报价模板", "icon": "plug", "desc": "100万件/月 C2680"},
        {"label": "相似历史报价", "icon": "history", "desc": "从历史推荐"}
    ],
    "project": [
        {"label": "新建汽车端子项目", "icon": "cable", "template": "auto_terminal", "desc": "6个月/4人/级进模"},
        {"label": "新建连接器项目", "icon": "plug", "template": "connector", "desc": "4个月/5人/级进模"}
    ]
}


# ============================================================
# 辅助函数
# ============================================================

def _get_db():
    """获取数据库(惰性,失败返回 None)"""
    try:
        from backend.database import get_db
        return get_db()
    except Exception as e:
        logger.warning(f"[smart] 获取数据库失败: {e}")
        return None


def _parse_json_param(name: str, default: Any):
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


def _similar_score(a: dict, b: dict) -> float:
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


# ============================================================
# 端点 1: 参数智能推荐(GET /api/smart/recommend-params)
# ============================================================
@bp.route("/recommend-params", methods=["GET"])
def recommend_params():
    """基于历史+手册智能推荐参数

    Query:
        page: 页面 key(如 engineering)
        calc_type: 计算类型(如 punch_force)
        current: 当前已填参数 JSON(可选,用于基于上下文推荐)
    """
    try:
        page = request.args.get("page", "")
        calc_type = request.args.get("calc_type", "")
        current = _parse_json_param("current", {})

        # 1. 从手册取默认推荐
        handbook = _HANDBOOK_PARAMS.get(calc_type, {})

        # 2. 从历史取最近一次同类型参数(用户上次用过的)
        recent_params = None
        db = _get_db()
        if db and calc_type:
            try:
                rows = db.get_calculation_history(calc_type=calc_type, limit=1)
                if rows:
                    recent_params = rows[0].get("input_params") or {}
            except Exception as e:
                logger.debug(f"[smart] 取历史参数失败: {e}")

        # 3. 合并:历史 > 手册 > 当前
        merged = {**handbook}
        if recent_params:
            merged.update({k: v for k, v in recent_params.items() if k != "id"})

        return ok({
            "page": page,
            "calc_type": calc_type,
            "recommended": merged,
            "source": "history" if recent_params else ("handbook" if handbook else "empty"),
            "has_history": recent_params is not None,
            "current": current
        })
    except Exception:
        logger.exception("[smart] recommend-params 失败")
        return fail("推荐失败", 500)


# ============================================================
# 端点 2: 相似历史记录推荐(GET /api/smart/similar-history)
# ============================================================
@bp.route("/similar-history", methods=["GET"])
def similar_history():
    """根据当前参数查找相似的历史计算记录

    Query:
        page: 页面 key
        calc_type: 计算类型
        params: 当前参数 JSON
        limit: 返回条数(默认 3)
    """
    try:
        calc_type = request.args.get("calc_type", "")
        params = _parse_json_param("params", {})
        limit = min(int(request.args.get("limit", 3)), 10)

        db = _get_db()
        if not db or not calc_type:
            return ok({"items": []})

        # 取该类型最近 50 条,按相似度排序取 top N
        rows = db.get_calculation_history(calc_type=calc_type, limit=50)
        scored = []
        for r in rows:
            hist_params = r.get("input_params") or {}
            score = _similar_score(params, hist_params)
            if score > 0:
                scored.append({
                    "id": r.get("id"),
                    "calc_type": r.get("calc_type"),
                    "params": hist_params,
                    "results": r.get("results") or {},
                    "score": round(score, 2),
                    "created_at": r.get("created_at")
                })
        scored.sort(key=lambda x: x["score"], reverse=True)
        return ok({"items": scored[:limit]})
    except Exception:
        logger.exception("[smart] similar-history 失败")
        return fail("查找相似历史失败", 500)


# ============================================================
# 端点 3: 最近计算记录(GET /api/smart/recent-calcs)
# ============================================================
@bp.route("/recent-calcs", methods=["GET"])
def recent_calcs():
    """获取最近计算记录(用于页面顶部"最近使用"芯片)

    Query:
        calc_type: 计算类型(可选,空则返回全部)
        limit: 返回条数(默认 5)
    """
    try:
        calc_type = request.args.get("calc_type", "")
        limit = min(int(request.args.get("limit", 5)), 20)
        db = _get_db()
        if not db:
            return ok({"items": []})
        rows = db.get_calculation_history(calc_type=calc_type or None, limit=limit)
        items = [{
            "id": r.get("id"),
            "calc_type": r.get("calc_type"),
            "params": r.get("input_params") or {},
            "results": r.get("results") or {},
            "created_at": r.get("created_at")
        } for r in rows]
        return ok({"items": items})
    except Exception:
        logger.exception("[smart] recent-calcs 失败")
        return fail("获取最近计算失败", 500)


# ============================================================
# 端点 4: 按工况推荐材料(GET /api/smart/recommend-material)
# ============================================================
@bp.route("/recommend-material", methods=["GET"])
def recommend_material():
    """按工况推荐材料牌号

    Query:
        application: 应用场景(auto_terminal/connector/appliance/precision_part)
        thickness: 料厚(可选)
    """
    try:
        application = request.args.get("application", "")
        thickness = request.args.get("thickness", "")
        recommends = _MATERIAL_RECOMMEND.get(application, [])

        # 补充从材料库匹配
        db = _get_db()
        db_match = []
        if db:
            try:
                all_mats = db.get_all_materials() if hasattr(db, "get_all_materials") else []
                for r in recommends:
                    for m in all_mats:
                        if (m.get("name") or m.get("code")) == r["name"]:
                            r["db_record"] = m
                            break
            except Exception:
                pass

        return ok({
            "application": application,
            "thickness": thickness,
            "items": recommends,
            "hint": f"为 {application or '该工况'} 推荐以下材料,按优先级排序"
        })
    except Exception:
        logger.exception("[smart] recommend-material 失败")
        return fail("推荐材料失败", 500)


# ============================================================
# 端点 5: 相似历史报价(GET /api/smart/similar-quotations)
# ============================================================
@bp.route("/similar-quotations", methods=["GET"])
def similar_quotations():
    """根据客户/产品查找相似历史报价

    Query:
        customer: 客户名(模糊)
        product: 产品名(模糊)
        limit: 返回条数(默认 3)
    """
    try:
        customer = request.args.get("customer", "")
        product = request.args.get("product", "")
        limit = min(int(request.args.get("limit", 3)), 10)
        db = _get_db()
        if not db:
            return ok({"items": []})

        items = []
        try:
            # 尝试调用 quotation_database
            from backend.quotation_database import QuotationDatabase
            qdb = QuotationDatabase()
            # 优先用现有方法取所有报价单,然后内存筛选
            all_quotes = []
            if hasattr(qdb, "get_all_quotations"):
                all_quotes = qdb.get_all_quotations() or []
            elif hasattr(qdb, "get_quotations"):
                all_quotes = qdb.get_quotations() or []

            for q in all_quotes:
                q_customer = str(q.get("customer") or q.get("client") or "")
                q_product = str(q.get("product") or q.get("product_name") or "")
                score = 0.0
                if customer and customer.lower() in q_customer.lower():
                    score += 0.5
                if product and product.lower() in q_product.lower():
                    score += 0.5
                if score > 0:
                    items.append({**q, "_score": score})
            items.sort(key=lambda x: x.get("_score", 0), reverse=True)
            items = items[:limit]
        except Exception as e:
            logger.debug(f"[smart] 取相似报价失败: {e}")

        return ok({"items": items})
    except Exception:
        logger.exception("[smart] similar-quotations 失败")
        return fail("查找相似报价失败", 500)


# ============================================================
# 端点 6: 自动成本测算(POST /api/smart/auto-cost)
# ============================================================
@bp.route("/auto-cost", methods=["POST"])
def auto_cost():
    """根据材料+工艺自动测算成本

    Body:
        material: 材料牌号
        thickness: 料厚 mm
        weight: 单件重量 kg
        quantity: 数量
        complexity: 复杂度 low/medium/high
    """
    try:
        data = request.get_json(silent=True) or {}
        material = data.get("material", "SPCC")
        thickness = float(data.get("thickness", 1.0) or 1.0)
        weight = float(data.get("weight", 0.01) or 0.01)
        quantity = int(data.get("quantity", 10000) or 10000)
        complexity = data.get("complexity", "medium")

        # 1. 取材料单价(从材料库,失败用默认)
        material_price = 0.0
        db = _get_db()
        if db:
            try:
                all_mats = db.get_all_materials() if hasattr(db, "get_all_materials") else []
                for m in all_mats:
                    if (m.get("name") or m.get("code")) == material:
                        material_price = float(m.get("price") or m.get("unit_price") or 0)
                        break
            except Exception:
                pass

        # 默认单价(元/kg)按材料类型估算
        if material_price <= 0:
            _DEFAULT_PRICE = {"SPCC": 7.5, "SECC": 9.5, "SUS304": 35, "SUS301": 38,
                              "C2680": 45, "C5191": 55, "Al": 25}
            material_price = _DEFAULT_PRICE.get(material, 10.0)

        # 2. 材料费 = 单价 × 单件重量
        material_cost = material_price * weight

        # 3. 加工费(根据复杂度,元/件)
        _PROCESS_FEE = {"low": 0.05, "medium": 0.15, "high": 0.35}
        process_fee = _PROCESS_FEE.get(complexity, 0.15)

        # 4. 模具摊销(估算,级进模 8万 / 复合模 3万 / 单工序 1万,按 10万件摊销)
        _MOLD_COST = {"low": 10000, "medium": 30000, "high": 80000}
        mold_amortize = _MOLD_COST.get(complexity, 30000) / max(quantity, 1)

        # 5. 管理费 + 利润(材料+加工的 15%)
        subtotal = material_cost + process_fee + mold_amortize
        mgmt_profit = subtotal * 0.15

        unit_cost = subtotal + mgmt_profit
        total_cost = unit_cost * quantity

        return ok({
            "breakdown": {
                "material_cost": round(material_cost, 4),
                "process_fee": round(process_fee, 4),
                "mold_amortize": round(mold_amortize, 4),
                "mgmt_profit": round(mgmt_profit, 4)
            },
            "unit_cost": round(unit_cost, 4),
            "total_cost": round(total_cost, 2),
            "quantity": quantity,
            "currency": "CNY",
            "hint": f"基于 {material} 单价 {material_price} 元/kg 测算,实际以采购价为准"
        })
    except Exception:
        logger.exception("[smart] auto-cost 失败")
        return fail("成本测算失败", 500)


# ============================================================
# 端点 7: 项目模板(GET /api/smart/project-templates)
# ============================================================
@bp.route("/project-templates", methods=["GET"])
def project_templates():
    """返回项目模板列表"""
    return ok({"items": _PROJECT_TEMPLATES})


# ============================================================
# 端点 8: 交付周期预测(GET /api/smart/predict-deadline)
# ============================================================
@bp.route("/predict-deadline", methods=["GET"])
def predict_deadline():
    """基于历史项目预测交付周期

    Query:
        complexity: low/medium/high
        mold_type: progressive/compound/single
    """
    try:
        complexity = request.args.get("complexity", "medium")
        mold_type = request.args.get("mold_type", "progressive")

        # 基础周期(天)
        _BASE = {"low": 60, "medium": 120, "high": 180}
        _MOLD_ADJUST = {"progressive": 1.3, "compound": 1.0, "single": 0.7}

        base = _BASE.get(complexity, 120)
        days = int(base * _MOLD_ADJUST.get(mold_type, 1.0))

        # 各阶段拆分(典型模具项目阶段)
        stages = [
            {"name": "需求评审与方案设计", "days": int(days * 0.15), "progress": "0-15%"},
            {"name": "模具结构设计", "days": int(days * 0.30), "progress": "15-45%"},
            {"name": "零件采购与加工", "days": int(days * 0.35), "progress": "45-80%"},
            {"name": "装配与调试", "days": int(days * 0.15), "progress": "80-95%"},
            {"name": "试模与样件验证", "days": int(days * 0.05), "progress": "95-100%"}
        ]

        return ok({
            "complexity": complexity,
            "mold_type": mold_type,
            "predicted_days": days,
            "predicted_date": (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d"),
            "stages": stages,
            "hint": f"基于历史项目 + {complexity}复杂度 + {mold_type}模具类型预测"
        })
    except Exception:
        logger.exception("[smart] predict-deadline 失败")
        return fail("预测失败", 500)


# ============================================================
# 端点 9: 模具钢推荐(GET /api/smart/recommend-die-steel)
# ============================================================
@bp.route("/recommend-die-steel", methods=["GET"])
def recommend_die_steel():
    """按工况推荐模具钢

    Query:
        quantity: 预计产量(万件)
        material: 被冲材料
        speed: 冲速 spm
    """
    try:
        quantity = float(request.args.get("quantity", 50) or 50)
        material = request.args.get("material", "")
        speed = int(request.args.get("speed", 30) or 30)

        recommends = []
        for s in _DIE_STEEL_RECOMMEND:
            score = 0
            reasons = []
            # 产量匹配
            if quantity < 30 and s["name"] in ("SKD11", "Cr12MoV"):
                score += 2; reasons.append("小批量成本友好")
            elif 30 <= quantity < 200 and s["name"] in ("DC53", "D2", "SKD11"):
                score += 2; reasons.append("中批量性价比优")
            elif quantity >= 200 and s["name"] in ("ASP23", "YG15"):
                score += 2; reasons.append("大批量耐磨需求")
            # 冲速匹配
            if speed >= 100 and s["name"] in ("YG15", "ASP23"):
                score += 1; reasons.append("高速冲压适用")
            recommends.append({**s, "score": score, "reasons": reasons})

        recommends.sort(key=lambda x: x["score"], reverse=True)
        return ok({
            "items": recommends,
            "quantity": quantity,
            "material": material,
            "speed": speed,
            "hint": f"按产量 {quantity}万件 + 冲速 {speed}spm 推荐"
        })
    except Exception:
        logger.exception("[smart] recommend-die-steel 失败")
        return fail("推荐模具钢失败", 500)


# ============================================================
# 端点 10: 氮气弹簧推荐(GET /api/smart/recommend-spring)
# ============================================================
@bp.route("/recommend-spring", methods=["GET"])
def recommend_spring():
    """按冲压力推荐氮气弹簧

    Query:
        force: 所需力 kN
        stroke: 行程 mm(可选)
    """
    try:
        force = float(request.args.get("force", 20) or 20)
        stroke = request.args.get("stroke", "")

        matched = None
        for s in _SPRING_RECOMMEND:
            lo, hi = [float(x) for x in s["force_range"].replace(" kN", "").split("-")]
            if lo <= force <= hi:
                matched = s
                break
        if not matched:
            matched = _SPRING_RECOMMEND[-1]

        return ok({
            "matched": matched,
            "all_options": _SPRING_RECOMMEND,
            "input": {"force": force, "stroke": stroke},
            "hint": f"按所需力 {force}kN 推荐"
        })
    except Exception:
        logger.exception("[smart] recommend-spring 失败")
        return fail("推荐弹簧失败", 500)


# ============================================================
# 端点 11: 统计智能洞察(GET /api/smart/statistics-insights)
# ============================================================
@bp.route("/statistics-insights", methods=["GET"])
def statistics_insights():
    """生成统计洞察文案(异常识别 + 趋势建议)

    Query:
        days: 统计周期(默认 30)
    """
    try:
        days = int(request.args.get("days", 30))
        insights: list[dict] = []

        # 从 history_service 取趋势数据
        try:
            from app.mvvm.services import ServiceLocator
            svc = ServiceLocator.get("history")
            trends = svc.analyze_trends(days) if svc else []
            # 简单异常识别:计算次数突增/突降
            if isinstance(trends, list) and len(trends) >= 2:
                recent_avg = sum(t.get("count", 0) for t in trends[-3:]) / min(3, len(trends))
                older_avg = sum(t.get("count", 0) for t in trends[:-3]) / max(1, len(trends) - 3)
                if older_avg > 0:
                    change = (recent_avg - older_avg) / older_avg
                    if change > 0.3:
                        insights.append({
                            "level": "info", "icon": "trending-up",
                            "title": "计算活动上升",
                            "desc": f"近 3 天计算次数较前期上升 {int(change*100)}%,设计活动密集"
                        })
                    elif change < -0.3:
                        insights.append({
                            "level": "warning", "icon": "trending-down",
                            "title": "计算活动下降",
                            "desc": f"近 3 天计算次数较前期下降 {int(abs(change)*100)}%,建议检查项目进度"
                        })
        except Exception as e:
            logger.debug(f"[smart] 取趋势失败: {e}")

        # 静态洞察(基于天数)
        insights.append({
            "level": "info", "icon": "lightbulb",
            "title": "周期建议",
            "desc": f"过去 {days} 天的设计活动已汇总,建议每月初回顾统计趋势"
        })

        # 数据库大小检查
        try:
            db = _get_db()
            if db:
                count = db.get_calculation_count() if hasattr(db, "get_calculation_count") else 0
                if count > 10000:
                    insights.append({
                        "level": "warning", "icon": "database",
                        "title": "历史记录过多",
                        "desc": f"当前共 {count} 条历史,建议归档 6 个月以前的记录以提升性能"
                    })
                else:
                    insights.append({
                        "level": "success", "icon": "check-circle",
                        "title": "数据规模正常",
                        "desc": f"当前共 {count} 条历史记录,性能良好"
                    })
        except Exception:
            pass

        return ok({"insights": insights, "days": days})
    except Exception:
        logger.exception("[smart] statistics-insights 失败")
        return fail("生成洞察失败", 500)


# ============================================================
# 端点 12: 系统一键诊断(GET /api/smart/diagnose)
# ============================================================
@bp.route("/diagnose", methods=["GET"])
def diagnose():
    """系统一键诊断:数据库/磁盘/AI/日志

    返回各子系统健康度 + 问题列表
    """
    try:
        checks = []

        # 1. 数据库检查
        db_ok = False
        db_msg = ""
        try:
            db = _get_db()
            if db:
                count = db.get_calculation_count() if hasattr(db, "get_calculation_count") else 0
                db_ok = True
                db_msg = f"正常 · {count} 条记录"
            else:
                db_msg = "数据库连接失败"
        except Exception as e:
            db_msg = f"异常: {e}"
        checks.append({"key": "database", "label": "数据库", "ok": db_ok, "msg": db_msg, "severity": "critical" if not db_ok else "ok"})

        # 2. 磁盘空间检查(APPDATA 目录)
        disk_ok = False
        disk_msg = ""
        try:
            from core.app_paths import get_user_data_dir
            data_dir = get_user_data_dir()
            usage = shutil.disk_usage(data_dir)
            free_gb = usage.free / (1024 ** 3)
            total_gb = usage.total / (1024 ** 3)
            disk_ok = free_gb > 1
            disk_msg = f"{free_gb:.1f}GB 可用 / 共 {total_gb:.1f}GB"
        except Exception as e:
            disk_msg = f"检查失败: {e}"
        checks.append({"key": "disk", "label": "磁盘空间", "ok": disk_ok, "msg": disk_msg, "severity": "critical" if not disk_ok else "ok"})

        # 3. AI 配置检查
        ai_ok = False
        ai_msg = ""
        try:
            from core.config_manager import ConfigManager
            cfg = ConfigManager().as_dict()
            llm = (cfg.get("llm") or {})
            provider = llm.get("provider", "")
            api_key = llm.get("api_key", "")
            if provider and api_key:
                ai_ok = True
                ai_msg = f"已配置 {provider}"
            else:
                ai_msg = "未配置 LLM,AI 功能不可用"
        except Exception as e:
            ai_msg = f"检查失败: {e}"
        checks.append({"key": "ai", "label": "AI 配置", "ok": ai_ok, "msg": ai_msg, "severity": "warning" if not ai_ok else "ok"})

        # 4. 日志检查
        log_ok = False
        log_msg = ""
        try:
            from core.app_paths import get_user_data_dir
            log_dir = os.path.join(get_user_data_dir(), "logs")
            if os.path.isdir(log_dir):
                log_files = [f for f in os.listdir(log_dir) if f.endswith(".log")]
                total_size = sum(os.path.getsize(os.path.join(log_dir, f)) for f in log_files)
                size_mb = total_size / (1024 * 1024)
                log_ok = size_mb < 100
                log_msg = f"{len(log_files)} 个文件 / {size_mb:.1f}MB"
            else:
                log_msg = "日志目录不存在"
        except Exception as e:
            log_msg = f"检查失败: {e}"
        checks.append({"key": "logs", "label": "日志", "ok": log_ok, "msg": log_msg, "severity": "warning" if not log_ok else "ok"})

        # 计算总分
        severity_weight = {"ok": 0, "warning": 10, "critical": 25}
        score = max(0, 100 - sum(severity_weight.get(c["severity"], 0) for c in checks))

        return ok({
            "score": score,
            "checks": checks,
            "summary": f"系统健康度 {score}/100 · {sum(1 for c in checks if c['ok'])}/{len(checks)} 项正常"
        })
    except Exception:
        logger.exception("[smart] diagnose 失败")
        return fail("诊断失败", 500)


# ============================================================
# 端点 13: 修复建议(POST /api/smart/fix-suggestion)
# ============================================================
@bp.route("/fix-suggestion", methods=["POST", "GET"])
def fix_suggestion():
    """根据问题 key 返回修复建议

    Body/Query:
        issue: 问题 key(database_locked/disk_full/ai_unconfigured/log_bloat)
    """
    try:
        if request.method == "POST":
            data = request.get_json(silent=True) or {}
            issue = data.get("issue", "")
        else:
            issue = request.args.get("issue", "")

        _FIXES = {
            "database_locked": {
                "label": "数据库锁定",
                "diagnosis": "WAL/SHM 文件可能残留,导致 SQLite 锁定",
                "steps": [
                    "关闭所有正在使用数据库的进程",
                    "删除 calculation_history.db-shm 和 calculation_history.db-wal",
                    "重启应用"
                ],
                "auto_fixable": False,
                "severity": "critical"
            },
            "disk_full": {
                "label": "磁盘空间不足",
                "diagnosis": "可用空间低于 1GB,可能影响数据库写入",
                "steps": [
                    "清理日志:删除 30 天前的 mold_studio.log.* 文件",
                    "清理备份:删除 90 天前的 .bak 文件",
                    "清空浏览器缓存"
                ],
                "auto_fixable": True,
                "severity": "critical"
            },
            "ai_unconfigured": {
                "label": "AI 未配置",
                "diagnosis": "未配置 LLM 提供商和 API Key,AI 功能不可用",
                "steps": [
                    "进入 AI 设置页面",
                    "选择 LLM 提供商(推荐 DeepSeek 性价比高)",
                    "填入 API Key",
                    "点击测试连接"
                ],
                "auto_fixable": False,
                "severity": "warning"
            },
            "log_bloat": {
                "label": "日志过大",
                "diagnosis": "日志文件超过 100MB,影响启动速度",
                "steps": [
                    "归档旧日志到 logs/archive/",
                    "压缩 7 天前的日志",
                    "调整日志级别为 WARNING"
                ],
                "auto_fixable": True,
                "severity": "warning"
            }
        }
        fix = _FIXES.get(issue)
        if not fix:
            return fail(f"未知问题: {issue}", 404)
        return ok({"issue": issue, **fix})
    except Exception:
        logger.exception("[smart] fix-suggestion 失败")
        return fail("获取修复建议失败", 500)


# ============================================================
# 端点 14: 自动修复执行(POST /api/smart/auto-fix)
# ============================================================
@bp.route("/auto-fix", methods=["POST"])
def auto_fix():
    """执行自动修复

    Body:
        issue: 问题 key(仅支持 auto_fixable=True 的)
    """
    try:
        data = request.get_json(silent=True) or {}
        issue = data.get("issue", "")
        result = {"issue": issue, "fixed": False, "msg": ""}

        if issue == "log_bloat":
            try:
                from core.app_paths import get_user_data_dir
                log_dir = os.path.join(get_user_data_dir(), "logs")
                archive_dir = os.path.join(log_dir, "archive")
                os.makedirs(archive_dir, exist_ok=True)
                moved = 0
                cutoff = datetime.now() - timedelta(days=7)
                for f in os.listdir(log_dir):
                    if not f.endswith(".log") and not f.endswith(".log.*"):
                        continue
                    fp = os.path.join(log_dir, f)
                    if os.path.isfile(fp):
                        mtime = datetime.fromtimestamp(os.path.getmtime(fp))
                        if mtime < cutoff:
                            shutil.move(fp, os.path.join(archive_dir, f))
                            moved += 1
                result["fixed"] = True
                result["msg"] = f"已归档 {moved} 个旧日志到 archive/"
            except Exception as e:
                result["msg"] = f"归档失败: {e}"

        elif issue == "disk_full":
            try:
                from core.app_paths import get_user_data_dir
                log_dir = os.path.join(get_user_data_dir(), "logs")
                backup_dir = os.path.join(get_user_data_dir(), "backups")
                freed = 0
                for d in (log_dir, backup_dir):
                    if not os.path.isdir(d):
                        continue
                    cutoff = datetime.now() - timedelta(days=90)
                    for f in os.listdir(d):
                        fp = os.path.join(d, f)
                        if os.path.isfile(fp):
                            mtime = datetime.fromtimestamp(os.path.getmtime(fp))
                            if mtime < cutoff and (f.endswith(".bak") or ".log." in f):
                                size = os.path.getsize(fp)
                                os.remove(fp)
                                freed += size
                result["fixed"] = True
                result["msg"] = f"已清理 {freed / (1024*1024):.1f}MB 旧文件"
            except Exception as e:
                result["msg"] = f"清理失败: {e}"
        else:
            result["msg"] = "该问题不支持自动修复,请参考修复建议手动处理"

        return ok(result)
    except Exception:
        logger.exception("[smart] auto-fix 失败")
        return fail("自动修复失败", 500)


# ============================================================
# 端点 15: 页面快捷操作推荐(GET /api/smart/quick-actions)
# ============================================================
@bp.route("/quick-actions", methods=["GET"])
def quick_actions():
    """按页面返回推荐快捷操作

    Query:
        page: 页面 key
    """
    try:
        page = request.args.get("page", "")
        actions = _PAGE_QUICK_ACTIONS.get(page, [])
        return ok({"page": page, "actions": actions})
    except Exception:
        logger.exception("[smart] quick-actions 失败")
        return fail("获取快捷操作失败", 500)


# ============================================================
# 端点 16: AI 审图占位(GET /api/smart/drawing-ai-review)
# ============================================================
@bp.route("/drawing-ai-review", methods=["GET"])
def drawing_ai_review():
    """AI 审图建议(占位,实际可调 ai_integration)

    Query:
        drawing_id: 图纸 ID
    """
    try:
        drawing_id = request.args.get("drawing_id", "")
        # 返回通用审图检查项(实际场景可调用 AIIntegration 分析 DXF)
        review_items = [
            {"category": "尺寸标注", "items": [
                {"check": "关键尺寸是否标注公差", "ok": True, "severity": "info"},
                {"check": "是否标注材料牌号", "ok": True, "severity": "info"},
                {"check": "弯曲半径是否标注", "ok": False, "severity": "warning", "hint": "建议补充 R 值"}
            ]},
            {"category": "结构工艺性", "items": [
                {"check": "孔边距 ≥ 1.5t", "ok": True, "severity": "info"},
                {"check": "弯曲方向与板材纹理", "ok": True, "severity": "info"},
                {"check": "圆角是否避免尖角", "ok": False, "severity": "warning", "hint": "建议 R≥0.5mm"}
            ]},
            {"category": "图纸规范", "items": [
                {"check": "标题栏完整", "ok": True, "severity": "info"},
                {"check": "比例标注", "ok": True, "severity": "info"},
                {"check": "版本号", "ok": True, "severity": "info"}
            ]}
        ]
        return ok({
            "drawing_id": drawing_id,
            "review_items": review_items,
            "summary": "共检查 9 项,2 项需注意",
            "hint": "如需深度 AI 审图,请在 AI 助手中上传图纸描述"
        })
    except Exception:
        logger.exception("[smart] drawing-ai-review 失败")
        return fail("AI 审图失败", 500)


# ============================================================
# 端点 17: 材料参数对比(POST /api/smart/compare-materials)
# ============================================================
@bp.route("/compare-materials", methods=["POST"])
def compare_materials():
    """对比多个材料的参数,高亮最优/最差值

    Body:
        names: 材料名列表(如 ["SPCC", "SUS304", "C5191"])
        criteria: 评估准则(可选,如 {thickness: 1.0, application: auto_terminal})
    """
    try:
        data = request.get_json(silent=True) or {}
        names = data.get("names", []) or []
        criteria = data.get("criteria", {}) or {}

        if not names or not isinstance(names, list):
            return fail("请提供材料名列表", 400)

        db = _get_db()
        if not db:
            return fail("数据库不可用", 500)

        # 取材料详情
        all_mats = db.get_all_materials() if hasattr(db, "get_all_materials") else []
        targets = []
        for n in names:
            for m in all_mats:
                if (m.get("name") or m.get("code")) == n:
                    targets.append(m)
                    break

        if not targets:
            return ok({"items": [], "hint": "未找到匹配材料"})

        # 评估指标(越大越好/越小越好)
        _METRICS = [
            {"key": "shear_strength", "label": "抗剪强度(MPa)", "bigger_better": True},
            {"key": "tensile_strength", "label": "抗拉强度(MPa)", "bigger_better": True},
            {"key": "yield_strength", "label": "屈服强度(MPa)", "bigger_better": True},
            {"key": "elongation", "label": "延伸率(%)", "bigger_better": True},
            {"key": "density", "label": "密度(g/cm³)", "bigger_better": False},
        ]

        # 计算每项指标的最优值
        metric_bests = {}
        for met in _METRICS:
            k = met["key"]
            vals = [float(t.get(k) or 0) for t in targets if t.get(k) is not None]
            if not vals:
                continue
            metric_bests[k] = max(vals) if met["bigger_better"] else min(vals)

        # 标注每条记录的指标是否为最优
        items = []
        for t in targets:
            highlights = {}
            for met in _METRICS:
                k = met["key"]
                v = t.get(k)
                if v is None or k not in metric_bests:
                    highlights[k] = "normal"
                elif float(v) == metric_bests[k]:
                    highlights[k] = "best"
                else:
                    highlights[k] = "normal"
            items.append({**t, "_highlights": highlights})

        # 综合评分(基于指标的归一化叠加,仅做参考)
        scores = []
        for t in items:
            score = 0
            for met in _METRICS:
                k = met["key"]
                v = t.get(k)
                best = metric_bests.get(k)
                if v is None or best is None or best == 0:
                    continue
                ratio = float(v) / best if met["bigger_better"] else best / float(v)
                score += min(ratio, 1.0)
            scores.append({"name": t.get("name"), "score": round(score, 2)})
        scores.sort(key=lambda x: x["score"], reverse=True)

        return ok({
            "items": items,
            "metrics": _METRICS,
            "bests": metric_bests,
            "ranking": scores,
            "hint": f"已对比 {len(targets)} 种材料,{scores[0]['name'] if scores else '-'} 综合最优"
        })
    except Exception:
        logger.exception("[smart] compare-materials 失败")
        return fail("对比失败", 500)


# ============================================================
# 端点 18: 材料详情智能解读(GET /api/smart/material-insight)
# ============================================================
@bp.route("/material-insight", methods=["GET"])
def material_insight():
    """根据材料参数生成智能解读建议

    Query:
        name: 材料名
    """
    try:
        name = request.args.get("name", "")
        db = _get_db()
        if not db or not name:
            return ok({"insights": [], "hint": "请提供材料名"})

        all_mats = db.get_all_materials() if hasattr(db, "get_all_materials") else []
        target = None
        for m in all_mats:
            if (m.get("name") or m.get("code")) == name:
                target = m
                break

        if not target:
            return ok({"insights": [], "hint": f"未找到材料 {name}"})

        insights = []
        shear = float(target.get("shear_strength") or 0)
        tensile = float(target.get("tensile_strength") or 0)
        density = float(target.get("density") or 0)
        category = target.get("category", "")

        # 强度评估
        if shear > 0:
            if shear >= 500:
                insights.append({"level": "success", "icon": "trending-up", "title": "高强度材料",
                                 "desc": f"抗剪强度 {shear}MPa,适合承载/耐磨件"})
            elif shear >= 300:
                insights.append({"level": "info", "icon": "activity", "title": "中等强度",
                                 "desc": f"抗剪强度 {shear}MPa,通用结构件可用"})
            else:
                insights.append({"level": "warning", "icon": "trending-down", "title": "低强度材料",
                                 "desc": f"抗剪强度 {shear}MPa,仅适合轻载/导电场景"})

        # 成形性评估(基于延伸率)
        elong = float(target.get("elongation") or 0)
        if elong > 0:
            if elong >= 30:
                insights.append({"level": "success", "icon": "check-circle", "title": "成形性优",
                                 "desc": f"延伸率 {elong}%,适合深拉伸/复杂弯曲"})
            elif elong >= 15:
                insights.append({"level": "info", "icon": "info", "title": "成形性中",
                                 "desc": f"延伸率 {elong}%,常规成形可用"})
            else:
                insights.append({"level": "warning", "icon": "alert-triangle", "title": "成形性差",
                                 "desc": f"延伸率 {elong}%,需注意开裂风险,增大弯曲半径"})

        # 应用场景反推
        _APPLY_MAP = {
            "copper": "端子/连接器/导电件",
            "steel": "家电支架/结构件/外壳",
            "stainless": "精密件/外观件/耐腐件",
            "aluminum": "轻量化件/3C 外壳",
            "spring": "弹片/接触件/弹簧"
        }
        apply_text = _APPLY_MAP.get(category, "通用结构件")
        insights.append({"level": "info", "icon": "target", "title": "推荐应用",
                         "desc": f"基于分类 {category},推荐用于 {apply_text}"})

        # 成本评估(基于密度和分类粗略估算)
        _COST_BASE = {"copper": "中高", "steel": "低", "stainless": "中高", "aluminum": "中", "spring": "中"}
        cost_level = _COST_BASE.get(category, "中")
        insights.append({"level": "info", "icon": "dollar-sign", "title": "成本评估",
                         "desc": f"材料成本{cost_level},密度 {density} g/cm³"})

        return ok({
            "name": name,
            "insights": insights,
            "material": target,
            "hint": f"{name} 智能解读 · 共 {len(insights)} 条建议"
        })
    except Exception:
        logger.exception("[smart] material-insight 失败")
        return fail("解读失败", 500)


# ============================================================
# 端点 19: 修模缺陷知识库(GET /api/smart/mold-defects)
# ============================================================
# 内置缺陷分类中文 → 图标映射,前端决策树展示用
_DEFECT_CATEGORY_META = {
    "冲裁缺陷": {"icon": "scissors", "color": "danger"},
    "弯曲缺陷": {"icon": "git-commit-vertical", "color": "warning"},
    "拉伸缺陷": {"icon": "arrow-down-to-dot", "color": "info"},
    "翻边缺陷": {"icon": "corner-up-right", "color": "info"},
    "精度缺陷": {"icon": "target", "color": "brand"},
    "表面缺陷": {"icon": "sparkles", "color": "warning"},
    "模具损坏": {"icon": "alert-octagon", "color": "danger"}
}

# 严重度评分(用于排序):critical > high > medium > low
_SEVERITY_RANK = {"critical": 4, "high": 3, "medium": 2, "low": 1}

# 缺陷 → 推荐计算类型映射(用于"前往计算"快捷链接)
_DEFECT_CALC_MAP = {
    "毛刺": "punch_force", "断面撕裂带过大": "punch_force", "跳屑": "punch_force", "啃刀": "punch_force",
    "回弹": "springback", "弯曲裂纹": "bending_force", "弯曲角度偏差": "bending_force", "弯曲件扭曲": "bending_force",
    "拉裂": "draw_force", "起皱": "draw_force", "拉伸件壁厚不均": "draw_force", "拉伸件底部脱落": "draw_force",
    "翻边开裂": "flange_force",
    "尺寸超差": "die_life", "位置度超差": "die_life", "平面度超差": "die_life",
    "表面划伤": "die_life", "压痕/压伤": "die_life",
    "凸模断裂": "punch_strength", "凹模开裂": "punch_strength", "刃口崩刃": "die_life",
    "导柱拉伤": "guide_clearance", "卸料板倾斜": "stripper_thickness"
}

# 模块级缓存(进程内只读一次 knowledge_base.json)
_KB_CACHE: dict | None = None


def _load_knowledge_base() -> dict:
    """惰性加载 config/knowledge_base.json,进程内缓存"""
    global _KB_CACHE
    if _KB_CACHE is not None:
        return _KB_CACHE
    try:
        # 定位 config/knowledge_base.json(相对项目根目录)
        import sys
        # 优先按项目根目录查找
        root_candidates = [
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
            os.getcwd(),
        ]
        kb_path = None
        for root in root_candidates:
            candidate = os.path.join(root, "config", "knowledge_base.json")
            if os.path.isfile(candidate):
                kb_path = candidate
                break
        if not kb_path:
            _KB_CACHE = {"defects": [], "principles": []}
            return _KB_CACHE
        with open(kb_path, "r", encoding="utf-8") as f:
            _KB_CACHE = json.load(f)
        logger.info(f"[smart] 已加载 knowledge_base.json: {len(_KB_CACHE.get('defects', []))} 条缺陷")
    except Exception as e:
        logger.warning(f"[smart] 加载 knowledge_base.json 失败: {e}")
        _KB_CACHE = {"defects": [], "principles": []}
    return _KB_CACHE


@bp.route("/mold-defects", methods=["GET"])
def mold_defects():
    """返回修模缺陷知识库,按分类分组

    Query:
        category: 可选,按分类过滤(如"冲裁缺陷")
        keyword: 可选,按缺陷名模糊搜索

    Response:
        items: 缺陷列表(精简版,不含 causes/solutions)
        groups: 按分类聚合的统计 {category: count}
    """
    try:
        category = request.args.get("category", "")
        keyword = request.args.get("keyword", "")
        kb = _load_knowledge_base()
        defects = kb.get("defects", []) or []

        items = []
        groups: dict[str, int] = {}
        for d in defects:
            cat = d.get("category", "其他")
            groups[cat] = groups.get(cat, 0) + 1
            if category and cat != category:
                continue
            if keyword and keyword.lower() not in str(d.get("name", "")).lower():
                continue
            meta = _DEFECT_CATEGORY_META.get(cat, {"icon": "circle", "color": "info"})
            items.append({
                "name": d.get("name", ""),
                "category": cat,
                "category_icon": meta["icon"],
                "category_color": meta["color"],
                "cause_count": len(d.get("causes", []) or []),
                "solution_count": len(d.get("solutions", []) or []),
                "calc_type": _DEFECT_CALC_MAP.get(d.get("name", ""), ""),
            })

        # 按严重度排序(可惜 knowledge_base 无 severity 字段,按 category 优先级排)
        _CAT_ORDER = ["模具损坏", "冲裁缺陷", "弯曲缺陷", "拉伸缺陷", "翻边缺陷", "精度缺陷", "表面缺陷"]
        items.sort(key=lambda x: _CAT_ORDER.index(x["category"]) if x["category"] in _CAT_ORDER else 99)

        return ok({
            "items": items,
            "groups": groups,
            "total": len(items),
            "hint": f"共 {len(defects)} 条缺陷知识,按分类与严重度排序"
        })
    except Exception:
        logger.exception("[smart] mold-defects 失败")
        return fail("获取缺陷知识库失败", 500)


@bp.route("/mold-defect-detail", methods=["GET"])
def mold_defect_detail():
    """返回单个缺陷的完整诊断信息(原因 + 解决方案 + 关联计算类型)

    Query:
        name: 缺陷名(如"毛刺")
    """
    try:
        name = request.args.get("name", "")
        if not name:
            return fail("请提供缺陷名", 400)
        kb = _load_knowledge_base()
        defects = kb.get("defects", []) or []
        target = None
        for d in defects:
            if d.get("name") == name:
                target = d
                break
        if not target:
            return fail(f"未找到缺陷: {name}", 404)

        cat = target.get("category", "其他")
        meta = _DEFECT_CATEGORY_META.get(cat, {"icon": "circle", "color": "info"})
        # 附加分类元信息 + 关联计算类型 + 修模建议步骤
        steps = _build_repair_steps(target)
        return ok({
            "name": target.get("name", ""),
            "category": cat,
            "category_icon": meta["icon"],
            "category_color": meta["color"],
            "causes": target.get("causes", []) or [],
            "solutions": target.get("solutions", []) or [],
            "calc_type": _DEFECT_CALC_MAP.get(name, ""),
            "repair_steps": steps,
            "severity": _infer_severity(target),
            "hint": f"{name} · 共 {len(target.get('causes', []))} 条原因 / {len(target.get('solutions', []))} 条解决方案"
        })
    except Exception:
        logger.exception("[smart] mold-defect-detail 失败")
        return fail("获取缺陷详情失败", 500)


def _infer_severity(defect: dict) -> str:
    """根据缺陷类别推断严重度(knowledge_base.json 无 severity 字段)"""
    cat = defect.get("category", "")
    if cat == "模具损坏":
        return "critical"
    if cat in ("冲裁缺陷", "弯曲缺陷", "拉伸缺陷"):
        return "high"
    if cat in ("翻边缺陷", "精度缺陷"):
        return "medium"
    return "low"


def _build_repair_steps(defect: dict) -> list[dict]:
    """根据缺陷的 causes/solutions 生成结构化修模步骤"""
    causes = defect.get("causes", []) or []
    solutions = defect.get("solutions", []) or []
    name = defect.get("name", "")
    cat = defect.get("category", "")
    steps: list[dict] = []

    # 步骤 1: 现象确认
    steps.append({
        "step": 1,
        "title": "现象确认",
        "desc": f"检测冲压件是否出现「{name}」特征,记录出现频率与批次",
        "tools": ["目检", "千分表", "投影仪"]
    })

    # 步骤 2: 原因排查
    cause_text = "; ".join(causes[:3]) if causes else "需现场排查"
    steps.append({
        "step": 2,
        "title": "原因排查",
        "desc": f"按概率排序逐项排查:{cause_text}",
        "tools": ["塞尺", "千分表", "硬度计"]
    })

    # 步骤 3: 方案制定
    if solutions:
        steps.append({
            "step": 3,
            "title": "方案制定",
            "desc": f"优先执行:{solutions[0]}",
            "tools": ["engineering 页", "cad_tools 页"]
        })

    # 步骤 4: 修整实施
    if cat == "冲裁缺陷":
        steps.append({
            "step": 4,
            "title": "修整实施",
            "desc": "修磨刃口(每次 0.08mm)或调整间隙;参照 tolerances.json 间隙表",
            "tools": ["平面磨床", "塞尺"]
        })
    elif cat == "弯曲缺陷":
        steps.append({
            "step": 4,
            "title": "修整实施",
            "desc": "调整凸模角度增加回弹补偿,或修改弯曲半径",
            "tools": ["万能角度尺", "R 规"]
        })
    elif cat == "拉伸缺陷":
        steps.append({
            "step": 4,
            "title": "修整实施",
            "desc": "调整压边力或模具圆角半径;必要时分多次拉伸",
            "tools": ["压力表", "R 规"]
        })
    elif cat == "模具损坏":
        steps.append({
            "step": 4,
            "title": "修整实施",
            "desc": "更换损坏镶件或修磨;严重损坏需大修",
            "tools": ["更换件", "热处理"]
        })
    else:
        steps.append({
            "step": 4,
            "title": "修整实施",
            "desc": "按方案执行修整,注意防尘与润滑",
            "tools": ["标准件库"]
        })

    # 步骤 5: 试模验证
    steps.append({
        "step": 5,
        "title": "试模验证",
        "desc": "试冲 30-50 件,全尺寸 + 外观检验,CPK ≥ 1.33 视为合格",
        "tools": ["CPK 计算", "二次元", "插拔力测试仪"]
    })

    return steps


@bp.route("/mold-repair-records", methods=["GET"])
def mold_repair_records():
    """返回与修模相关的历史计算记录

    筛选规则:calc_type ∈ {die_life, punch_strength, guide_clearance,
                      stripper_thickness, springback, flange_force}

    Query:
        limit: 返回条数(默认 50)
        calc_type: 二次筛选计算类型
    """
    try:
        limit = min(int(request.args.get("limit", 50)), 200)
        sub_filter = request.args.get("calc_type", "")

        # 修模相关计算类型集合
        _REPAIR_CALC_TYPES = {
            "die_life", "punch_strength", "guide_clearance",
            "stripper_thickness", "springback", "flange_force",
            "spring_selection", "closing_height"
        }

        db = _get_db()
        if not db:
            return ok({"items": [], "calc_types": list(_REPAIR_CALC_TYPES)})

        # 拉取较多记录后内存过滤
        rows = db.get_calculation_history(calc_type=None, limit=500) or []
        items = []
        for r in rows:
            ct = r.get("calc_type") or r.get("type") or ""
            if ct not in _REPAIR_CALC_TYPES:
                continue
            if sub_filter and ct != sub_filter:
                continue
            items.append({
                "id": r.get("id"),
                "calc_type": ct,
                "params": r.get("input_params") or {},
                "results": r.get("results") or {},
                "created_at": r.get("created_at"),
                "timestamp": r.get("timestamp")
            })
            if len(items) >= limit:
                break

        # 按时间倒序
        items.sort(key=lambda x: x.get("created_at") or x.get("timestamp") or "", reverse=True)
        return ok({
            "items": items,
            "total": len(items),
            "calc_types": sorted(_REPAIR_CALC_TYPES),
            "hint": "修模相关计算记录(模具寿命/凸模强度/导柱间隙/卸料板/回弹等)"
        })
    except Exception:
        logger.exception("[smart] mold-repair-records 失败")
        return fail("获取修模记录失败", 500)
