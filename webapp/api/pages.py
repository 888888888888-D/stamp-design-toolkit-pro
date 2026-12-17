"""页面片段蓝图 —— /pages/<name>

返回 web/pages/<name>.html 片段，供前端 fetch 注入 #view。
"""

from __future__ import annotations

import os

from flask import Blueprint, abort

from core.app_paths import get_app_root

bp = Blueprint("pages", __name__)

_PAGES_DIR = os.path.join(get_app_root(), "web", "pages")

# 允许的页面 key（与 nav_config 同步 + settings）
_ALLOWED_PAGES = {
    "dashboard", "engineering", "progressive_die", "cad_tools", "drawing_management",
    "stamping_expert", "terminal_design", "terminal_toolbox", "terminal_library",
    "terminal_drawings",
    "furniture_terminal_handbook", "die_life", "stamping_3d_center", "mold_3d", "mold_3d_visualization",
    "quotation", "project", "material", "statistics",
    "ai_chat", "ai_settings",
    "history", "export_center", "notification_center", "system_admin",
    "health_check", "help_center", "backup", "settings",
    # 0.3散粒插片项目定制页面（统一 3D 仿真中心，内部标签切换 5 类 3D 视图）
    "die_3d_center",
}


# 页面片段响应头 —— 禁止缓存,确保每次 fetch 都拿到最新 HTML
# (开发阶段频繁修改页面,缓存会导致改动不生效)
_PAGE_HEADERS = {
    "Content-Type": "text/html; charset=utf-8",
    "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
    "Pragma": "no-cache",
    "Expires": "0",
}


@bp.route("/pages/<page>", methods=["GET"])
def get_page(page: str):
    # 剥离 .html 后缀（前端 fetch /pages/<key>.html）
    if page.endswith(".html"):
        page = page[:-5]
    if page not in _ALLOWED_PAGES:
        abort(404)
    file_path = os.path.join(_PAGES_DIR, f"{page}.html")
    if not os.path.exists(file_path):
        # 页面尚未实现，返回占位
        return f'<section class="page-placeholder"><div class="placeholder-card"><h2>页面建设中</h2><p>页面 <code>{page}</code> 正在开发中...</p></div></section>', 200, _PAGE_HEADERS
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    return content, 200, _PAGE_HEADERS
