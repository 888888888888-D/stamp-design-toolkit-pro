"""材料库蓝图 —— /api/material/*

封装 MaterialService：材料列表/搜索/CRUD/导入导出/内置库/弹簧表
"""

from __future__ import annotations

import os
import uuid
import logging

from flask import Blueprint, request, send_file

from webapp.response import ok, fail
from webapp.api_doc import api_doc
from core.app_paths import get_user_data_dir

logger = logging.getLogger(__name__)
bp = Blueprint("material", __name__)


def _service():
    from app.mvvm.services import ServiceLocator
    return ServiceLocator.get("material")


@bp.route("", methods=["GET"])
@bp.route("/", methods=["GET"])
@api_doc(
    summary="获取材料列表",
    description="返回全部材料或按分类筛选，包含名称、规格、力学性能等字段。",
    tags=["材料"],
    params={
        "category": {
            "in": "query", "type": "string", "default": "",
            "description": "材料分类筛选（空字符串表示全部）",
        },
    },
)
def list_materials():
    try:
        category = request.args.get("category", "")
        return ok(_service().get_materials(category=category))
    except Exception as e:
        logger.exception("获取材料列表失败")
        return fail("获取材料列表失败", 500)


@bp.route("/unified", methods=["GET"])
@api_doc(
    summary="获取统一材料库",
    description="合并内置材料与用户自定义材料的统一视图。",
    tags=["材料"],
)
def unified():
    try:
        return ok(_service().get_unified_materials())
    except Exception as e:
        logger.exception("获取统一材料库失败")
        return fail("获取统一材料库失败", 500)


@bp.route("/builtin", methods=["GET"])
@api_doc(
    summary="获取内置材料库",
    description="返回系统内置的标准材料数据（只读）。",
    tags=["材料"],
)
def builtin():
    try:
        return ok(_service().get_builtin_materials())
    except Exception as e:
        logger.exception("获取内置材料失败")
        return fail("获取内置材料失败", 500)


@bp.route("/spring-table", methods=["GET"])
@api_doc(
    summary="获取弹簧表",
    description="返回标准矩形弹簧规格与载荷对照表。",
    tags=["材料"],
)
def spring_table():
    try:
        return ok(_service().get_spring_table())
    except Exception as e:
        logger.exception("获取弹簧表失败")
        return fail("获取弹簧表失败", 500)


@bp.route("/search", methods=["GET"])
@api_doc(
    summary="搜索材料",
    description="按关键字模糊搜索材料名称、牌号、规格等字段。",
    tags=["材料"],
    params={
        "keyword": {
            "in": "query", "type": "string", "required": True,
            "description": "搜索关键字",
        },
    },
)
def search():
    keyword = request.args.get("keyword", "")
    try:
        return ok(_service().search_materials(keyword))
    except Exception as e:
        logger.exception("搜索失败")
        return fail("搜索失败", 500)


@bp.route("/<int:material_id>", methods=["GET"])
@api_doc(
    summary="获取材料详情",
    description="按 ID 获取单个材料的完整信息。",
    tags=["材料"],
    params={
        "material_id": {
            "in": "path", "type": "integer", "required": True,
            "description": "材料 ID",
        },
    },
    responses={
        "200": {"description": "材料详情"},
        "404": {"description": "材料不存在"},
    },
)
def get_one(material_id: int):
    try:
        data = _service().get_material_by_id(material_id)
        if data is None:
            return fail("材料不存在", 404)
        return ok(data)
    except Exception as e:
        logger.exception("获取材料失败")
        return fail("获取材料失败", 500)


@bp.route("", methods=["POST"])
@bp.route("/", methods=["POST"])
@api_doc(
    summary="添加材料",
    description="新增自定义材料到材料库，返回新材料的 ID。",
    tags=["材料"],
    responses={
        "200": {"description": "添加成功，返回 {id: 新ID}"},
        "400": {"description": "添加失败"},
    },
)
def add():
    data = request.get_json(silent=True) or {}
    try:
        new_id = _service().add_material(data)
        if new_id is None:
            return fail("添加材料失败")
        return ok({"id": new_id})
    except Exception as e:
        logger.exception("添加材料失败")
        return fail("添加材料失败", 500)


