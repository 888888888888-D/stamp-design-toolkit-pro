"""统计分析蓝图 —— /api/statistics/*

封装 StatisticsService：仪表盘KPI/销售/利润/客户/产品/计算统计
"""

from __future__ import annotations

import logging

from flask import Blueprint, request

from webapp.response import ok, fail

logger = logging.getLogger(__name__)
bp = Blueprint("statistics", __name__)


def _service():
    from app.mvvm.services import ServiceLocator
    return ServiceLocator.get("statistics")


@bp.route("/dashboard-kpis", methods=["GET"])
def dashboard_kpis():
    try:
        return ok(_service().get_dashboard_kpis())
    except Exception:
        logger.exception("获取仪表盘 KPI 失败")
        return fail("获取仪表盘 KPI 失败", 500)


@bp.route("/sales", methods=["GET"])
def sales():
    try:
        start = request.args.get("start", "")
        end = request.args.get("end", "")
        return ok(_service().get_sales_report(start, end))
    except Exception:
        logger.exception("获取销售报表失败")
        return fail("获取销售报表失败", 500)


@bp.route("/profit", methods=["GET"])
def profit():
    try:
        start = request.args.get("start", "")
        end = request.args.get("end", "")
        return ok(_service().get_profit_analysis(start, end))
    except Exception:
        logger.exception("获取利润分析失败")
        return fail("获取利润分析失败", 500)


@bp.route("/customers", methods=["GET"])
def customers():
    try:
        return ok(_service().get_customer_stats())
    except Exception:
        logger.exception("获取客户统计失败")
        return fail("获取客户统计失败", 500)


@bp.route("/products", methods=["GET"])
def products():
    try:
        return ok(_service().get_product_stats())
    except Exception:
        logger.exception("获取产品统计失败")
        return fail("获取产品统计失败", 500)


@bp.route("/calc", methods=["GET"])
def calc_stats():
    try:
        return ok(_service().get_calculation_statistics())
    except Exception:
        logger.exception("获取计算统计失败")
        return fail("获取计算统计失败", 500)
