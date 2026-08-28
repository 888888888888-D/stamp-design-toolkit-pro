"""图纸管理蓝图 —— /api/drawing/*

封装 DrawingService：上传/下载/预览/CRUD/版本/分类/格式

安全策略（Sprint 1）：
  - 上传校验链：扩展名白名单 + 文件名清洗 + 大小限制
  - 路径穿越防护：download/preview 的 file_path 必须位于 drawings_dir 内
  - 错误响应不泄露异常详情，仅记录到日志
"""

from __future__ import annotations

import os
import uuid

from flask import Blueprint, request, send_file, jsonify

from webapp.response import ok, fail, parse_int_arg
from core.app_paths import ensure_within_dir, get_drawings_dir, get_uploads_dir
from core.logger import logger

bp = Blueprint("drawing", __name__)

# 上传文件扩展名白名单（CAD 图纸 + 常见预览格式 + 压缩包）
_ALLOWED_UPLOAD_EXTS = {
    # CAD 原生格式
    ".dwg", ".dxf", ".step", ".stp", ".iges", ".igs",
    # 三维/通用
    ".pdf", ".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".svg",
    # 压缩包（批量导入用）
    ".zip",
}

# 单文件大小上限：100 MB
_MAX_UPLOAD_SIZE = 100 * 1024 * 1024


def _service():
    from app.mvvm.services import ServiceLocator
    return ServiceLocator.get("drawing")


def _sanitize_filename(name: str) -> str:
    """清洗上传文件名：去除路径分隔符、控制字符、Windows 保留字符，限制长度。"""
    if not name:
        return "upload.bin"
    # 仅取 basename，去除任何路径前缀（Windows/Unix 都处理）
    name = name.replace("\\", "/").split("/")[-1].strip()
    # 去除控制字符
    name = "".join(c for c in name if c.isprintable() and c not in "\x00\r\n\t")
    # 替换 Windows 保留字符：< > : " / \ | ? *
    for ch in '<>:"/\\|?*':
        name = name.replace(ch, "_")
    # 限制长度（保留扩展名）
    if len(name) > 180:
        root, ext = os.path.splitext(name)
        name = root[:180 - len(ext)] + ext
    return name or "upload.bin"


def _validate_upload(file) -> tuple:
    """校验上传文件：扩展名白名单 + 大小限制。

    Returns:
        (safe_filename, error_message)。校验通过时 error_message 为空字符串。
    """
    raw_name = file.filename or ""
    safe_name = _sanitize_filename(raw_name)

    # 扩展名校验（必须存在且在白名单内）
    ext = os.path.splitext(safe_name)[1].lower()
    if not ext or ext not in _ALLOWED_UPLOAD_EXTS:
        return safe_name, (
            f"不支持的文件类型: {ext or '无扩展名'}"
            f"（允许: dwg/dxf/step/iges/pdf/png/jpg/zip 等）"
        )

    # 大小校验：通过 content_length 提前判断，避免读入超大文件
    content_length = request.content_length or 0
    if content_length and content_length > _MAX_UPLOAD_SIZE * 1.5:
        return safe_name, (
            f"请求体过大，可能超过上传上限"
            f"（{_MAX_UPLOAD_SIZE // 1024 // 1024} MB）"
        )

    return safe_name, ""


def _save_upload(file) -> str:
    """保存上传文件到临时目录，返回路径。

    校验链：扩展名白名单 + 文件名清洗 + 大小限制（保存前后双重校验）。

    Raises:
        ValueError: 文件类型不允许或大小超限。
    """
    upload_dir = get_uploads_dir()
    safe_name, err = _validate_upload(file)
    if err:
        raise ValueError(err)
    temp_path = os.path.join(upload_dir, f"{uuid.uuid4().hex}_{safe_name}")
    file.save(temp_path)

    # 二次校验：保存后检查实际大小（content_length 可能不准或缺失）
    try:
        actual_size = os.path.getsize(temp_path)
        if actual_size > _MAX_UPLOAD_SIZE:
            try:
                os.remove(temp_path)
            except OSError:
                pass
            raise ValueError(
                f"文件过大: {actual_size / 1024 / 1024:.1f} MB"
                f"（上限 {_MAX_UPLOAD_SIZE // 1024 // 1024} MB）"
            )
    except OSError:
        pass

    return temp_path


