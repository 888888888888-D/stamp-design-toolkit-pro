"""PyWebView 桌面壳

职责：
  1. 单实例锁（绑定 127.0.0.1:52147）
  2. 启动 Flask 后台线程
  3. 创建 PyWebView 窗口（1280x800，最小 1024x600）
  4. 暴露 DesktopAPI 给 JS（原生文件对话框、全屏切换等）
  5. 退出时清理 Flask 与锁
"""

from __future__ import annotations

import os
import socket
import time
import urllib.request

from core.app_paths import get_app_root, get_user_data_dir
from core.logger import logger


# ==============================================================================
# 单实例锁
# ==============================================================================

class SingleInstance:
    """基于端口绑定的单实例锁"""

    LOCK_PORT = 52147

    def __init__(self):
        self._sock = None

    def acquire(self) -> bool:
        try:
            self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 0)
            self._sock.bind(("127.0.0.1", self.LOCK_PORT))
            self._sock.listen(1)
            return True
        except OSError:
            return False

    def release(self) -> None:
        if self._sock:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None


# ==============================================================================
# 暴露给 JS 的原生能力
# ==============================================================================

class DesktopAPI:
    """JS Bridge —— 通过 window.pywebview.api 调用"""

    def __init__(self, base_url: str = ""):
        # Flask 实际监听地址（含动态端口），用于补全相对路径
        # 例如 "http://127.0.0.1:57342"
        self._base_url = (base_url or "").rstrip("/")

    @staticmethod
    def _window():
        try:
            import webview
            return webview.windows[0] if webview.windows else None
        except Exception:
            return None

    def pick_open_path(self, title: str = "选择文件", filter: str = "*.*"):
        """打开文件对话框，返回选中文件路径"""
        try:
            import webview
            win = self._window()
            if win is None:
                return ""
            file_types = tuple(filter.split(";")) if ";" in filter else (filter,)
            result = win.create_file_dialog(
                webview.OPEN_DIALOG, allow_multiple=False, file_types=file_types
            )
            if result:
                return result[0] if isinstance(result, list) else result
            return ""
        except Exception as e:
            logger.warning(f"pick_open_path 失败: {e}")
            return ""

    def pick_save_path(self, title: str = "保存到", filter: str = "*.*"):
        """保存文件对话框，返回目标路径"""
        try:
            import webview
            win = self._window()
            if win is None:
                return ""
            file_types = tuple(filter.split(";")) if ";" in filter else (filter,)
            result = win.create_file_dialog(
                webview.SAVE_DIALOG, save_filename="", file_types=file_types
            )
            return result if result else ""
        except Exception as e:
            logger.warning(f"pick_save_path 失败: {e}")
            return ""

    def pick_folder(self, title: str = "选择目录"):
        """选择目录对话框"""
        try:
            import webview
            win = self._window()
            if win is None:
                return ""
            result = win.create_file_dialog(webview.FOLDER_DIALOG)
            if result:
                return result[0] if isinstance(result, list) else result
            return ""
        except Exception as e:
            logger.warning(f"pick_folder 失败: {e}")
            return ""

    def toggle_fullscreen(self):
        try:
            win = self._window()
            if win:
                win.toggle_fullscreen()
        except Exception as e:
            logger.warning(f"toggle_fullscreen 失败: {e}")

    def open_external(self, url: str):
        """在系统默认浏览器打开 URL（仅允许 http/https/mailto）

        安全加固（P0-B9）：
          原实现无 scheme 校验，可触发 file://（读取本地文件）、
          ms-msdt:（CVE-2022-30190 Follina）、javascript:（XSS）等危险协议。
          现改为白名单模式，仅允许 http/https/mailto。
        """
        try:
            from urllib.parse import urlparse
            # 无 scheme 的相对路径，先补全为本机 Flask URL（含实际端口）
            if "://" not in url and url.startswith("/"):
                if self._base_url:
                    url = f"{self._base_url}{url}"
                else:
                    url = f"http://127.0.0.1{url}"
            parsed = urlparse(url)
            scheme = parsed.scheme.lower()
            # 仅允许安全协议
            if scheme not in ("http", "https", "mailto"):
                logger.warning(f"拒绝打开非白名单协议 URL: scheme={scheme!r}, url={url[:100]}")
                return
            import webbrowser
            webbrowser.open(url)
        except Exception as e:
            logger.warning(f"open_external 失败: {e}")

    def get_user_data_dir(self) -> str:
        return get_user_data_dir()

    def get_app_version(self) -> str:
        try:
            import json
            version_path = os.path.join(get_app_root(), "version.json")
            if os.path.exists(version_path):
                with open(version_path, "r", encoding="utf-8") as f:
                    return json.load(f).get("version", "2.0.0")
        except Exception:
            pass
        return "2.0.0"


# ==============================================================================
# 启动桌面应用
# ==============================================================================

def _wait_for_server(url: str, timeout: float = 5.0) -> bool:
    """轮询等待 Flask 就绪"""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            urllib.request.urlopen(url, timeout=0.5)
            return True
        except Exception:
            time.sleep(0.1)
    return False


def start_desktop(app, host: str = "127.0.0.1") -> int:
    """启动 Flask + PyWebView 桌面应用，返回退出码"""
    import webview
    from webapp.server import FlaskServer

    # 1. 单实例锁
    lock = SingleInstance()
    if not lock.acquire():
        logger.error("应用已在运行（单实例锁占用）")
        print("[错误] 应用已在运行，请勿重复启动。")
        return 1

    server = None
    try:
        # 2. 启动 Flask
        server = FlaskServer(app, host=host, port=0)
        server.start()
        url = f"http://127.0.0.1:{server.port}/"
        logger.info(f"Flask 服务启动: {url}")
        print(f"[启动] Flask 服务: {url}")

        # 3. 等待 Flask 就绪
        if not _wait_for_server(url, timeout=5.0):
            logger.error("Flask 启动超时")
            print("[错误] Flask 服务启动超时")
            return 2

        # 4. 窗口配置
        #    pywebview 6.x:
        #      - create_window() 通过 js_api 传递对象实例给 JS
        #      - 图标通过 webview.start(icon=...) 设置
        #      - expose() 只接受函数列表，不接受对象实例
        icon_path = os.path.join(get_app_root(), "app", "resources", "app.ico")
        window = webview.create_window(
            title="冲压设计辅助工具箱 Pro v2.0",
            url=url,
            js_api=DesktopAPI(base_url=url.rstrip("/")),
            width=1440,
            height=900,
            min_size=(1200, 720),
            confirm_close=False,
            text_select=False,
            transparent=False,
        )

        # 5. 启动 PyWebView（阻塞）
        #    icon 参数设置窗口/任务栏图标（pywebview 6.x 在 start() 中设置）
        logger.info("启动 PyWebView 窗口")
        start_kwargs = {"debug": False, "http_server": False}
        if os.path.exists(icon_path):
            start_kwargs["icon"] = icon_path
        webview.start(**start_kwargs)

        # 6. 退出清理
        logger.info("应用退出，清理资源")
        return 0

    except Exception as e:
        logger.exception(f"桌面应用启动失败: {e}")
        print(f"[错误] 桌面应用启动失败: {e}")
        return 3

    finally:
        if server:
            try:
                server.shutdown()
            except Exception:
                pass
        lock.release()
