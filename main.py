#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
冲压设计辅助工具箱 Pro v2.0 - Web 桌面版入口
Stamp Design Toolkit Pro - Web Desktop Entry Point

架构：Flask（后台 API）+ PyWebView（桌面壳）+ HTML/CSS/JS（前端）
后端服务层零改动复用，前端 25 个页面 100% 消费 131 个 API 端点。
"""

import sys
import os
import traceback

# 确保项目根目录在 Python 路径中
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)


def setup_environment():
    """设置运行环境"""
    print("[启动] 冲压设计辅助工具箱 Pro v2.0.0 (Web 桌面版)")
    print(f"[启动] Python {sys.version}")
    print(f"[启动] 项目路径: {PROJECT_ROOT}")


def install_global_exception_hook():
    """安装全局异常钩子，捕获未处理异常"""

    def global_exception_hook(exc_type, exc_value, exc_tb):
        """全局异常处理"""
        error_msg = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        print(f"[严重错误] {error_msg}")

        # 尝试记录到日志
        try:
            from core.logger import logger
            logger.error(f"未处理的异常:\n{error_msg}")
        except Exception:
            pass

        sys.__excepthook__(exc_type, exc_value, exc_tb)

    sys.excepthook = global_exception_hook


def init_logger():
    """初始化日志系统"""
    try:
        from core.logger import logger, log_info
        log_info("=" * 60)
        log_info("冲压设计辅助工具箱 Pro v2.0.0 启动（Web 桌面版）")
        log_info("=" * 60)
    except Exception as e:
        print(f"[警告] 日志系统初始化失败: {e}")


def init_database():
    """初始化数据库"""
    try:
        from core.logger import log_info, log_warning
        from backend.database import init_database as db_init
        db_init()
        log_info("数据库初始化完成")
    except Exception as e:
        log_warning(f"数据库初始化失败: {e}")
        # 不阻止应用启动


def main():
    """主函数 - 应用入口"""
    # 1. 设置环境
    setup_environment()

    # 2. 安装全局异常钩子
    install_global_exception_hook()

    # 3. 初始化日志系统
    init_logger()

    # 4. 初始化数据库
    init_database()

    # 5. 启动 Flask + PyWebView 桌面应用
    #    Flask 应用工厂内部完成：
    #    - 注册 ServiceLocator 默认服务（10 个 Service）
    #    - 注册 11 个 API 蓝图（131 端点）
    #    - 安装 CORS + 错误处理器
    #    - 暴露首页路由（web/templates/index.html）
    try:
        from webapp import create_app
        from webapp.desktop import start_desktop

        app = create_app()
        return start_desktop(app)
    except Exception as e:
        print(f"[错误] 桌面应用启动失败: {e}")
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main() or 0)