# ------------------------------------------------------------------
# 列表/搜索/详情
# ------------------------------------------------------------------
@bp.route("", methods=["GET"])
@bp.route("/", methods=["GET"])
def list_drawings():
    limit, err = parse_int_arg("limit", 50, min_val=1, max_val=500)
    if err:
        return fail(err, 400)
    category = request.args.get("category", "")
    try:
        return ok(_service().get_drawings(limit=limit, category=category))
    except Exception:
        logger.exception("获取图纸列表失败")
        return fail("获取图纸列表失败", 500)


@bp.route("/search", methods=["GET"])
def search():
    keyword = request.args.get("keyword", "")
    try:
        return ok(_service().search_drawings(keyword))
    except Exception:
        logger.exception("搜索图纸失败")
        return fail("搜索图纸失败", 500)


@bp.route("/<int:did>", methods=["GET"])
def get_one(did: int):
    try:
        data = _service().get_drawing(did)
        if data is None:
            return fail("图纸不存在", 404)
        return ok(data)
    except Exception:
        logger.exception("获取图纸失败")
        return fail("获取图纸失败", 500)


@bp.route("/<int:did>", methods=["DELETE"])
def delete(did: int):
    try:
        return ok({"ok": _service().delete_drawing(did)})
    except Exception:
        logger.exception("删除图纸失败")
        return fail("删除图纸失败", 500)


# ------------------------------------------------------------------
# 上传/批量上传
# ------------------------------------------------------------------
@bp.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("file")
    if not file:
        return fail("未提供文件")
    try:
        temp_path = _save_upload(file)
    except ValueError as e:
        return fail(str(e))
    metadata = request.form.to_dict()
    try:
        new_id = _service().upload_drawing(temp_path, metadata)
        if new_id is None:
            return fail("上传图纸失败")
        return ok({"id": new_id})
    except Exception:
        logger.exception("上传图纸失败")
        return fail("上传图纸失败", 500)
    finally:
        try:
            if os.path.exists(temp_path):
                os.remove(temp_path)
        except OSError:
            pass


@bp.route("/batch-upload", methods=["POST"])
def batch_upload():
    """multipart 多文件，file 字段重复"""
    files = request.files.getlist("file")
    if not files:
        return fail("未提供文件")
    temp_paths = []
    try:
        for f in files:
            temp_paths.append(_save_upload(f))
    except ValueError as e:
        # 校验失败：清理已保存的临时文件
        for p in temp_paths:
            try:
                if os.path.exists(p):
                    os.remove(p)
            except OSError:
                pass
        return fail(str(e))
    try:
        ids = _service().batch_upload(temp_paths)
        return ok({"ids": ids})
    except Exception:
        logger.exception("批量上传失败")
        return fail("批量上传失败", 500)
    finally:
        for p in temp_paths:
            try:
                if os.path.exists(p):
                    os.remove(p)
            except OSError:
                pass


# ------------------------------------------------------------------
# 分类/版本
# ------------------------------------------------------------------
@bp.route("/<int:did>/classify", methods=["POST"])
def classify(did: int):
    try:
        category = _service().auto_classify(did)
        return ok({"category": category})
    except Exception:
        logger.exception("自动分类失败")
        return fail("自动分类失败", 500)


@bp.route("/<int:did>/version", methods=["POST"])
def add_version(did: int):
    file = request.files.get("file")
    if not file:
        return fail("未提供文件")
    try:
        temp_path = _save_upload(file)
    except ValueError as e:
        return fail(str(e))
    comment = request.form.get("comment", "")
    try:
        new_id = _service().add_version(did, temp_path, comment)
        if new_id is None:
            return fail("添加版本失败")
        return ok({"id": new_id})
    except Exception:
        logger.exception("添加版本失败")
        return fail("添加版本失败", 500)
    finally:
        try:
            if os.path.exists(temp_path):
                os.remove(temp_path)
        except OSError:
            pass


