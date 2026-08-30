"""历史分析蓝图 —— /api/history/*

封装 HistoryService：趋势/常用材料/计算频率/时间分布/历史列表/清理
"""

from __future__ import annotations

import logging

from flask import Blueprint, request

from webapp.response import fail, ok, parse_int_arg

logger = logging.getLogger(__name__)
bp = Blueprint("history", __name__)


def _service():
    from app.mvvm.services import ServiceLocator
    return ServiceLocator.get("history")


@bp.route("/trends", methods=["GET"])
def trends():
    days, err = parse_int_arg("days", 30, min_val=1, max_val=365)
    if err:
        return fail(err, 400)
    try:
        return ok(_service().analyze_trends(days))
    except Exception:
        logger.exception("分析趋势失败")
        return fail("分析趋势失败", 500)


@bp.route("/most-used-materials", methods=["GET"])
def most_used_materials():
    limit, err = parse_int_arg("limit", 10, min_val=1, max_val=500)
    if err:
        return fail(err, 400)
    try:
        return ok(_service().get_most_used_materials(limit))
    except Exception:
        logger.exception("获取常用材料失败")
        return fail("获取常用材料失败", 500)


@bp.route("/frequency", methods=["GET"])
def frequency():
    days, err = parse_int_arg("days", 30, min_val=1, max_val=365)
    if err:
        return fail(err, 400)
    try:
        return ok(_service().get_calculation_frequency(days))
    except Exception:
        logger.exception("获取计算频率失败")
        return fail("获取计算频率失败", 500)


@bp.route("/time-distribution", methods=["GET"])
def time_distribution():
    days, err = parse_int_arg("days", 30, min_val=1, max_val=365)
    if err:
        return fail(err, 400)
    try:
        return ok(_service().get_usage_time_distribution(days))
    except Exception:
        logger.exception("获取时间分布失败")
        return fail("获取时间分布失败", 500)


@bp.route("", methods=["GET"])
@bp.route("/", methods=["GET"])
def list_history():
    limit, err = parse_int_arg("limit", 50, min_val=1, max_val=500)
    if err:
        return fail(err, 400)
    calc_type = request.args.get("calc_type", "")
    try:
        return ok(_service().get_history_list(limit=limit, calc_type=calc_type))
    except Exception:
        logger.exception("获取历史记录失败")
        return fail("获取历史记录失败", 500)


@bp.route("", methods=["DELETE"])
@bp.route("/", methods=["DELETE"])
def clear_history():
    before_date = request.args.get("before_date", "")
    try:
        return ok({"ok": _service().clear_history(before_date)})
    except Exception:
        logger.exception("清理历史失败")
        return fail("清理历史失败", 500)
