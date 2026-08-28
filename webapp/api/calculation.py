"""计算引擎蓝图 —— /api/calc/*

封装 CalculationService 的全部方法：
  - 13 项冲压计算（冲裁力/弯曲力/...）
  - 展开计算 / 回弹预测
  - 输入验证
  - 历史记录
"""

from __future__ import annotations

import logging
from flask import Blueprint, request

from webapp.response import ok, fail, normalize, parse_int_arg
from webapp.api_doc import api_doc

logger = logging.getLogger(__name__)
bp = Blueprint("calc", __name__)


def _service():
    from app.mvvm.services import ServiceLocator
    return ServiceLocator.get("calculation")


# ------------------------------------------------------------------
# 计算类型
# ------------------------------------------------------------------
@bp.route("/types", methods=["GET"])
@api_doc(
    summary="获取计算类型列表",
    description="返回所有支持的冲压计算类型（冲裁力、弯曲力、拉伸力等 13 项）。",
    tags=["计算"],
)
def get_types():
    try:
        return ok(_service().get_calc_types())
    except Exception as e:
        logger.exception("获取计算类型失败")
        return fail("获取计算类型失败", 500)


# ------------------------------------------------------------------
# 统一计算入口
# ------------------------------------------------------------------
@bp.route("/calculate", methods=["POST"])
@api_doc(
    summary="执行冲压计算",
    description=(
        "统一计算入口。根据 ``calc_type`` 分发到对应的计算逻辑，"
        "支持 13 种冲压计算类型。"
    ),
    tags=["计算"],
    responses={
        "200": {"description": "计算结果"},
        "400": {"description": "calc_type 为空或不支持"},
        "500": {"description": "计算过程异常"},
    },
)
def calculate():
    data = request.get_json(silent=True) or {}
    calc_type = data.get("calc_type", "")
    params = data.get("params", {})
    if not calc_type:
        return fail("calc_type 不能为空")
    try:
        result = _service().calculate(calc_type, params)
        return normalize(result)
    except Exception as e:
        logger.exception("计算失败")
        return fail("计算失败", 500)


# ------------------------------------------------------------------
# 展开计算
# ------------------------------------------------------------------
@bp.route("/unfold", methods=["POST"])
@api_doc(
    summary="展开计算",
    description="根据板材参数计算展开后的毛坯尺寸。",
    tags=["计算"],
)
def unfold():
    data = request.get_json(silent=True) or {}
    params = data.get("params", data)
    try:
        return normalize(_service().calculate_unfold(params))
    except Exception as e:
        logger.exception("展开计算失败")
        return fail("展开计算失败", 500)


# ------------------------------------------------------------------
# 回弹预测
# ------------------------------------------------------------------
@bp.route("/springback", methods=["POST"])
@api_doc(
    summary="回弹预测",
    description="预测板材弯曲后的回弹量及补偿建议。",
    tags=["计算"],
)
def springback():
    data = request.get_json(silent=True) or {}
    params = data.get("params", data)
    try:
        return normalize(_service().predict_springback(params))
    except Exception as e:
        logger.exception("回弹预测失败")
        return fail("回弹预测失败", 500)


# ------------------------------------------------------------------
# 验证
# ------------------------------------------------------------------
@bp.route("/validate-value", methods=["POST"])
@api_doc(
    summary="验证数值范围",
    description="验证输入值是否在指定范围内，返回校验结果与提示信息。",
    tags=["计算"],
)
def validate_value():
    data = request.get_json(silent=True) or {}
    try:
        value = float(data.get("value", 0))
        min_val = float(data.get("min", 0))
        max_val = float(data.get("max", 0))
        name = str(data.get("name", ""))
        ok_flag, msg = _service().validate_value(value, min_val, max_val, name)
        return ok({"ok": ok_flag, "msg": msg})
    except Exception as e:
        logger.exception("验证失败")
        return fail("验证失败", 500)


@bp.route("/validate-material", methods=["POST"])
@api_doc(
    summary="验证材料可用性",
    description="检查指定材料是否在材料库中且可用。",
    tags=["计算"],
)
def validate_material():
    data = request.get_json(silent=True) or {}
    material = str(data.get("material", ""))
    try:
        ok_flag, msg = _service().validate_material(material)
        return ok({"ok": ok_flag, "msg": msg})
    except Exception as e:
        logger.exception("验证失败")
        return fail("验证失败", 500)


# ------------------------------------------------------------------
# 历史记录
# ------------------------------------------------------------------
@bp.route("/history", methods=["GET"])
@api_doc(
    summary="获取计算历史",
    description="按计算类型筛选返回历史计算记录，默认按时间倒序。",
    tags=["计算"],
    params={
        "limit": {
            "in": "query", "type": "integer", "default": 50,
            "description": "返回数量上限",
        },
        "calc_type": {
            "in": "query", "type": "string", "default": "",
            "description": "计算类型筛选（空字符串表示全部）",
        },
    },
)
def get_history():
    limit, err = parse_int_arg("limit", 50, min_val=1, max_val=500)
    if err:
        return fail(err, 400)
    calc_type = request.args.get("calc_type", "")
    try:
        return ok(_service().get_history(limit=limit, calc_type=calc_type))
    except Exception as e:
        logger.exception("获取历史失败")
        return fail("获取历史失败", 500)


@bp.route("/history", methods=["POST"])
@api_doc(
    summary="保存计算历史",
    description="将一次计算结果持久化到历史记录表。",
    tags=["计算"],
)
def save_history():
    data = request.get_json(silent=True) or {}
    calc_type = data.get("calc_type", "")
    params = data.get("params", {})
    result = data.get("result", {})
    try:
        saved = _service().save_history(calc_type, params, result)
        return ok({"saved": saved})
    except Exception as e:
        logger.exception("保存历史失败")
        return fail("保存历史失败", 500)