@bp.route("/<int:did>/versions", methods=["GET"])
def versions(did: int):
    try:
        return ok(_service().get_versions(did))
    except Exception:
        logger.exception("获取版本失败")
        return fail("获取版本失败", 500)


# ------------------------------------------------------------------
# 下载/预览
# ------------------------------------------------------------------
@bp.route("/<int:did>/download", methods=["GET"])
def download(did: int):
    try:
        info = _service().get_drawing(did)
        if not info:
            return fail("图纸不存在", 404)
        # 优先使用 file_path 字段；否则尝试 preview
        file_path = info.get("file_path") or info.get("path") or ""
        if not file_path:
            return fail("图纸文件路径为空", 404)
        # 路径穿越防护：file_path 必须严格位于 drawings_dir 内
        try:
            file_path = ensure_within_dir(file_path, get_drawings_dir())
        except ValueError:
            logger.warning(f"下载路径越界: did={did}, path={file_path!r}")
            return fail("图纸文件路径不合法", 400)
        if not os.path.exists(file_path):
            return fail("图纸文件不存在", 404)
        return send_file(file_path, as_attachment=True,
                         download_name=info.get("name", os.path.basename(file_path)))
    except Exception:
        logger.exception("下载图纸失败")
        return fail("下载失败", 500)


@bp.route("/<int:did>/preview", methods=["GET"])
def preview(did: int):
    try:
        preview_path = _service().preview_drawing(did)
        if not preview_path:
            return fail("预览图不存在", 404)
        # 路径穿越防护：preview_path 必须严格位于 drawings_dir 内
        try:
            preview_path = ensure_within_dir(preview_path, get_drawings_dir())
        except ValueError:
            logger.warning(f"预览路径越界: did={did}, path={preview_path!r}")
            return fail("预览图路径不合法", 400)
        if not os.path.exists(preview_path):
            return fail("预览图不存在", 404)
        # SVG 文件必须用纯 image/svg+xml 类型，带 charset 会导致浏览器 <img> 不渲染
        ext = os.path.splitext(preview_path)[1].lower()
        if ext == ".svg":
            from flask import Response
            with open(preview_path, "rb") as f:
                svg_data = f.read()
            resp = Response(svg_data, content_type="image/svg+xml; charset=utf-8")
            resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
            # 不设置 Content-Disposition，避免浏览器当做下载
            return resp
        return send_file(preview_path)
    except Exception:
        logger.exception("预览图纸失败")
        return fail("预览失败", 500)


# ------------------------------------------------------------------
# 辅助
# ------------------------------------------------------------------
@bp.route("/formats", methods=["GET"])
def formats():
    try:
        return ok(_service().get_supported_formats())
    except Exception:
        logger.exception("获取支持格式失败")
        return fail("获取支持格式失败", 500)


# ------------------------------------------------------------------
# DXF 转 3D STL
# ------------------------------------------------------------------
@bp.route("/<int:did>/to3d", methods=["POST"])
def to_3d(did: int):
    """将 DXF 图纸拉伸为 3D STL 模型

    Body (可选):
      thickness: 拉伸厚度 (mm)，不传则自动推断

    Returns:
      stl_path, stl_url, bounding_box, facet_count
    """
    data = request.get_json(silent=True) or {}
    thickness = data.get("thickness")
    if thickness is not None:
        try:
            thickness = float(thickness)
        except (ValueError, TypeError):
            return fail("thickness 必须为数字", 400)

    try:
        info = _service().get_drawing(did)
        if not info:
            return fail("图纸不存在", 404)

        fp = info.get("file_path", "")
        if not fp or not os.path.exists(fp):
            return fail("图纸文件不存在", 404)

        ext = os.path.splitext(fp)[1].lower()
        if ext not in (".dxf", ".dwg"):
            return fail(f"不支持的文件格式: {ext}，仅支持 DXF/DWG", 400)

        from backend.drawing_tools.dxf_to_3d import DxfTo3D
        result = DxfTo3D.extrude(fp, thickness=thickness)
        if not result.get("success"):
            return fail(result.get("error", "3D 转换失败"), 500)

        return ok(result)
    except Exception:
        logger.exception("DXF 转 3D 失败")
        return fail("DXF 转 3D 失败", 500)
