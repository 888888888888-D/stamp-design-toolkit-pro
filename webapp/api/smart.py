"""智能化 API 蓝图 —— /api/smart/*

为前端 25 个页面提供智能化能力:
    - 参数推荐(基于历史+手册)
    - 相似历史/相似报价推荐
    - 自动成本测算
    - 项目模板与交付预测
    - 模具钢/氮气弹簧智能选型
    - 统计洞察 / 系统诊断 / 修复建议
    - 页面级快捷操作推荐
    - 修模缺陷知识库

模块拆分(原 1321 行单文件按功能域拆为 5 个模块,URL 保持不变):
    - smart_knowledge     共享常量(手册值/模板/映射表) + 通用辅助函数
    - smart_recommend     参数/材料/模具钢/弹簧推荐、材料对比解读
    - smart_project       成本测算/项目模板/交付预测/AI 审图
    - smart_diagnose      统计洞察/系统诊断/修复建议/自动修复
    - smart_mold_knowledge 修模缺陷知识库/修模记录

本文件仅做蓝图聚合:4 个子蓝图以嵌套方式挂载到主蓝图,
对外仍注册为单一 ``smart`` 蓝图,URL 前缀 /api/smart 不变。

设计原则:
    1. 全部 GET 端点对调用方零副作用,POST 仅做读取型建议计算
    2. 历史数据从 HistoryRepoMixin 取,材料从 MaterialRepoMixin 取
    3. 缺失依赖时降级返回静态手册值,不抛 500
    4. 每个端点返回结构化 JSON,前端可直接渲染为卡片/芯片
"""

from __future__ import annotations

from flask import Blueprint

from webapp.api import smart_diagnose, smart_mold_knowledge, smart_project, smart_recommend

bp = Blueprint("smart", __name__)

# 子蓝图以嵌套方式挂载(无额外前缀,路由原样合并进 /api/smart/*)
bp.register_blueprint(smart_recommend.bp)
bp.register_blueprint(smart_project.bp)
bp.register_blueprint(smart_diagnose.bp)
bp.register_blueprint(smart_mold_knowledge.bp)
