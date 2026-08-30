"""系统管理蓝图 —— /api/system/*

封装 SystemService：参数/日志/备份/导出/报告/通知/审核/认证

安全加固（Sprint 0）：
  - P0-A1: 修复登录恒真 bug（success 是 dict，不能用 `if not success`）
  - P0-A6: 错误响应不再透传 {e}，仅 logger.exception 记录细节
  - P0-B1: /export 接口服务端生成安全路径，拒绝用户 file_path
"""

from __future__ import annotations

import os
import uuid

from flask import Blueprint, request

from core.app_paths import get_user_data_dir
from core.logger import logger
from webapp.auth_decorator import require_permission
from webapp.response import fail, ok, parse_int_arg

bp = Blueprint("system", __name__)


def _service():
    from app.mvvm.services import ServiceLocator
    return ServiceLocator.get("system")


# ------------------------------------------------------------------
# 系统参数
# ------------------------------------------------------------------
@bp.route("/params", methods=["GET"])
def get_params():
    try:
        return ok(_service().get_system_params())
    except Exception:
        logger.exception("获取系统参数失败")
        return fail("获取系统参数失败", 500)


@bp.route("/params", methods=["PUT"])
@require_permission()
def update_params():
    data = request.get_json(silent=True) or {}
    try:
        return ok({"ok": _service().update_system_params(data)})
    except Exception:
        logger.exception("更新系统参数失败")
        return fail("更新系统参数失败", 500)


# ------------------------------------------------------------------
# 操作日志
# ------------------------------------------------------------------
@bp.route("/logs", methods=["GET"])
def get_logs():
    limit, err = parse_int_arg("limit", 100, min_val=1, max_val=1000)
    if err:
        return fail(err, 400)
    level = request.args.get("level", "")
    try:
        return ok(_service().get_logs(limit=limit, level=level))
    except Exception:
        logger.exception("获取日志失败")
        return fail("获取日志失败", 500)


@bp.route("/logs", methods=["DELETE"])
@require_permission()
def clear_logs():
    try:
        return ok({"ok": _service().clear_logs()})
    except Exception:
        logger.exception("清理日志失败")
        return fail("清理日志失败", 500)


# ------------------------------------------------------------------
# 备份
# ------------------------------------------------------------------
@bp.route("/backup", methods=["POST"])
@require_permission()
def backup():
    data = request.get_json(silent=True) or {}
    dest_dir = data.get("dest_dir", "")
    try:
        path = _service().backup(dest_dir)
        if not path:
            return fail("备份失败")
        return ok({"path": path})
    except Exception:
        logger.exception("备份失败")
        return fail("备份失败", 500)


@bp.route("/restore", methods=["POST"])
@require_permission()
def restore():
    data = request.get_json(silent=True) or {}
    backup_path = data.get("backup_path", "")
    if not backup_path:
        return fail("backup_path 不能为空")
    try:
        return ok({"ok": _service().restore(backup_path)})
    except Exception:
        logger.exception("恢复备份失败")
        return fail("恢复备份失败", 500)


@bp.route("/backups", methods=["GET"])
def list_backups():
    try:
        return ok(_service().list_backups())
    except Exception:
        logger.exception("获取备份列表失败")
        return fail("获取备份列表失败", 500)


@bp.route("/backups/<int:bid>", methods=["DELETE"])
@require_permission()
def delete_backup(bid: int):
    try:
        return ok({"ok": _service().delete_backup(bid)})
    except Exception:
        logger.exception("删除备份失败")
        return fail("删除备份失败", 500)


# ------------------------------------------------------------------
# 导出
# ------------------------------------------------------------------
# 允许的导出格式与扩展名映射
_EXPORT_EXT_MAP = {
    "excel": ".xlsx",
    "pdf": ".pdf",
    "word": ".docx",
    "json": ".json",
}


@bp.route("/export", methods=["POST"])
@require_permission()
def export():
    """导出数据到文件

    安全加固（P0-B1）：
      原实现 `file_path = data.get("file_path", "")` 用户完全可控，
      可向任意路径写入任意内容（覆盖系统文件/.secret_key 等）。
      现改为服务端在 %APPDATA%/StampDesignToolkit/exports/ 下生成安全路径，
      忽略用户传入的 file_path，返回实际保存路径供前端下载。
    """
    data = request.get_json(silent=True) or {}
    payload = data.get("data")
    fmt = data.get("format", "excel")

    # 服务端生成安全路径，拒绝用户 file_path
    ext = _EXPORT_EXT_MAP.get(fmt, ".xlsx")
    export_dir = os.path.join(get_user_data_dir(), "exports")
    try:
        os.makedirs(export_dir, exist_ok=True)
    except OSError:
        logger.exception("创建导出目录失败")
        return fail("导出失败：无法创建导出目录", 500)

    file_path = os.path.join(export_dir, f"export_{uuid.uuid4().hex}{ext}")
    try:
        ok_result = _service().export(payload, file_path, fmt)
        return ok({"ok": ok_result, "path": file_path})
    except Exception:
        logger.exception("导出失败")
        return fail("导出失败", 500)


# ------------------------------------------------------------------
# 报告
# ------------------------------------------------------------------
@bp.route("/report", methods=["POST"])
@require_permission()
def report():
    data = request.get_json(silent=True) or {}
    report_type = data.get("report_type", "")
    params = data.get("params", {})
    if not report_type:
        return fail("report_type 不能为空")
    try:
        path = _service().generate_report(report_type, params)
        if not path:
            return fail("生成报告失败")
        return ok({"path": path})
    except Exception:
        logger.exception("生成报告失败")
        return fail("生成报告失败", 500)


