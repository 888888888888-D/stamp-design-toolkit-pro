"""小家具专用端子手册蓝图 —— /api/furniture_terminal/*

数据源：core.furniture_terminal_data（小家具专用高速冲压端子选型与设计手册 v1.0）

提供端点：
  通用
    GET /api/furniture_terminal/meta                  手册元信息与统计
    GET /api/furniture_terminal/search?q=keyword      端子+BOM 联合搜索

  第一章 选型（7 大系列端子全名录）
    GET /api/furniture_terminal/series                全部系列概览
    GET /api/furniture_terminal/series/<series_id>    系列详情（含 terminals）

  第二章 设计要点
    GET /api/furniture_terminal/design_points         全部设计要点
    GET /api/furniture_terminal/design_points/<key>   指定设计要点

  第三章 料带排版
    GET /api/furniture_terminal/strip_layouts         全部排版方案
    GET /api/furniture_terminal/strip_layouts/<lid>   指定排版方案
    GET /api/furniture_terminal/strip_layouts/by_series/<sid>  按系列筛选

  第四章 特殊端子结构
    GET /api/furniture_terminal/special_designs       全部特殊端子结构

  第五章 模具材料
    GET /api/furniture_terminal/die_materials         模具材料与热处理建议

  第六章 装配示意
    GET /api/furniture_terminal/assemblies           全部装配示意

  第七章 BOM 物料清单
    GET /api/furniture_terminal/bom                   完整 BOM
    GET /api/furniture_terminal/bom/<code>           指定 BOM 项
    GET /api/furniture_terminal/bom/by_series/<sid>  按系列筛选 BOM

  第八章 系统拓扑
    GET /api/furniture_terminal/topology              智能小家具系统级连接拓扑

  第九章 质量标准
    GET /api/furniture_terminal/quality               压接质量标准与常见问题
"""

from __future__ import annotations

import logging
from flask import Blueprint, request

from webapp.response import ok, fail

logger = logging.getLogger(__name__)
bp = Blueprint("furniture_terminal", __name__)


# ============================================================================
# 元信息与统计
# ============================================================================

@bp.route("/meta", methods=["GET"])
def get_meta():
    """手册元信息与统计"""
    try:
        from core.furniture_terminal_data import (
            HANDBOOK_META, get_handbook_stats,
        )
        stats = get_handbook_stats()
        return ok({
            "version": HANDBOOK_META["version"],
            "title": HANDBOOK_META["title"],
            "applicable_fields": HANDBOOK_META["applicable_fields"],
            "chapters": HANDBOOK_META["chapters"],
            "stats": stats,
        })
    except Exception:
        logger.exception("获取小家具端子手册元信息失败")
        return fail("获取手册元信息失败", 500)


# ============================================================================
# 第一章：7 大系列端子全名录
# ============================================================================

@bp.route("/series", methods=["GET"])
def get_series_list():
    """全部系列概览（不含 terminals 详情）"""
    try:
        from core.furniture_terminal_data import get_all_series
        return ok({
            "series": get_all_series(),
            "total": len(get_all_series()),
        })
    except Exception:
        logger.exception("获取系列列表失败")
        return fail("获取系列列表失败", 500)


@bp.route("/series/<series_id>", methods=["GET"])
def get_series_detail(series_id: str):
    """系列详情（含 terminals）"""
    try:
        from core.furniture_terminal_data import get_series_detail
        detail = get_series_detail(series_id)
        if not detail:
            return fail(f"未找到系列: {series_id}", 404)
        return ok(detail)
    except Exception:
        logger.exception("获取系列详情失败")
        return fail("获取系列详情失败", 500)


# ============================================================================
# 第二章：各系列端子设计要点
# ============================================================================

@bp.route("/design_points", methods=["GET"])
def get_all_design_points():
    """全部设计要点"""
    try:
        from core.furniture_terminal_data import SERIES_DESIGN_POINTS
        return ok({
            "items": list(SERIES_DESIGN_POINTS.values()),
            "total": len(SERIES_DESIGN_POINTS),
        })
    except Exception:
        logger.exception("获取设计要点失败")
        return fail("获取设计要点失败", 500)


@bp.route("/design_points/<key>", methods=["GET"])
def get_design_point(key: str):
    """指定设计要点"""
    try:
        from core.furniture_terminal_data import get_design_points
        item = get_design_points(key)
        if not item:
            return fail(f"未找到设计要点: {key}", 404)
        return ok(item)
    except Exception:
        logger.exception("获取设计要点详情失败")
        return fail("获取设计要点详情失败", 500)


# ============================================================================
# 第三章：高速冲压料带排版
# ============================================================================

@bp.route("/strip_layouts", methods=["GET"])
def get_strip_layouts():
    """全部排版方案"""
    try:
        from core.furniture_terminal_data import STRIP_LAYOUTS
        return ok({
            "layouts": STRIP_LAYOUTS,
            "total": len(STRIP_LAYOUTS),
        })
    except Exception:
        logger.exception("获取料带排版方案失败")
        return fail("获取料带排版方案失败", 500)


@bp.route("/strip_layouts/<layout_id>", methods=["GET"])
def get_strip_layout(layout_id: str):
    """指定排版方案"""
    try:
        from core.furniture_terminal_data import get_strip_layout
        item = get_strip_layout(layout_id)
        if not item:
            return fail(f"未找到排版方案: {layout_id}", 404)
        return ok(item)
    except Exception:
        logger.exception("获取排版方案详情失败")
        return fail("获取排版方案详情失败", 500)


