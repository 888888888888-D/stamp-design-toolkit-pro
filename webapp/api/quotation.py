"""报价管理蓝图 —— /api/quotation/*

封装 QuotationService：报价计算/重量/材料费/报价单CRUD/审核/模板
"""

from __future__ import annotations

import logging
from flask import Blueprint, request

from webapp.response import ok, fail, normalize, parse_int_arg
from webapp.api_doc import api_doc

logger = logging.getLogger(__name__)
bp = Blueprint("quotation", __name__)


def _service():
    from app.mvvm.services import ServiceLocator
    return ServiceLocator.get("quotation")


# ------------------------------------------------------------------
# 计算
# ------------------------------------------------------------------
@bp.route("/calculate", methods=["POST"])
@api_doc(
    summary="报价计算",
    description="根据零件参数、材料、工艺等计算报价。返回单价、总价、明细。",
    tags=["报价"],
)
def calculate():
    data = request.get_json(silent=True) or {}
    params = data.get("params", data)
    try:
        return normalize(_service().calculate_price(params))
    except Exception as e:
        logger.exception("报价计算失败")
        return fail("报价计算失败", 500)


@bp.route("/weight", methods=["POST"])
@api_doc(
    summary="重量计算",
    description="根据零件几何参数计算重量（用于报价前置输入）。",
    tags=["报价"],
)
def weight():
    data = request.get_json(silent=True) or {}
    params = data.get("params", data)
    try:
        return ok({"weight": _service().calculate_weight(params)})
    except Exception as e:
        logger.exception("重量计算失败")
        return fail("重量计算失败", 500)


@bp.route("/material-cost", methods=["POST"])
@api_doc(
    summary="材料费计算",
    description="根据材料牌号、规格、用量计算材料费。",
    tags=["报价"],
)
def material_cost():
    data = request.get_json(silent=True) or {}
    params = data.get("params", data)
    try:
        return ok({"cost": _service().calculate_material_cost(params)})
    except Exception as e:
        logger.exception("材料费计算失败")
        return fail("材料费计算失败", 500)


# ------------------------------------------------------------------
# 报价单 CRUD
# ------------------------------------------------------------------
@bp.route("", methods=["GET"])
@bp.route("/", methods=["GET"])
@api_doc(
    summary="获取报价单列表",
    description="返回报价单列表，支持按状态筛选与数量限制。",
    tags=["报价"],
    params={
        "limit": {
            "in": "query", "type": "integer", "default": 50,
            "description": "返回数量上限",
        },
        "status": {
            "in": "query", "type": "string", "default": "",
            "description": "状态筛选（draft/pending/approved/rejected）",
        },
    },
)
def list_quotations():
    limit, err = parse_int_arg("limit", 50, min_val=1, max_val=500)
    if err:
        return fail(err, 400)
    status = request.args.get("status", "")
    try:
        return ok(_service().get_quotations(limit=limit, status=status))
    except Exception as e:
        logger.exception("获取报价单列表失败")
        return fail("获取报价单列表失败", 500)


@bp.route("/<int:qid>", methods=["GET"])
@api_doc(
    summary="获取报价单详情",
    description="按 ID 获取单个报价单的完整信息。",
    tags=["报价"],
    params={
        "qid": {
            "in": "path", "type": "integer", "required": True,
            "description": "报价单 ID",
        },
    },
    responses={
        "200": {"description": "报价单详情"},
        "404": {"description": "报价单不存在"},
    },
)
def get_one(qid: int):
    try:
        data = _service().get_quotation(qid)
        if data is None:
            return fail("报价单不存在", 404)
        return ok(data)
    except Exception as e:
        logger.exception("获取报价单失败")
        return fail("获取报价单失败", 500)


@bp.route("", methods=["POST"])
@bp.route("/", methods=["POST"])
@api_doc(
    summary="创建报价单",
    description="新建一份报价单，返回新报价单 ID。",
    tags=["报价"],
)
def create():
    data = request.get_json(silent=True) or {}
    try:
        new_id = _service().create_quotation(data)
        if new_id is None:
            return fail("创建报价单失败")
        return ok({"id": new_id})
    except Exception as e:
        logger.exception("创建报价单失败")
        return fail("创建报价单失败", 500)


