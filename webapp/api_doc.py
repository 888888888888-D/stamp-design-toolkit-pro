"""轻量 API 文档系统（自研，零依赖）

为 Flask 蓝图路由自动生成 OpenAPI 3.0 规范 + Swagger UI 浏览页。

设计原则（红线 5/7：向后兼容、扩展而非重写）：
- **零侵入**：``@api_doc`` 仅附加元数据到函数对象，不改变路由行为；
  未加装饰器的路由也会被自动收录（仅有路径/方法，无 summary）。
- **零新依赖**：不引入 marshmallow / flask-smorest，仅用 Flask 自身。
- **开发模式开启**：通过 ``API_DOC_ENABLED`` 配置项控制，默认开发启用，
  生产打包时关闭，避免暴露内部接口结构。

用法：
    from webapp.api_doc import api_doc

    @bp.route("/types", methods=["GET"])
    @api_doc(summary="获取计算类型列表", tags=["计算"])
    def get_types():
        ...

集成步骤：
1. ``create_app()`` 中调用 ``register_docs_routes(app, enabled=True)``
2. 访问 ``/api/docs`` 查看 Swagger UI
3. 访问 ``/api/openapi.json`` 获取原始 OpenAPI 3.0 JSON
"""

from __future__ import annotations

import os
import re
import sys
from collections import OrderedDict
from typing import Any, Callable, Optional

from flask import Blueprint, Flask, current_app, jsonify, render_template_string


# ------------------------------------------------------------------
# 元数据收集
# ------------------------------------------------------------------

# 装饰器写入函数对象的属性名
_META_ATTR = "_api_doc_meta"


def api_doc(
    *,
    summary: str = "",
    description: str = "",
    tags: Optional[list] = None,
    params: Optional[dict] = None,
    responses: Optional[dict] = None,
    deprecated: bool = False,
) -> Callable:
    """声明式 API 文档装饰器（零运行时开销）。

    参数：
        summary: 端点一句话描述（建议 <= 80 字符）。
        description: 详细说明（支持 CommonMark）。
        tags: 分组标签列表（如 ["计算"]、["材料"]）。
        params: 路径/查询参数文档。形如：
            ``{"limit": {"in": "query", "type": "integer", "default": 50,
                         "description": "返回数量上限"}}``
        responses: 响应文档。形如：
            ``{"200": {"description": "成功"}, "404": {"description": "未找到"}}``
            未提供时自动填充 200/400/500。
        deprecated: 标记为已废弃（Swagger UI 会显示删除线）。

    Returns:
        原函数（已附加 ``_api_doc_meta`` 属性）。
    """
    def decorator(func: Callable) -> Callable:
        # 运算符优先级修正：显式括号确保 summary 优先用参数，否则取 docstring 首行
        doc_first_line = (func.__doc__.strip().splitlines()[0]
                         if func.__doc__ else "")
        doc_full = (func.__doc__.strip() if func.__doc__ else "")
        meta = {
            "summary": summary or doc_first_line,
            "description": description or doc_full,
            "tags": tags or [],
            "params": params or {},
            "responses": responses or {},
            "deprecated": deprecated,
        }
        setattr(func, _META_ATTR, meta)
        return func
    return decorator


def _get_meta(func: Callable) -> dict:
    """读取函数上的文档元数据（未装饰返回空 dict）"""
    return getattr(func, _META_ATTR, {}) or {}


# ------------------------------------------------------------------
# 路由扫描
# ------------------------------------------------------------------

# Flask 路由变量名 → OpenAPI 参数类型映射
# 路由形如 /api/material/<int:material_id> → 提取 material_id (integer)
_PARAM_RE = re.compile(r"<(?:int:|float:|string:|path:)?([A-Za-z_][A-Za-z0-9_]*)>")


def _extract_path_params(rule: str) -> list:
    """从 Flask 路由规则提取路径参数（按声明顺序）"""
    params = []
    for name in _PARAM_RE.findall(rule):
        params.append({
            "name": name,
            "in": "path",
            "required": True,
            "schema": {"type": "string"},  # 默认 string，可被装饰器 params 覆盖
        })
    return params


def _normalize_path(rule: str) -> str:
    """Flask 路由规则 → OpenAPI 路径

    示例：
        /api/material/<int:material_id>  →  /api/material/{material_id}
        /api/quotation/<int:qid>/submit  →  /api/quotation/{qid}/submit
    """
    def repl(m):
        # m.group(1) 是完整匹配 <int:material_id>，group(2) 是变量名
        return "{" + m.group(2) + "}"

    return re.sub(
        r"<(int:|float:|string:|path:)?([A-Za-z_][A-Za-z0-9_]*)>",
        repl,
        rule,
    )


def _default_responses(success_desc: str = "成功") -> dict:
    """生成默认响应文档"""
    return {
        "200": {"description": success_desc},
        "400": {"description": "请求参数错误"},
        "500": {"description": "服务器内部错误"},
    }