# ------------------------------------------------------------------
# 通知
# ------------------------------------------------------------------
@bp.route("/notifications", methods=["GET"])
def get_notifications():
    limit, err = parse_int_arg("limit", 50, min_val=1, max_val=500)
    if err:
        return fail(err, 400)
    unread_only = request.args.get("unread_only", "false").lower() == "true"
    try:
        return ok(_service().get_notifications(limit=limit, unread_only=unread_only))
    except Exception:
        logger.exception("获取通知失败")
        return fail("获取通知失败", 500)


@bp.route("/notifications/unread-count", methods=["GET"])
def unread_count():
    try:
        return ok({"count": _service().get_unread_count()})
    except Exception:
        logger.exception("获取未读数失败")
        return fail("获取未读数失败", 500)


@bp.route("/notifications/<int:nid>/read", methods=["POST"])
def mark_read(nid: int):
    try:
        return ok({"ok": _service().mark_read(nid)})
    except Exception:
        logger.exception("标记已读失败")
        return fail("标记已读失败", 500)


@bp.route("/notifications/send", methods=["POST"])
@require_permission()
def send_notification():
    data = request.get_json(silent=True) or {}
    title = data.get("title", "")
    content = data.get("content", "")
    ntype = data.get("type", "info")
    if not title:
        return fail("title 不能为空")
    try:
        return ok({"ok": _service().send_notification(title, content, ntype)})
    except Exception:
        logger.exception("发送通知失败")
        return fail("发送通知失败", 500)


# ------------------------------------------------------------------
# 审核
# ------------------------------------------------------------------
@bp.route("/review/submit", methods=["POST"])
@require_permission()
def review_submit():
    data = request.get_json(silent=True) or {}
    item_type = data.get("item_type", "")
    item_id = data.get("item_id")
    comment = data.get("comment", "")
    if not item_type or item_id is None:
        return fail("item_type 和 item_id 不能为空")
    try:
        return ok({"ok": _service().submit_for_review(item_type, int(item_id), comment)})
    except Exception:
        logger.exception("提交审核失败")
        return fail("提交审核失败", 500)


@bp.route("/review/<int:rid>/approve", methods=["POST"])
@require_permission()
def review_approve(rid: int):
    data = request.get_json(silent=True) or {}
    comment = data.get("comment", "")
    try:
        return ok({"ok": _service().approve(rid, comment)})
    except Exception:
        logger.exception("审核通过失败")
        return fail("审核通过失败", 500)


@bp.route("/review/<int:rid>/reject", methods=["POST"])
@require_permission()
def review_reject(rid: int):
    data = request.get_json(silent=True) or {}
    reason = data.get("reason", "")
    try:
        return ok({"ok": _service().reject(rid, reason)})
    except Exception:
        logger.exception("驳回失败")
        return fail("驳回失败", 500)


# ------------------------------------------------------------------
# 认证
# ------------------------------------------------------------------
@bp.route("/auth/login", methods=["POST"])
def login():
    """用户登录

    修正 P0-A1：
      原代码 `success = _service().login(username, password)` 后 `if not success:`，
      但 Service 返回的是 dict（如 {"error": "用户名或密码错误"}），
      Python 中任何非空 dict 都是 truthy，导致错误密码也能登录成功。
      现改为检查 result.get("success") 字段。

    Sprint 1 改进：
      登录成功返回 ``token``，客户端在后续请求中通过
      ``Authorization: Bearer <token>`` 携带，用于 token 化 session 校验。
    """
    data = request.get_json(silent=True) or {}
    username = data.get("username", "")
    password = data.get("password", "")
    if not username or not password:
        return fail("用户名和密码不能为空")
    try:
        result = _service().login(username, password)
        # Service 返回 dict：成功含 "success": True，失败含 "error"
        if not isinstance(result, dict) or not result.get("success"):
            err_msg = (result.get("error", "用户名或密码错误")
                       if isinstance(result, dict) else "登录失败")
            # 账户锁定返回 423 Locked，其他认证失败返回 401
            status = 423 if (isinstance(result, dict) and result.get("locked")) else 401
            return fail(err_msg, status)
        return ok({
            "user": result.get("user"),
            "token": result.get("token")
        })
    except Exception:
        logger.exception("登录异常")
        return fail("登录失败", 500)


@bp.route("/auth/logout", methods=["POST"])
def logout():
    """登出

    Sprint 1 改进：
      从 ``Authorization: Bearer <token>`` 提取 token，传递给 Service
      使该 token 立即失效（从内存 session 表中删除）。
    """
    try:
        auth_header = request.headers.get("Authorization", "")
        token = auth_header[7:].strip() if auth_header.startswith("Bearer ") else None
        _service().logout(token)
        return ok({"ok": True})
    except Exception:
        logger.exception("登出失败")
        return fail("登出失败", 500)


@bp.route("/auth/permission", methods=["GET"])
def check_permission():
    """权限检查（基于请求头 Bearer token 解析用户）"""
    perm = request.args.get("perm", "")
    auth_header = request.headers.get("Authorization", "")
    token = auth_header[7:].strip() if auth_header.startswith("Bearer ") else None
    try:
        return ok({"granted": _service().check_permission(perm, token)})
    except Exception:
        logger.exception("权限检查失败")
        return fail("权限检查失败", 500)
