"""CAD 绘图蓝图 —— /api/cad/*

封装 CADService：自动绘图/冲模生成/模架选型/氮气弹簧/级进模/条料排样/3D
"""

from __future__ import annotations

import logging
from flask import Blueprint, request

from webapp.response import ok, fail, normalize

logger = logging.getLogger(__name__)
bp = Blueprint("cad", __name__)


def _service():
    from app.mvvm.services import ServiceLocator
    return ServiceLocator.get("cad")


@bp.route("/auto-draw", methods=["POST"])
def auto_draw():
    data = request.get_json(silent=True) or {}
    params = data.get("params", data)
    output_path = data.get("output_path", "")
    try:
        path = _service().auto_draw(params, output_path)
        if not path:
            return fail("自动绘图失败")
        return ok({"path": path})
    except Exception as e:
        logger.exception("自动绘图失败")
        return fail("自动绘图失败", 500)


@bp.route("/punch-die", methods=["POST"])
def punch_die():
    data = request.get_json(silent=True) or {}
    params = data.get("params", data)
    try:
        return normalize(_service().generate_punch_die(params))
    except Exception as e:
        logger.exception("冲模生成失败")
        return fail("冲模生成失败", 500)


@bp.route("/mold-base", methods=["POST"])
def mold_base():
    data = request.get_json(silent=True) or {}
    params = data.get("params", data)
    try:
        return ok(_service().select_mold_base(params))
    except Exception as e:
        logger.exception("模架选型失败")
        return fail("模架选型失败", 500)


@bp.route("/nitrogen-spring", methods=["POST"])
def nitrogen_spring():
    data = request.get_json(silent=True) or {}
    params = data.get("params", data)
    try:
        return ok(_service().select_nitrogen_spring(params))
    except Exception as e:
        logger.exception("氮气弹簧选型失败")
        return fail("氮气弹簧选型失败", 500)


@bp.route("/progressive-die", methods=["POST"])
def progressive_die():
    data = request.get_json(silent=True) or {}
    params = data.get("params", data)
    try:
        return normalize(_service().design_progressive_die(params))
    except Exception as e:
        logger.exception("级进模设计失败")
        return fail("级进模设计失败", 500)


@bp.route("/strip-layout", methods=["POST"])
def strip_layout():
    data = request.get_json(silent=True) or {}
    params = data.get("params", data)
    try:
        return normalize(_service().calculate_strip_layout(params))
    except Exception as e:
        logger.exception("排样计算失败")
        return fail("排样计算失败", 500)


@bp.route("/die-set", methods=["POST"])
def die_set():
    """生成模具组件数据（供 3D 可视化使用）"""
    data = request.get_json(silent=True) or {}
    try:
        from backend.punch_die_generator import PunchDieGenerator
        gen = PunchDieGenerator()
        components = gen.generate_die_set(
            part_thickness=float(data.get("thickness", 0.5)),
            part_material=data.get("material", "C5191"),
            production_volume=data.get("volume", "medium"),
        )
        result = []
        for c in components:
            result.append({
                "name": c.name,
                "component_type": c.component_type,
                "dimensions": c.dimensions,
                "material": c.material,
                "quantity": c.quantity,
                "hardness": c.hardness or "",
                "notes": c.notes or "",
            })
        return ok({"components": result})
    except Exception as e:
        logger.exception("模具组件生成失败")
        return fail("模具组件生成失败", 500)


@bp.route("/3d/verify", methods=["POST"])
def verify_3d():
    data = request.get_json(silent=True) or {}
    model_path = data.get("model_path", "")
    if not model_path:
        return fail("model_path 不能为空")
    try:
        return ok(_service().verify_3d(model_path))
    except Exception as e:
        logger.exception("3D 验证失败")
        return fail("3D 验证失败", 500)


@bp.route("/3d/load", methods=["POST"])
def load_3d():
    data = request.get_json(silent=True) or {}
    model_path = data.get("model_path", "")
    if not model_path:
        return fail("model_path 不能为空")
    try:
        return ok({"ok": _service().load_3d_model(model_path)})
    except Exception as e:
        logger.exception("加载 3D 模型失败")
        return fail("加载 3D 模型失败", 500)
