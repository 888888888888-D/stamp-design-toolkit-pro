"""Flask 服务器（后台线程）

使用 werkzeug.make_server 启动，port=0 让 OS 分配空闲端口，
避免端口冲突；shutdown() 方法用于 PyWebView 关闭时清理。

安全加固（Sprint 0）：
  - P0-A4 衍生：强制绑定 127.0.0.1，忽略外部传入的非本机 host，
    防止意外暴露到局域网（如 host="0.0.0.0" 会让同网段设备可访问
    本机 Flask API，结合认证缺陷构成完整攻击链）。
"""

from __future__ import annotations

import threading

from werkzeug.serving import make_server

# 允许的 host 白名单（仅本机）
_ALLOWED_HOSTS = {"127.0.0.1", "localhost"}


class FlaskServer:
    """Flask 后台服务器（强制绑定 127.0.0.1，不对外暴露）"""

    def __init__(self, app, host: str = "127.0.0.1", port: int = 0):
        # 安全加固：强制绑定本机，防止对外暴露
        if host not in _ALLOWED_HOSTS:
            host = "127.0.0.1"
        self._server = make_server(host, port, app, threaded=True)
        self._ctx = app.app_context()
        self._ctx.push()
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    @property
    def port(self) -> int:
        return self._server.port

    @property
    def host(self) -> str:
        return self._server.host

    def start(self) -> None:
        self._thread.start()

    def shutdown(self) -> None:
        try:
            self._server.shutdown()
        except Exception:
            pass
        try:
            self._ctx.pop()
        except Exception:
            pass