@bp.route("/<int:material_id>", methods=["PUT"])
@api_doc(
    summary="更新材料",
    description="按 ID 更新材料字段（部分更新）。",
    tags=["材料"],
    params={
        "material_id": {
            "in": "path", "type": "integer", "required": True,
            "description": "材料 ID",
        },
    },
)
def update(material_id: int):
    data = request.get_json(silent=True) or {}
    try:
        success = _service().update_material(material_id, data)
        return ok({"ok": success})
    except Exception as e:
        logger.exception("更新材料失败")
        return fail("更新材料失败", 500)


@bp.route("/<int:material_id>", methods=["DELETE"])
@api_doc(
    summary="删除材料",
    description="按 ID 删除自定义材料（内置材料不可删除）。",
    tags=["材料"],
    params={
        "material_id": {
            "in": "path", "type": "integer", "required": True,
            "description": "材料 ID",
        },
    },
)
def delete(material_id: int):
    try:
        success = _service().delete_material(material_id)
        return ok({"ok": success})
    except Exception as e:
        logger.exception("删除材料失败")
        return fail("删除材料失败", 500)


@bp.route("/import", methods=["POST"])
@api_doc(
    summary="批量导入材料",
    description=(
        "上传 Excel/CSV 文件批量导入材料数据。\n\n"
        "**请求格式**：multipart/form-data，字段名 ``file``。"
    ),
    tags=["材料"],
    responses={
        "200": {"description": "导入成功，返回 {count: 导入条数}"},
        "400": {"description": "未提供文件或格式错误"},
    },
)
def import_file():
    """multipart 上传：file 字段"""
    file = request.files.get("file")
    if not file:
        return fail("未提供文件")
    upload_dir = os.path.join(get_user_data_dir(), "uploads")
    os.makedirs(upload_dir, exist_ok=True)
    safe_name = (file.filename or "import.xlsx").replace("\\", "/").split("/")[-1]
    temp_path = os.path.join(upload_dir, f"{uuid.uuid4().hex}_{safe_name}")
    file.save(temp_path)
    try:
        count = _service().import_materials(temp_path)
        return ok({"count": count})
    except Exception as e:
        logger.exception("导入失败")
        return fail("导入失败", 500)
    finally:
        try:
            os.remove(temp_path)
        except OSError:
            pass


@bp.route("/export", methods=["GET", "POST"])
@api_doc(
    summary="导出材料库",
    description=(
        "导出全部材料到文件下载。\n\n"
        "兼容两种调用方式：\n"
        "- ``GET /api/material/export?format=excel``  前端 download 走 GET\n"
        "- ``POST /api/material/export``  body={\"format\":\"excel\"}  标准 REST 调用\n\n"
        "支持格式：excel / csv / json"
    ),
    tags=["材料"],
    params={
        "format": {
            "in": "query", "type": "string", "default": "excel",
            "description": "导出格式（excel/csv/json）",
        },
    },
)
def export():
    # 兼容两种调用方式：
    #   GET  /api/material/export?format=excel  —— 前端 API.download 走 GET
    #   POST /api/material/export  body={"format":"excel"}  —— 标准 REST 调用
    if request.method == "GET":
        fmt = request.args.get("format", "excel")
    else:
        data = request.get_json(silent=True) or {}
        fmt = data.get("format", "excel")
    ext_map = {"excel": ".xlsx", "csv": ".csv", "json": ".json"}
    ext = ext_map.get(fmt, ".xlsx")
    export_dir = os.path.join(get_user_data_dir(), "exports")
    os.makedirs(export_dir, exist_ok=True)
    out_path = os.path.join(export_dir, f"materials_{uuid.uuid4().hex}{ext}")
    try:
        success = _service().export_materials(out_path)
        if not success:
            return fail("导出失败")
        return send_file(out_path, as_attachment=True, download_name=os.path.basename(out_path))
    except Exception as e:
        logger.exception("导出失败")
        return fail("导出失败", 500)