@bp.route("/<int:qid>", methods=["PUT"])
@api_doc(
    summary="更新报价单",
    description="按 ID 更新报价单字段（部分更新）。",
    tags=["报价"],
    params={
        "qid": {
            "in": "path", "type": "integer", "required": True,
            "description": "报价单 ID",
        },
    },
)
def update(qid: int):
    data = request.get_json(silent=True) or {}
    try:
        return ok({"ok": _service().update_quotation(qid, data)})
    except Exception as e:
        logger.exception("更新报价单失败")
        return fail("更新报价单失败", 500)


@bp.route("/<int:qid>", methods=["DELETE"])
@api_doc(
    summary="删除报价单",
    description="按 ID 删除报价单（草稿状态才可删除）。",
    tags=["报价"],
    params={
        "qid": {
            "in": "path", "type": "integer", "required": True,
            "description": "报价单 ID",
        },
    },
)
def delete(qid: int):
    try:
        return ok({"ok": _service().delete_quotation(qid)})
    except Exception as e:
        logger.exception("删除报价单失败")
        return fail("删除报价单失败", 500)


# ------------------------------------------------------------------
# 审核流程
# ------------------------------------------------------------------
@bp.route("/<int:qid>/submit", methods=["POST"])
@api_doc(
    summary="提交报价单审核",
    description="将草稿状态报价单提交至审核流程。",
    tags=["报价"],
    params={
        "qid": {
            "in": "path", "type": "integer", "required": True,
            "description": "报价单 ID",
        },
    },
)
def submit(qid: int):
    try:
        return ok({"ok": _service().submit_for_review(qid)})
    except Exception as e:
        logger.exception("提交审核失败")
        return fail("提交审核失败", 500)


@bp.route("/<int:qid>/approve", methods=["POST"])
@api_doc(
    summary="审核通过",
    description="将待审核报价单标记为已通过。",
    tags=["报价"],
    params={
        "qid": {
            "in": "path", "type": "integer", "required": True,
            "description": "报价单 ID",
        },
    },
)
def approve(qid: int):
    try:
        return ok({"ok": _service().approve_quotation(qid)})
    except Exception as e:
        logger.exception("审核通过失败")
        return fail("审核通过失败", 500)


@bp.route("/<int:qid>/reject", methods=["POST"])
@api_doc(
    summary="驳回报价单",
    description="将待审核报价单驳回，需提供驳回原因。",
    tags=["报价"],
    params={
        "qid": {
            "in": "path", "type": "integer", "required": True,
            "description": "报价单 ID",
        },
    },
)
def reject(qid: int):
    data = request.get_json(silent=True) or {}
    reason = data.get("reason", "")
    try:
        return ok({"ok": _service().reject_quotation(qid, reason)})
    except Exception as e:
        logger.exception("驳回失败")
        return fail("驳回失败", 500)


# ------------------------------------------------------------------
# 模板
# ------------------------------------------------------------------
@bp.route("/templates", methods=["GET"])
@api_doc(
    summary="获取报价模板列表",
    description="返回所有可用的报价单模板。",
    tags=["报价"],
)
def list_templates():
    try:
        return ok(_service().get_templates())
    except Exception as e:
        logger.exception("获取模板失败")
        return fail("获取模板失败", 500)


@bp.route("/templates", methods=["POST"])
@api_doc(
    summary="添加报价模板",
    description="新增一个报价单模板。",
    tags=["报价"],
)
def add_template():
    data = request.get_json(silent=True) or {}
    try:
        new_id = _service().add_template(data)
        if new_id is None:
            return fail("添加模板失败")
        return ok({"id": new_id})
    except Exception:
        logger.exception("添加模板失败")
        return fail("添加模板失败", 500)
