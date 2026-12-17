"""轻量 CORS 中间件（零依赖）

PyWebView 加载 http://127.0.0.1:port/ 同源。
CORS 仅允许本机来源，防止远程网页调用桌面 API。

安全加固（Sprint 0）：
  - P0-A4：原 `Access-Control-Allow-Origin: *` 允许任意网站向本机 Flask
    发起带 Authorization 头的请求，是攻击链入口。现改为白名单模式，
    仅允许本机来源（127.0.0.1 / localhost / PyWebView 的 null origin）。
  - 同时补充安全响应头（nosniff / X-Frame-Options / Referrer-Policy）。
"""

from __future__ import annotations

from flask import Flask, Response, request


def _is_allowed_origin(origin: str) -> bool:
    """仅允许本机来源（含 PyWebView 的 null origin）"""
    if not origin:
        return False
    if origin == "null":
        # PyWebView iframe 场景 Origin 为 "null"
        return True
    return (origin.startswith("http://127.0.0.1:")
            or origin.startswith("http://localhost:")
            or origin == "http://127.0.0.1"
            or origin == "http://localhost")


def install_cors(app: Flask) -> None:
    """为 app 安装 CORS 头（仅允许本机来源）"""

    @app.before_request
    def _handle_preflight():
        if request.method == "OPTIONS":
            origin = request.headers.get("Origin", "")
            if _is_allowed_origin(origin):
                resp = Response("", status=204)
                resp.headers["Access-Control-Allow-Origin"] = origin
                resp.headers["Vary"] = "Origin"
                resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
                resp.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Requested-With"
                resp.headers["Access-Control-Max-Age"] = "600"
                resp.headers["X-Content-Type-Options"] = "nosniff"
                resp.headers["X-Frame-Options"] = "SAMEORIGIN"
                resp.headers["Referrer-Policy"] = "no-referrer"
                return resp
            return Response("", status=403)

    @app.after_request
    def _add_cors_headers(resp):
        origin = request.headers.get("Origin", "")
        if _is_allowed_origin(origin):
            resp.headers["Access-Control-Allow-Origin"] = origin
            resp.headers["Vary"] = "Origin"
            resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
            resp.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Requested-With"
            resp.headers["Access-Control-Max-Age"] = "600"

        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "SAMEORIGIN"
        resp.headers["Referrer-Policy"] = "no-referrer"

        if request.path.startswith("/static/") or request.path.startswith("/pages/"):
            resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            resp.headers["Pragma"] = "no-cache"
            resp.headers["Expires"] = "0"
        return resp
