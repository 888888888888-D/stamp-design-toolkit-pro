# -*- mode: python ; coding: utf-8 -*-
# ============================================================
# 任务八：PyInstaller 打包配置 - StampDesignToolkit.spec
# ------------------------------------------------------------
# 用法：
#   pyinstaller --noconfirm --clean StampDesignToolkit.spec
#
# 产物：
#   dist/StampDesignToolkit/StampDesignToolkit.exe  （目录模式，启动快）
#
# 设计要点：
#   1. 目录模式（onedir）而非单文件——启动速度更快，便于增量更新
#   2. 仅打包运行时只读资源（web/、config/、migrations/、locales/、icons）
#   3. 运行时数据（数据库、日志、配置）走 %APPDATA%\StampDesignToolkit（见 core/app_paths.py）
#   4. 显式排除 tests/、.venv/、缓存目录、.md 文档等，减小体积
#      （注意：app/ 必须保留 —— 它是 Web 后端的 Service 层，零 PySide6 依赖）
#   5. 收集 flask/webapp/backend/core/app 全部子模块，避免动态导入遗漏
#   6. windowed=True（无控制台窗口），适合 GUI 桌面应用
# ============================================================

import json
import os
import re
import sys
from pathlib import Path

# 项目根目录（.spec 文件所在目录）
SPEC_ROOT = os.path.abspath(SPECPATH if 'SPECPATH' in dir() else os.path.dirname(os.path.abspath(__file__)))

# 读取版本号（与 version.json 保持一致）
_version_file = os.path.join(SPEC_ROOT, 'version.json')
if os.path.exists(_version_file):
    with open(_version_file, 'r', encoding='utf-8') as f:
        _version_info = json.load(f)
    APP_VERSION = _version_info.get('latest_version', '0.0.0')
else:
    APP_VERSION = '0.0.0'

# 应用显示名称（含版本号，便于用户识别）
APP_NAME = 'StampDesignToolkit'
APP_DISPLAY = f'{APP_NAME} {APP_VERSION}'

# 图标路径（项目内已有 app/resources/app.ico）
ICON_PATH = os.path.join(SPEC_ROOT, 'app', 'resources', 'app.ico')


