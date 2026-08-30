"""端子库蓝图 —— /api/terminal/*

提供端子分类体系浏览能力：
  - GET /api/terminal/library  端子库全量分类树（8大类/52子类）
  - GET /api/terminal/library/<category_id>  指定大类详情
  - GET /api/terminal/library/<category_id>/<terminal_id>  指定端子详情

数据源：core.terminal_data.TERMINAL_CATEGORIES（纯数据模块，无 GUI 依赖）
"""

from __future__ import annotations

import logging

from flask import Blueprint

from webapp.response import fail, ok

logger = logging.getLogger(__name__)
bp = Blueprint("terminal", __name__)


def _load_categories() -> list[dict]:
    """加载端子分类体系（带索引以便 O(1) 查询）"""
    from core.terminal_data import TERMINAL_CATEGORIES
    return TERMINAL_CATEGORIES


def _find_category(categories: list[dict], category_id: str) -> dict | None:
    for cat in categories:
        if cat.get("id") == category_id:
            return cat
    return None


def _find_terminal(category: dict, terminal_id: str) -> dict | None:
    for child in category.get("children", []):
        if child.get("id") == terminal_id:
            return child
    return None


def _summarize_category(cat: dict) -> dict:
    """生成大类摘要（不含 children 详情，减少响应体大小）"""
    return {
        "id": cat.get("id"),
        "name": cat.get("name"),
        "code": cat.get("code"),
        "description": cat.get("description"),
        "applications": cat.get("applications", []),
        "sub_count": len(cat.get("children", [])),
    }


def _summarize_terminal(t: dict, category_name: str = "") -> dict:
    """生成端子卡片摘要（用于网格展示）"""
    perf = t.get("performance", {}) or {}
    return {
        "id": t.get("id"),
        "name": t.get("name"),
        "spec": t.get("spec", ""),
        "category_name": category_name,
        "material": t.get("material", ""),
        "thickness": t.get("thickness", ""),
        "rated_current": perf.get("rated_current", ""),
        "rated_voltage": perf.get("rated_voltage", ""),
        "surface_treatment": t.get("surface_treatment", ""),
        "stamping_process": t.get("stamping_process", ""),
    }


@bp.route("/library", methods=["GET"])
def get_library():
    """端子库全量分类树

    返回结构：
      {
        "success": true,
        "data": {
          "total_categories": 8,
          "total_terminals": 52,
          "categories": [
            { id, name, code, description, applications, sub_count, children: [terminal_summary, ...] },
            ...
          ]
        }
      }
    """
    try:
        categories = _load_categories()
        total_terminals = sum(len(c.get("children", [])) for c in categories)
        result_categories = []
        for cat in categories:
            summary = _summarize_category(cat)
            summary["children"] = [
                _summarize_terminal(t, cat.get("name", ""))
                for t in cat.get("children", [])
            ]
            result_categories.append(summary)
        return ok({
            "total_categories": len(categories),
            "total_terminals": total_terminals,
            "categories": result_categories,
        })
    except Exception:
        logger.exception("获取端子库失败")
        return fail("获取端子库失败", 500)


@bp.route("/library/<category_id>/<terminal_id>", methods=["GET"])
def get_terminal_detail(category_id: str, terminal_id: str):
    """指定端子完整详情（含 performance / die_key_points / common_defects 等所有字段）"""
    try:
        categories = _load_categories()
        cat = _find_category(categories, category_id)
        if not cat:
            return fail(f"未找到大类: {category_id}", 404)
        terminal = _find_terminal(cat, terminal_id)
        if not terminal:
            return fail(f"未找到端子: {terminal_id}", 404)
        # 附带所属大类信息（便于前端面包屑）
        result = dict(terminal)
        result["category_id"] = cat.get("id")
        result["category_name"] = cat.get("name")
        return ok(result)
    except Exception:
        logger.exception("获取端子库失败")
        return fail("获取端子库失败", 500)