# ------------------------------------------------------------------
# OpenAPI 3.0 规范生成
# ------------------------------------------------------------------

# 应用元数据（标题、版本等）
APP_META = {
    "title": "模具冲压设计辅助工具 API",
    "version": "1.0.0",
    "description": (
        "工业级冲压模具设计辅助工具后端 API。"
        "涵盖计算、材料、报价、图纸、AI、CAD 等 11 个业务模块。"
        "\n\n## 通用响应格式\n\n"
        "所有响应均为 JSON：\n\n"
        "```json\n"
        '{"success": true, "data": <业务数据>, "error": null}\n'
        "```\n\n"
        "失败响应：\n\n"
        "```json\n"
        '{"success": false, "data": null, "error": "错误描述"}\n'
        "```\n\n"
        "## 认证\n\n"
        "登录后通过 ``Authorization: Bearer <token>`` 携带 token。"
    ),
}


def collect_operations(app: Flask) -> "OrderedDict[str, OrderedDict]":
    """扫描 Flask app 的所有路由，生成 OpenAPI ``paths`` 字典

    Returns:
        ``OrderedDict`` 形如：
            ``{"/api/calc/types": {"get": {operation}}, ...}``
    """
    paths: "OrderedDict[str, OrderedDict]" = OrderedDict()

    for rule in app.url_map.iter_rules():
        endpoint = rule.endpoint
        if endpoint == "static" or endpoint.startswith("docs."):
            continue  # 跳过静态资源与文档自身

        # 取视图函数
        view_func = app.view_functions.get(endpoint)
        if view_func is None:
            continue

        # 跳过首页、favicon 等非 API 路由
        path = _normalize_path(rule.rule)
        if not path.startswith("/api/"):
            continue

        meta = _get_meta(view_func)
        # 蓝图名作为默认 tag
        blueprint_name = (rule.endpoint.split(".", 1)[0]
                         if "." in rule.endpoint else "default")
        tags = meta.get("tags") or [_blueprint_tag(blueprint_name)]

        # 未装饰时，自动从函数 docstring 提取首行作为 summary
        # （保持装饰器优先级最高；docstring 是兜底）
        if not meta:
            docstring = (view_func.__doc__ or "").strip()
            if docstring:
                first_line = docstring.splitlines()[0].strip()
                meta = {
                    "summary": first_line,
                    "description": docstring,
                    "tags": tags,
                    "params": {},
                    "responses": {},
                    "deprecated": False,
                }

        methods_meta = meta.get("responses") or _default_responses()

        for method in sorted(rule.methods - {"HEAD", "OPTIONS"}):
            method_lower = method.lower()
            operation: dict = {
                "tags": tags,
                "summary": meta.get("summary", ""),
                "description": meta.get("description", ""),
                "operationId": f"{method_lower}_{endpoint.replace('.', '_')}",
                "responses": methods_meta,
            }
            if meta.get("deprecated"):
                operation["deprecated"] = True

            # 参数：先路径参数，再装饰器声明的 query/header 参数
            parameters = _extract_path_params(rule.rule)
            for name, pmeta in meta.get("params", {}).items():
                if any(p["name"] == name for p in parameters):
                    # 装饰器覆盖路径参数的类型描述
                    for p in parameters:
                        if p["name"] == name:
                            p.update(pmeta)
                            break
                else:
                    parameters.append({"name": name, **pmeta})
            if parameters:
                operation["parameters"] = parameters

            # 请求体（POST/PUT 默认 JSON）
            if method in {"POST", "PUT", "PATCH"}:
                operation["requestBody"] = {
                    "required": False,
                    "content": {
                        "application/json": {
                            "schema": {"type": "object", "additionalProperties": True}
                        }
                    },
                }

            paths.setdefault(path, OrderedDict())[method_lower] = operation

    # 按 path 字母序排序输出（提升可读性）
    sorted_paths = OrderedDict(sorted(paths.items()))
    return sorted_paths


def _blueprint_tag(bp_name: str) -> str:
    """蓝图名 → 中文友好 tag 名"""
    tag_map = {
        "calc": "计算",
        "material": "材料",
        "quotation": "报价",
        "project": "项目",
        "drawing": "图纸",
        "ai": "AI",
        "system": "系统",
        "statistics": "统计",
        "history": "历史",
        "cad": "CAD",
        "nav": "导航",
        "pages": "页面",
    }
    return tag_map.get(bp_name, bp_name.capitalize())


def generate_openapi_spec(app: Flask) -> dict:
    """生成完整的 OpenAPI 3.0.3 规范 dict"""
    paths = collect_operations(app)

    # 收集所有 tags（去重保序）
    seen = []
    for path, methods in paths.items():
        for method, op in methods.items():
            for tag in op.get("tags", []):
                if tag not in seen:
                    seen.append(tag)
    tags = [{"name": t} for t in seen]

    return {
        "openapi": "3.0.3",
        "info": {
            "title": APP_META["title"],
            "version": APP_META["version"],
            "description": APP_META["description"],
        },
        "servers": [
            {"url": "/", "description": "当前服务器"},
        ],
        "tags": tags,
        "paths": paths,
        "components": {
            "schemas": _common_schemas(),
        },
    }


