r"""开发期 Flask 单独启动脚本(不启动 PyWebView)

用途:在前端迭代时,只需重启此脚本即可让模板/静态资源改动生效。
     浏览器访问 http://127.0.0.1:61550/

启动:
    .\.venv\Scripts\python.exe run_web.py
"""
from __future__ import annotations

import sys
from pathlib import Path

# 确保项目根目录在 sys.path 中
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.logger import logger  # noqa: E402
from webapp import create_app  # noqa: E402


def main() -> int:
    print("[启动] 冲压设计辅助工具箱 Pro v2.0.0 (Web 开发模式)")
    print(f"[启动] Python {sys.version.split()[0]}")
    print(f"[启动] 项目路径: {ROOT}")

    try:
        from app.mvvm.services import register_default_services
        register_default_services()
        logger.info("Flask: 默认服务已注册")
    except Exception:
        logger.exception("Flask: 注册默认服务失败")

    # 初始化数据库（建表/迁移），与 main.py 保持一致
    try:
        from backend.database import init_database
        init_database()
        logger.info("Flask: 数据库初始化完成")
    except Exception:
        logger.exception("Flask: 数据库初始化失败")

    app = create_app()

    port = 61550
    print(f"[启动] Flask 服务: http://127.0.0.1:{port}/")
    print("[启动] 按 Ctrl+C 退出")
    app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False)
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
