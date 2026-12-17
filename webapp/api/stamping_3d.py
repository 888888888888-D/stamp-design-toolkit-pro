"""3D 模具冲压 API 蓝图 —— /api/stamping-3d/*

端点：
  GET  /api/stamping-3d/config       — 获取默认配置/模具类型/材料列表
  POST /api/stamping-3d/build        — 参数化构建 3D 模具
  POST /api/stamping-3d/simulate     — 冲压过程仿真
  POST /api/stamping-3d/analyze      — 几何分析（干涉/质量/间隙）
  POST /api/stamping-3d/export       — 导出 3D 模型（STL/OBJ/Three.js）
  POST /api/stamping-3d/full         — 一键全流程（建模+仿真+分析）
  POST /api/stamping-3d/force        — 仅计算工艺力
"""

from __future__ import annotations

import logging
import os
import re

from flask import Blueprint, request, send_file

from webapp.response import fail, ok

logger = logging.getLogger(__name__)
bp = Blueprint("stamping_3d", __name__)


def _service():
    from app.mvvm.services import ServiceLocator
    return ServiceLocator.get("stamping_3d")


# ------------------------------------------------------------------
# 配置与元数据
# ------------------------------------------------------------------
@bp.route("/config", methods=["GET"])
def get_config():
    """获取默认配置、模具类型、材料列表、导出格式"""
    try:
        svc = _service()
        return ok({
            "default_config": svc.get_default_config(),
            "die_types": svc.get_die_types(),
            "materials": svc.get_materials(),
            "export_formats": svc.get_export_formats(),
        })
    except Exception:
        logger.exception("获取配置失败")
        return fail("获取配置失败", 500)


# ------------------------------------------------------------------
# 参数化建模
# ------------------------------------------------------------------
@bp.route("/build", methods=["POST"])
def build_model():
    """根据参数构建 3D 模具装配"""
    data = request.get_json(silent=True) or {}
    try:
        result = _service().build_model(data)
        if not result.get("success", True):
            return fail(result.get("error", "建模失败"))
        return ok(result)
    except Exception:
        logger.exception("3D 建模失败")
        return fail("3D 建模失败", 500)


# ------------------------------------------------------------------
# 冲压仿真
# ------------------------------------------------------------------
@bp.route("/simulate", methods=["POST"])
def simulate():
    """冲压过程仿真（力-位移曲线、生产指标、关键帧）"""
    data = request.get_json(silent=True) or {}
    try:
        result = _service().simulate(data)
        if result.get("success") is False:
            return fail(result.get("error", "仿真失败"))
        return ok(result)
    except Exception:
        logger.exception("冲压仿真失败")
        return fail("冲压仿真失败", 500)


@bp.route("/force", methods=["POST"])
def calculate_force():
    """仅计算工艺力（轻量接口）"""
    data = request.get_json(silent=True) or {}
    try:
        result = _service().calculate_force(data)
        return ok(result)
    except Exception:
        logger.exception("工艺力计算失败")
        return fail("工艺力计算失败", 500)


# ------------------------------------------------------------------
# 几何分析
# ------------------------------------------------------------------
@bp.route("/analyze", methods=["POST"])
def analyze():
    """几何分析：包围盒、干涉检查、质量属性、配合间隙"""
    data = request.get_json(silent=True) or {}
    components = data.get("components", [])
    if not components:
        return fail("components 不能为空")
    try:
        result = _service().analyze_geometry(components)
        return ok(result)
    except Exception:
        logger.exception("几何分析失败")
        return fail("几何分析失败", 500)


@bp.route("/interference", methods=["POST"])
def interference():
    """干涉检查（单独接口）"""
    data = request.get_json(silent=True) or {}
    components = data.get("components", [])
    tolerance = float(data.get("tolerance", 0.01))
    if not components:
        return fail("components 不能为空")
    try:
        result = _service().check_interference(components, tolerance)
        return ok(result)
    except Exception:
        logger.exception("干涉检查失败")
        return fail("干涉检查失败", 500)


# ------------------------------------------------------------------
# 3D 导出
# ------------------------------------------------------------------
@bp.route("/export", methods=["POST"])
def export_model():
    """导出 3D 模型

    Body:
      assembly: build_model 返回的装配数据
      format: stl / obj / threejs
      filename: 可选，默认 stamping_die
    """
    data = request.get_json(silent=True) or {}
    assembly = data.get("assembly")
    format_type = data.get("format", "stl").lower()
    filename = data.get("filename", "stamping_die")

    if not assembly:
        return fail("assembly 不能为空")
    if format_type not in ("stl", "obj", "threejs", "three", "json"):
        return fail(f"不支持的格式: {format_type}")
    if not isinstance(filename, str):
        return fail("filename 必须为字符串", 400)
    # 防路径穿越：只保留文件名部分并做白名单清洗
    filename = filename.strip().replace("\\", "/").rsplit("/", 1)[-1]
    filename = re.sub(r"[^\w\u4e00-\u9fff.\- ]", "_", filename)[:100].strip(". ")
    if not filename:
        filename = "stamping_die"

    try:
        # 导出到临时目录
        from core.app_paths import get_app_root
        output_dir = os.path.join(get_app_root(), "_data", "exports", "3d")
        os.makedirs(output_dir, exist_ok=True)

        result = _service().export_model(assembly, format_type, output_dir, filename)
        if result.get("success") is False:
            return fail(result.get("error", "导出失败"))

        result["download_url"] = f"/api/stamping-3d/download/{os.path.basename(result['path'])}"
        return ok(result)
    except Exception:
        logger.exception("3D 导出失败")
        return fail("3D 导出失败", 500)


@bp.route("/download/<filename>", methods=["GET"])
def download_file(filename):
    """下载导出的 3D 文件"""
    try:
        from core.app_paths import ensure_within_dir, get_app_root
        output_dir = os.path.join(get_app_root(), "_data", "exports", "3d")
        filepath = ensure_within_dir(os.path.join(output_dir, filename), output_dir)
        if not os.path.exists(filepath):
            return fail("文件不存在", 404)
        return send_file(filepath, as_attachment=True, download_name=os.path.basename(filepath))
    except ValueError:
        return fail("文件名不合法", 400)
    except Exception:
        logger.exception("下载失败")
        return fail("下载失败", 500)


# ------------------------------------------------------------------
# 一键全流程
# ------------------------------------------------------------------
@bp.route("/full", methods=["POST"])
def full_pipeline():
    """一键全流程：建模 → 仿真 → 分析"""
    data = request.get_json(silent=True) or {}
    try:
        result = _service().full_pipeline(data)
        if not result.get("success"):
            return fail(result.get("error", "全流程执行失败"))
        return ok(result)
    except Exception:
        logger.exception("全流程执行失败")
        return fail("全流程执行失败", 500)
