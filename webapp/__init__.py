"""Flask 应用工厂 —— Web 桌面版后端 API 层

职责：
  1. 创建 Flask app
  2. 注册 ServiceLocator 默认服务（等价原 main.py 的 MVVM 注册）
  3. 注册 11 个 API 蓝图
  4. 注册错误处理器
  5. 暴露首页路由（渲染 web/templates/index.html）
  6. 注入静态资源版本号指纹（任务四：避免浏览器缓存过期资源）
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from flask import Flask, Response, jsonify, render_template, request

from core.app_paths import get_app_root
from core.logger import logger, set_request_id, get_request_id, clear_request_id, apply_log_config


def _load_build_manifest() -> dict:
    """加载构建清单（build-manifest.json）

   清单由 ``python tools/build_frontend.py [--prod]`` 生成，包含：
      - ``mode``: "dev" / "prod"
      - ``use_bundle``: 是否启用 bundle
      - ``fingerprints``: dict[relative_path, hash]，用于 ?v=xxx 缓存破坏

    缺失时返回安全默认值（dev 模式 + 空指纹），保证应用始终可启动。
    """
    manifest_path = Path(get_app_root()) / "web" / "static" / "build-manifest.json"
    if not manifest_path.exists():
        return {"mode": "dev", "use_bundle": False, "fingerprints": {}}
    try:
        return json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as e:
        logger.warning(f"build-manifest.json 解析失败（退化为 dev 模式）: {e}")
        return {"mode": "dev", "use_bundle": False, "fingerprints": {}}


def _resolve_frontend_mode() -> str:
    """解析前端模式：优先环境变量 FRONTEND_MODE，其次读 manifest，默认 dev"""
    env_mode = os.environ.get("FRONTEND_MODE", "").strip().lower()
    if env_mode in ("dev", "prod"):
        return env_mode
    return _load_build_manifest().get("mode", "dev")


def _register_static_version_processor(app: Flask) -> None:
    """注册 context_processor 注入静态资源版本号

    模板内可用：
      - ``{{ use_bundle }}``：bool，是否使用合并后的 bundle
      - ``{{ static_version }}``：str，全局版本号（fallback）
      - ``{{ fp('css/tokens.css') }}``：str，指定资源的指纹版本号

    用法示例：
      ``<link rel="stylesheet" href="/static/css/tokens.css?v={{ fp('css/tokens.css') }}">``
      ``{% if use_bundle %}<link rel="stylesheet" href="/static/css/production.bundle.css?v={{ fp('css/production.bundle.css') }}">{% endif %}``
    """
    manifest = _load_build_manifest()
    frontend_mode = _resolve_frontend_mode()
    use_bundle = (frontend_mode == "prod") and manifest.get("use_bundle", False)
    fingerprints: dict = manifest.get("fingerprints", {})
    # 全局版本号 fallback：使用 manifest 的 generated_at 或固定值
    static_version = manifest.get("generated_at", "1").replace(":", "").replace("-", "")[:14] or "1"

    @app.context_processor
    def inject_static_version():
        def fp(path: str) -> str:
            """返回指定静态资源的指纹版本号

            :param path: 相对 web/static/ 的路径，如 'css/tokens.css' / 'js/lib/chart.min.js'
            :return: 指纹字符串（如 '044d82d5'），未找到时返回全局版本号
            """
            return fingerprints.get(path, static_version)

        return {
            "use_bundle": use_bundle,
            "static_version": static_version,
            "fp": fp,
        }


def _register_request_id_middleware(app: Flask) -> None:
    """任务五：请求 ID 追踪中间件

    每个 HTTP 请求自动生成 12 位短 UUID，写入 contextvars，
    贯穿整个请求生命周期的日志都带上 request_id，便于排查单请求流程。

    功能：
      - before_request：生成或读取客户端传入的 X-Request-ID
      - after_request：响应头返回 X-Request-ID（便于客户端关联日志）
      - 请求结束清理上下文（避免线程复用时残留）
      - 静态资源请求（/static/）跳过日志，避免噪音
    """
    @app.before_request
    def _inject_request_id():
        # 优先使用客户端传入的 X-Request-ID（便于跨服务追踪）
        req_id = request.headers.get("X-Request-ID", "").strip()
        set_request_id(req_id)

    @app.after_request
    def _response_request_id(response):
        response.headers["X-Request-ID"] = get_request_id()
        return response


def create_app() -> Flask:
    """创建并配置 Flask 应用"""
    template_dir = os.path.join(get_app_root(), "web", "templates")
    static_dir = os.path.join(get_app_root(), "web", "static")

    app = Flask(
        __name__,
        template_folder=template_dir,
        static_folder=static_dir,
        static_url_path="/static",
    )
    app.config["JSON_AS_ASCII"] = False  # 中文不转义
    app.config["MAX_CONTENT_LENGTH"] = 256 * 1024 * 1024  # 上传上限 256MB
    # 开发期模板自动重载:便于修改 HTML 后浏览器刷新即可看到效果(无需重启 Flask)
    app.config["TEMPLATES_AUTO_RELOAD"] = True

    # 1. 注册默认服务（与原 main.py 一致）
    try:
        from app.mvvm.services import register_default_services
        register_default_services()
        logger.info("Flask: 默认服务已注册")
    except Exception as e:
        logger.error(f"Flask: 注册默认服务失败: {e}")

    # 2. 安装 CORS
    from webapp.cors import install_cors
    install_cors(app)

    # 3. 注册蓝图
    from webapp.api import register_blueprints
    register_blueprints(app)

    # 4. 错误处理器
    _register_error_handlers(app)

    # 5. API 文档（仅开发模式启用，打包环境自动关闭）
    #    访问 /api/docs 查看 Swagger UI，/api/openapi.json 获取规范
    from webapp.api_doc import register_docs_routes
    register_docs_routes(app)

    # 6. 任务四：注入静态资源版本号（dev/prod 模式切换 + 指纹防缓存）
    _register_static_version_processor(app)

    # 7. 任务五：请求 ID 追踪中间件（before_request 注入 + 响应头返回）
    _register_request_id_middleware(app)

    # 7.5 任务五：从 config.json 应用日志配置（运行时可调整级别）
    try:
        from core.config_manager import ConfigManager
        apply_log_config(ConfigManager().as_dict())
        logger.info("Flask: 日志配置已从 config.json 应用")
    except Exception as e:
        logger.warning(f"Flask: 应用日志配置失败（使用默认）: {e}")

    # 8. 首页
    @app.route("/")
    def index():
        return render_template("index.html")

    # 8. favicon（返回空图标避免 405，加 Cache-Control 避免每次导航都重复请求）
    @app.route("/favicon.ico")
    def favicon():
        resp = Response(status=204)
        resp.headers['Cache-Control'] = 'public, max-age=86400'
        return resp

    logger.info(f"Flask 应用创建完成（前端模式：{_resolve_frontend_mode()}）")
    return app


def _register_error_handlers(app: Flask) -> None:
    """注册全局错误处理器"""
    from webapp.response import fail

    @app.errorhandler(400)
    def bad_request(e):
        # BadRequest 的 description 是请求层信息（如参数缺失），可对外展示
        return fail(f"请求参数错误: {e.description}", 400)

    @app.errorhandler(404)
    def not_found(e):
        return fail("资源不存在", 404)

    @app.errorhandler(405)
    def method_not_allowed(e):
        return fail("方法不允许", 405)

    @app.errorhandler(413)
    def too_large(e):
        return fail("上传文件过大", 413)

    @app.errorhandler(500)
    def server_error(e):
        # 修正 P0-A6：不向客户端透传 Exception 详情（含堆栈/文件路径/SQL），
        # 仅写入服务端日志
        logger.exception("服务器内部错误")
        return fail("服务器内部错误，请联系管理员", 500)

    @app.errorhandler(Exception)
    def handle_exception(e):
        # 修正 P0-A6：未捕获异常同样不透传
        logger.exception("API 未捕获异常")
        return fail("服务器内部错误，请联系管理员", 500)