@bp.route("/strip_layouts/by_series/<series_id>", methods=["GET"])
def get_strip_layouts_by_series(series_id: str):
    """按系列筛选排版方案"""
    try:
        from core.furniture_terminal_data import get_strip_layouts_by_series
        items = get_strip_layouts_by_series(series_id)
        return ok({"layouts": items, "total": len(items), "series": series_id})
    except Exception:
        logger.exception("按系列获取排版方案失败")
        return fail("按系列获取排版方案失败", 500)


# ============================================================================
# 第四章：特殊端子结构设计
# ============================================================================

@bp.route("/special_designs", methods=["GET"])
def get_special_designs():
    """全部特殊端子结构"""
    try:
        from core.furniture_terminal_data import SPECIAL_TERMINAL_DESIGNS
        return ok({
            "items": SPECIAL_TERMINAL_DESIGNS,
            "total": len(SPECIAL_TERMINAL_DESIGNS),
        })
    except Exception:
        logger.exception("获取特殊端子结构失败")
        return fail("获取特殊端子结构失败", 500)


# ============================================================================
# 第五章：模具材料与热处理
# ============================================================================

@bp.route("/die_materials", methods=["GET"])
def get_die_materials():
    """模具材料与热处理建议"""
    try:
        from core.furniture_terminal_data import DIE_MATERIAL_RECOMMENDATIONS
        return ok(DIE_MATERIAL_RECOMMENDATIONS)
    except Exception:
        logger.exception("获取模具材料建议失败")
        return fail("获取模具材料建议失败", 500)


# ============================================================================
# 第六章：端子与护套/电机装配示意
# ============================================================================

@bp.route("/assemblies", methods=["GET"])
def get_assemblies():
    """全部装配示意"""
    try:
        from core.furniture_terminal_data import ASSEMBLY_DESCRIPTIONS
        return ok({
            "items": ASSEMBLY_DESCRIPTIONS,
            "total": len(ASSEMBLY_DESCRIPTIONS),
        })
    except Exception:
        logger.exception("获取装配示意失败")
        return fail("获取装配示意失败", 500)


# ============================================================================
# 第七章：完整 BOM 物料清单
# ============================================================================

@bp.route("/bom", methods=["GET"])
def get_bom_list():
    """完整 BOM 物料清单"""
    try:
        from core.furniture_terminal_data import get_all_bom
        items = get_all_bom()
        return ok({"items": items, "total": len(items)})
    except Exception:
        logger.exception("获取 BOM 列表失败")
        return fail("获取 BOM 列表失败", 500)


@bp.route("/bom/<code>", methods=["GET"])
def get_bom_item(code: str):
    """按物料代码获取 BOM 项"""
    try:
        from core.furniture_terminal_data import get_bom_by_code
        item = get_bom_by_code(code)
        if not item:
            return fail(f"未找到 BOM 物料: {code}", 404)
        return ok(item)
    except Exception:
        logger.exception("获取 BOM 物料失败")
        return fail("获取 BOM 物料失败", 500)


@bp.route("/bom/by_series/<series_id>", methods=["GET"])
def get_bom_by_series(series_id: str):
    """按系列筛选 BOM"""
    try:
        from core.furniture_terminal_data import get_bom_by_series
        items = get_bom_by_series(series_id)
        return ok({"items": items, "total": len(items), "series": series_id})
    except Exception:
        logger.exception("按系列获取 BOM 失败")
        return fail("按系列获取 BOM 失败", 500)


# ============================================================================
# 第八章：系统级连接拓扑
# ============================================================================

@bp.route("/topology", methods=["GET"])
def get_topology():
    """智能小家具系统级连接拓扑"""
    try:
        from core.furniture_terminal_data import SYSTEM_TOPOLOGY
        return ok(SYSTEM_TOPOLOGY)
    except Exception:
        logger.exception("获取系统拓扑失败")
        return fail("获取系统拓扑失败", 500)


# ============================================================================
# 第九章：压接质量标准与常见问题
# ============================================================================

@bp.route("/quality", methods=["GET"])
def get_quality():
    """压接质量标准与常见问题"""
    try:
        from core.furniture_terminal_data import (
            CRIMP_QUALITY_STANDARDS, CRIMP_COMMON_ISSUES,
        )
        return ok({
            "standards": CRIMP_QUALITY_STANDARDS,
            "common_issues": CRIMP_COMMON_ISSUES,
            "total_standards": len(CRIMP_QUALITY_STANDARDS),
            "total_issues": len(CRIMP_COMMON_ISSUES),
        })
    except Exception:
        logger.exception("获取质量标准失败")
        return fail("获取质量标准失败", 500)


# ============================================================================
# 联合搜索（端子 + BOM）
# ============================================================================

@bp.route("/search", methods=["GET"])
def search():
    """端子 + BOM 联合搜索

    Query 参数：q=关键字
    """
    keyword = (request.args.get("q") or "").strip()
    if not keyword:
        return ok({"terminals": [], "bom": [], "count": 0})

    try:
        from core.furniture_terminal_data import (
            search_furniture_terminals, search_bom,
        )
        terminals = search_furniture_terminals(keyword)
        bom = search_bom(keyword)
        return ok({
            "terminals": terminals,
            "bom": bom,
            "count": len(terminals) + len(bom),
            "keyword": keyword,
        })
    except Exception:
        logger.exception("小家具端子搜索失败")
        return fail("搜索失败", 500)