# ------------------------------------------------------------
# Windows 版本资源文件（VSVersionInfo 格式）
# ------------------------------------------------------------
# PyInstaller EXE 的 version 参数只接受 VSVersionInfo 格式的*文件路径*，
# 不能直接传字典。此处按 APP_VERSION 动态生成，保证与 version.json 同步。
def _generate_version_info_file(version_str: str) -> str | None:
    if sys.platform != 'win32':
        return None
    parts = [int(x) for x in re.findall(r'\d+', version_str)][:4]
    parts += [0] * (4 - len(parts))
    ver_tuple = tuple(parts)
    ver_str = '.'.join(str(p) for p in ver_tuple)
    content = f"""# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={ver_tuple},
    prodvers={ver_tuple},
    mask=0x3F,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable('040904B0', [
        StringStruct('CompanyName', 'Stamp Design Team'),
        StringStruct('FileDescription', '冲压设计辅助工具箱 Pro - Web 桌面版'),
        StringStruct('FileVersion', '{ver_str}'),
        StringStruct('InternalName', '{APP_NAME}'),
        StringStruct('LegalCopyright', 'MIT License'),
        StringStruct('OriginalFilename', '{APP_NAME}.exe'),
        StringStruct('ProductName', '冲压设计辅助工具箱 Pro'),
        StringStruct('ProductVersion', '{ver_str}'),
      ])
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""
    out_dir = os.path.join(SPEC_ROOT, 'build')
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, 'version_info.txt')
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(content)
    return out_path


VERSION_INFO_FILE = _generate_version_info_file(APP_VERSION)


# ------------------------------------------------------------
# 数据资源清单（src → dest）
# ------------------------------------------------------------
# 这些资源在运行时通过 core.app_paths.get_resource_path() 读取，
# 打包后从 sys._MEIPASS 解压（onedir 模式下从 dist 目录读取）。
datas = [
    # Flask 模板和静态资源（CSS/JS/图标/字体）
    (os.path.join(SPEC_ROOT, 'web'), 'web'),
    # 只读配置：知识库、图层、标准件、公差表（注意：config.json 用户配置走 AppData）
    (os.path.join(SPEC_ROOT, 'config'), 'config'),
    # 数据库迁移脚本（任务十：启动时自动执行迁移）
    (os.path.join(SPEC_ROOT, 'backend', 'database', 'migrations'),
     os.path.join('backend', 'database', 'migrations')),
    # 国际化语言包
    (os.path.join(SPEC_ROOT, 'locales'), 'locales'),
    # 应用图标资源（用于窗口图标、About 对话框等）
    (os.path.join(SPEC_ROOT, 'app', 'resources'), os.path.join('app', 'resources')),
]


# ------------------------------------------------------------
# 隐藏导入（PyInstaller 静态分析无法检测的动态导入）
# ------------------------------------------------------------
hiddenimports = [
    # Flask 内部模块（部分通过 importlib 动态加载）
    'flask.json',
    'flask.templating',
    'flask.ctx',
    # PyWebView 平台后端（Windows 优先使用 Edge Chromium）
    'pywebview.platforms.edgechromium',
    'pywebview.platforms.winforms',
    # 项目内部子模块（确保 collect_submodules 不遗漏）
    # 已通过下方 collect_submodules 显式收集，此处仅补充动态导入
]

# 显式收集子模块的包（避免动态 import 丢失）
# app/ 是 Web 后端的 Service 层（CalculationService/MaterialService 等），
# 必须显式收集，否则 PyInstaller 静态分析会遗漏通过 ServiceLocator 动态获取的服务
_collected_packages = ['flask', 'backend', 'webapp', 'core', 'config', 'app']
for _pkg in _collected_packages:
    try:
        from PyInstaller.utils.hooks import collect_submodules
        hiddenimports += collect_submodules(_pkg)
    except Exception:
        # 构建环境未安装 PyInstaller 时不报错（仅本地编辑 .spec 时）
        pass


# ------------------------------------------------------------
# 二进制资源（如 DLL、共享库）
# ------------------------------------------------------------
binaries = []

# 收集 Flask 等包的数据文件（jinja2 模板、静态资源等）
try:
    from PyInstaller.utils.hooks import collect_data_files
    for _pkg in ['flask', 'jinja2', 'werkzeug', 'click']:
        datas += collect_data_files(_pkg)
except Exception:
    pass


# ------------------------------------------------------------
# Analysis：分析依赖图
# ------------------------------------------------------------
a = Analysis(
    [os.path.join(SPEC_ROOT, 'main.py')],     # 入口脚本
    pathex=[SPEC_ROOT],                       # 确保项目根在 import 路径中
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # 测试代码（不需要打包）
        'tests', 'pytest', '_pytest', 'pytest_cov',
        # PySide6 / Qt 相关（项目已迁移到 Web，仅保留 app/ 下的 Service 层）
        'PySide6', 'PySide2', 'shiboken2', 'shiboken6',
        # 开发工具（CI 工具链）
        'ruff', 'black', 'mypy', 'bandit', 'pip_audit', 'pre_commit',
        # 虚拟环境
        'venv',
        # 交互式环境
        'IPython', 'jupyter', 'notebook',
        # 未使用的 GUI 后端（项目仅用 PyWebView）
        'tkinter', 'PyQt5', 'PyQt6', 'wx',
    ],
    noarchive=False,
    optimize=0,
)


# ------------------------------------------------------------
# PYZ：将 Python 模块打包为压缩归档（减少文件数）
# ------------------------------------------------------------
pyz = PYZ(a.pure)


# ------------------------------------------------------------
# EXE：可执行文件配置
# ------------------------------------------------------------
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,      # onedir 模式：二进制放到 COLLECT 阶段
    name=APP_NAME,
    debug=False,                # 生产模式
    bootloader_ignore_signals=False,
    strip=False,                # 不剥离调试符号（Windows 上 strip 不可用）
    upx=False,                  # 不使用 UPX 压缩（与杀毒软件冲突率高）
    console=False,              # GUI 应用，无控制台窗口
    disable_windowed_traceback=False,
    target_arch=None,           # 使用当前架构
    codesign_identity=None,     # 数字签名（如有证书可填）
    entitlements_file=None,
    icon=ICON_PATH if os.path.exists(ICON_PATH) else None,
    version=VERSION_INFO_FILE,
)


# ------------------------------------------------------------
# COLLECT：目录模式打包（onedir）
# ------------------------------------------------------------
# 相比单文件（onefile）优势：
#   - 启动速度更快（无需解压到临时目录）
#   - 便于增量更新（替换单个文件）
#   - 杀毒软件误报率低
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name=APP_NAME,
)
