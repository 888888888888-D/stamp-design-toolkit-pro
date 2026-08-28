#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""临时写入 mvvm/__init__.py + pyside_app/__init__.py"""
import os

MVVM_INIT = '''"""MVVM 服务定位器（Web 桌面版精简）

仅保留 ServiceLocator —— 服务定位器（无 PySide6 依赖）。
其他 MVVM 基础设施（base/commands/bindings）已随 PySide6 UI 重构移除。

子模块：
  - services: ServiceLocator 服务定位器 + register_default_services()
"""

from pyside_app.mvvm.services import ServiceLocator, register_default_services

__all__ = ["ServiceLocator", "register_default_services"]
'''

PYSIDE_INIT = '''# 冲压设计辅助工具箱 Pro - 服务层主模块
# Web 桌面版：仅保留 services/ 子模块（零 PySide6 依赖）
'''

p1 = r'e:\xmpy\模具冲压设计辅助工具\pyside_app\mvvm\__init__.py'
p2 = r'e:\xmpy\模具冲压设计辅助工具\pyside_app\__init__.py'

with open(p1, 'w', encoding='utf-8', newline='\n') as f:
    f.write(MVVM_INIT)
print('mvvm/__init__.py:', os.path.getsize(p1), 'bytes')

with open(p2, 'w', encoding='utf-8', newline='\n') as f:
    f.write(PYSIDE_INIT)
print('pyside_app/__init__.py:', os.path.getsize(p2), 'bytes')
