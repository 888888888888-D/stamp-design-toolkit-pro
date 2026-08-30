"""项目管理蓝图 —— /api/project/*

封装 ProjectService：项目CRUD/状态设置/状态跟踪
"""

from __future__ import annotations

import logging

from flask import Blueprint, request

from webapp.response import fail, ok, parse_int_arg

logger = logging.getLogger(__name__)
bp = Blueprint("project", __name__)


def _service():
    from app.mvvm.services import ServiceLocator
    return ServiceLocator.get("project")


@bp.route("", methods=["GET"])
@bp.route("/", methods=["GET"])
def list_projects():
    limit, err = parse_int_arg("limit", 50, min_val=1, max_val=500)
    if err:
        return fail(err, 400)
    status = request.args.get("status", "")
    try:
        return ok(_service().get_projects(limit=limit, status=status))
    except Exception:
        logger.exception("获取项目列表失败")
        return fail("获取项目列表失败", 500)


@bp.route("/<int:pid>", methods=["GET"])
def get_one(pid: int):
    try:
        data = _service().get_project(pid)
        if data is None:
            return fail("项目不存在", 404)
        return ok(data)
    except Exception:
        logger.exception("获取项目失败")
        return fail("获取项目失败", 500)


@bp.route("", methods=["POST"])
@bp.route("/", methods=["POST"])
def create():
    data = request.get_json(silent=True) or {}
    try:
        result = _service().create_project(data)
        # Service 失败时返回 {"error": "..."}，需检查避免把错误当成功返回
        if not isinstance(result, dict) or "error" in result:
            logger.warning("创建项目失败: %s", result.get("error") if isinstance(result, dict) else "non-dict")
            return fail("创建项目失败")
        return ok({"id": result.get("id")})
    except Exception:
        logger.exception("创建项目失败")
        return fail("创建项目失败", 500)


@bp.route("/<int:pid>", methods=["PUT"])
def update(pid: int):
    data = request.get_json(silent=True) or {}
    try:
        return ok({"ok": _service().update_project(pid, data)})
    except Exception:
        logger.exception("更新项目失败")
        return fail("更新项目失败", 500)


@bp.route("/<int:pid>", methods=["DELETE"])
def delete(pid: int):
    try:
        return ok({"ok": _service().delete_project(pid)})
    except Exception:
        logger.exception("删除项目失败")
        return fail("删除项目失败", 500)


@bp.route("/<int:pid>/status", methods=["POST"])
def set_status(pid: int):
    data = request.get_json(silent=True) or {}
    status = data.get("status", "")
    if not status:
        return fail("status 不能为空")
    try:
        return ok({"ok": _service().set_status(pid, status)})
    except Exception:
        logger.exception("设置状态失败")
        return fail("设置状态失败", 500)


@bp.route("/<int:pid>/track", methods=["GET"])
def track(pid: int):
    try:
        data = _service().track_status(pid)
        if data is None:
            return fail("无法跟踪项目状态", 404)
        return ok(data)
    except Exception:
        logger.exception("跟踪状态失败")
        return fail("跟踪状态失败", 500)
