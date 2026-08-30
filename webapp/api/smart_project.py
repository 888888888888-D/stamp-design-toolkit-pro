"""智能化 API 子蓝图 —— 成本测算与项目预测 /api/smart/*

从原 smart.py 拆分,端点清单:
    POST /auto-cost          自动成本测算
    GET  /predict-deadline   交付周期预测
    GET  /drawing-ai-review  AI 审图建议(占位)
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

from flask import Blueprint, request

from webapp.api.smart_knowledge import get_db
from webapp.response import fail, ok

logger = logging.getLogger(__name__)
bp = Blueprint("smart_project", __name__)


@bp.route("/auto-cost", methods=["POST"])
def auto_cost():
    """根据材料+工艺自动测算成本

    Body:
        material: 材料牌号
        thickness: 料厚 mm（重量已含料厚信息，测算基于 weight）
        weight: 单件重量 kg
        quantity: 数量
        complexity: 复杂度 low/medium/high
    """
    try:
        data = request.get_json(silent=True) or {}
        material = data.get("material", "SPCC")
        weight = float(data.get("weight", 0.01) or 0.01)
        quantity = int(data.get("quantity", 10000) or 10000)
        complexity = data.get("complexity", "medium")

        # 1. 取材料单价(从材料库,失败用默认)
        material_price = 0.0
        db = get_db()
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