def _common_schemas() -> dict:
    """通用响应 Schema（描述性，不强制序列化）"""
    return {
        "SuccessResponse": {
            "type": "object",
            "properties": {
                "success": {"type": "boolean", "example": True},
                "data": {"description": "业务数据（结构因接口而异）"},
                "error": {"type": "string", "nullable": True, "example": None},
            },
            "required": ["success", "data", "error"],
        },
        "ErrorResponse": {
            "type": "object",
            "properties": {
                "success": {"type": "boolean", "example": False},
                "data": {"nullable": True, "example": None},
                "error": {"type": "string", "example": "请求参数错误"},
            },
            "required": ["success", "data", "error"],
        },
    }


# ------------------------------------------------------------------
# 路由注册（Swagger UI + OpenAPI JSON）
# ------------------------------------------------------------------

# Swagger UI HTML（使用 CDN 引入，避免打包静态资源）
_SWAGGER_UI_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <title>{{ title }}</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css">
  <style>
    html { box-sizing: border-box; overflow: -moz-scrollbars-vertical; overflow-y: scroll; }
    *, *:before, *:after { box-sizing: inherit; }
    body { margin: 0; background: #fafafa; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; }
    .topbar { background: #1890ff; color: white; padding: 12px 20px; font-size: 16px; font-weight: 500; }
    .topbar .hint { font-size: 12px; opacity: 0.85; margin-left: 12px; }
  </style>
</head>
<body>
  <div class="topbar">
    模具冲压设计辅助工具 API 文档
    <span class="hint">仅在开发模式启用，生产环境自动关闭</span>
  </div>
  <div id="swagger-ui"></div>
  <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
  <script>
    window.onload = function() {
      window.ui = SwaggerUIBundle({
        url: "{{ spec_url }}",
        dom_id: "#swagger-ui",
        deepLinking: true,
        presets: [SwaggerUIBundle.presets.apis],
        layout: "BaseLayout",
        defaultModelsExpandDepth: 1,
        defaultModelExpandDepth: 2,
        docExpansion: "list",
        filter: true,
        tryItOutEnabled: false,  // 桌面应用场景默认不开启 Try it out（避免误触发计算）
        supportedSubmitMethods: ["get"],  // 仅允许 GET 方法在线测试
      });
    };
  </script>
</body>
</html>
"""


def _default_enabled() -> bool:
    """默认是否启用 API 文档

    启用条件（任一即可，按优先级判断）：
      1. 环境变量 ``API_DOC_ENABLED=1``（显式启用）
      2. Flask config ``API_DOC_ENABLED=True``
      3. 开发环境（``sys.frozen`` 不存在）+ Flask DEBUG 模式

    禁用条件：
      - PyInstaller 打包环境（``sys.frozen=True``）默认关闭
      - 环境变量 ``API_DOC_ENABLED=0`` 显式关闭
    """
    # 1. 环境变量显式控制（最高优先级）
    env_val = os.environ.get("API_DOC_ENABLED", "").strip().lower()
    if env_val in ("1", "true", "yes", "on"):
        return True
    if env_val in ("0", "false", "no", "off"):
        return False
    # 2. 打包环境默认关闭
    if getattr(sys, "frozen", False):
        return False
    # 3. 开发环境：默认启用
    return True


def register_docs_routes(app: Flask, enabled: Optional[bool] = None) -> None:
    """注册 API 文档路由（仅开发模式）

    注册两个路由：
      - ``/api/docs``         → Swagger UI HTML
      - ``/api/openapi.json``  → OpenAPI 3.0 规范 JSON

    参数：
        enabled: 是否启用。
                 - ``None``（默认）：按优先级判断（环境变量 > app.config > frozen）
                 - ``True``/``False``：显式控制，覆盖其他配置
    """
    # 优先级：显式传参 > app.config > 默认判断
    if enabled is None:
        if "API_DOC_ENABLED" in app.config:
            enabled = bool(app.config["API_DOC_ENABLED"])
        else:
            enabled = _default_enabled()

    if not enabled:
        return

    @app.route("/api/docs")
    def docs_index():
        return render_template_string(
            _SWAGGER_UI_HTML,
            title=APP_META["title"],
            spec_url="/api/openapi.json",
        )

    @app.route("/api/openapi.json")
    def docs_spec():
        spec = generate_openapi_spec(current_app._get_current_object())
        return jsonify(spec)


def is_docs_enabled(app: Flask) -> bool:
    """判断当前应用是否启用了 API 文档"""
    if "API_DOC_ENABLED" in app.config:
        return bool(app.config["API_DOC_ENABLED"])
    return _default_enabled()
