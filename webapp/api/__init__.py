"""API 蓝图注册中心"""

from __future__ import annotations

from flask import Flask


def register_blueprints(app: Flask) -> None:
    """注册全部 API 蓝图(11 业务 + 1 智能化 + 2 端子库)"""
    from webapp.api.ai import bp as ai_bp
    from webapp.api.cad import bp as cad_bp
    from webapp.api.calculation import bp as calc_bp
    from webapp.api.drawing import bp as drawing_bp
    from webapp.api.furniture_terminal import bp as furniture_terminal_bp
    from webapp.api.history import bp as history_bp
    from webapp.api.material import bp as material_bp
    from webapp.api.nav import bp as nav_bp
    from webapp.api.pages import bp as pages_bp
    from webapp.api.project import bp as project_bp
    from webapp.api.quotation import bp as quotation_bp
    from webapp.api.smart import bp as smart_bp
    from webapp.api.stamping_3d import bp as stamping_3d_bp
    from webapp.api.statistics import bp as statistics_bp
    from webapp.api.system import bp as system_bp
    from webapp.api.terminal import bp as terminal_bp
    from webapp.api.terminal_designer import bp as terminal_designer_bp

    app.register_blueprint(calc_bp, url_prefix="/api/calc")
    app.register_blueprint(material_bp, url_prefix="/api/material")
    app.register_blueprint(quotation_bp, url_prefix="/api/quotation")
    app.register_blueprint(project_bp, url_prefix="/api/project")
    app.register_blueprint(drawing_bp, url_prefix="/api/drawing")
    app.register_blueprint(ai_bp, url_prefix="/api/ai")
    app.register_blueprint(system_bp, url_prefix="/api/system")
    app.register_blueprint(statistics_bp, url_prefix="/api/statistics")
    app.register_blueprint(history_bp, url_prefix="/api/history")
    app.register_blueprint(cad_bp, url_prefix="/api/cad")
    app.register_blueprint(nav_bp, url_prefix="/api")
    app.register_blueprint(smart_bp, url_prefix="/api/smart")
    app.register_blueprint(terminal_bp, url_prefix="/api/terminal")
    app.register_blueprint(furniture_terminal_bp, url_prefix="/api/furniture_terminal")
    app.register_blueprint(terminal_designer_bp, url_prefix="/api/terminal_designer")
    app.register_blueprint(stamping_3d_bp, url_prefix="/api/stamping-3d")
    app.register_blueprint(pages_bp)  # /pages/<name> 无前缀
