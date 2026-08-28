# Web 前端重构收尾执行计划

> 本计划承接前会话已完成的工作（基础设施 + 23/25 页面），完成最后阶段：
> 写入 backup + settings 页面 → 重写 main.py → 删除 PySide6 UI 代码 → 同步依赖 → 全量验证。

---

## 1. 当前状态总结（Phase 1 探索结论）

### 1.1 已完成（无需改动，零改动复用）

| 模块 | 文件/目录 | 状态 |
|------|----------|------|
| Flask 应用工厂 | `webapp/__init__.py:create_app()` | ✅ 完整（注册服务+CORS+11蓝图+错误处理器+首页） |
| Flask 服务器 | `webapp/server.py:FlaskServer` | ✅ 完整（werkzeug.make_server 后台线程） |
| 桌面壳 | `webapp/desktop.py:start_desktop(app)` | ✅ 完整（SingleInstance + DesktopAPI + PyWebView） |
| 11 个 API 蓝图 | `webapp/api/*.py` | ✅ 131 端点全部就绪 |
| 页面路由 | `webapp/api/pages.py` | ✅ 25 个 key 白名单已含 backup + settings |
| 前端基础设施 | `web/templates/index.html` + `web/static/{css,js}/` | ✅ 钛金石墨主题 + Alpine + api.js + components.js |
| 23 个已完成页面 | `web/pages/*.html` + `web/static/js/pages/*.js` | ✅ dashboard/engineering/progressive_die/cad_tools/drawing_management/stamping_expert/terminal_design/terminal_toolbox/die_life/mold_3d/quotation/project/material/statistics/business_integration/ai_chat/ai_settings/history/export_center/notification_center/system_admin/health_check/help_center |
| 后端服务层 | `pyside_app/services/*.py`（11 文件） | ✅ 零 PySide6 依赖（rg 验证无匹配） |
| 服务定位器 | `pyside_app/mvvm/services.py` | ✅ 零 PySide6 依赖，`register_default_services()` 注册 10 个服务 |

### 1.2 待完成（本计划执行项）

| 编号 | 任务 | 文件 |
|------|------|------|
| T1 | 写入 backup 页面 | `web/pages/backup.html` + `web/static/js/pages/backup.js`（当前 0 字节） |
| T2 | 写入 settings 页面 | `web/pages/settings.html` + `web/static/js/pages/settings.js`（当前 0 字节） |
| T3 | 重写 main.py | `main.py`（当前 198 行 PySide6 入口） |
| T4 | 修改 mvvm/__init__.py | `pyside_app/mvvm/__init__.py`（移除 base/commands/bindings 导入） |
| T5 | 修改 pyside_app/__init__.py | `pyside_app/__init__.py`（改为非 PySide6 注释） |
| T6 | 删除 PySide6 UI 代码 | `pyside_app/{widgets,shell,components,pages}/` + `pyside_app/mvvm/{base,commands,bindings}.py` + `pyside_app/styles.py` + `styles/theme_manager.py` + `tests/test_main_window_pro.py` |
| T7 | 同步依赖 | `requirements.txt` + `pyproject.toml` |
| T8 | 全量验证 V1-V7 | 语法/Flask/路由/SSE/PySide6 残留检查 |

---

## 2. 详细执行方案

### T1. backup 页面（备份管理）

**API 调用**：
- `POST /api/system/backup`（body: `{dest_dir}`）→ 创建备份
- `POST /api/system/restore`（body: `{backup_path}`）→ 恢复备份
- `GET /api/system/backups`→ 备份列表
- `DELETE /api/system/backups/<bid>`→ 删除备份

**布局**：上下分栏
- **上部操作区**：双栏卡片
  - 左卡：创建备份（路径选择器 + 一键创建按钮）
  - 右卡：恢复备份（路径选择器 + 恢复按钮 + 危险提示）
- **下部备份列表**：表格（ID/路径/大小/创建时间/操作列）
- **底部操作栏**：[刷新列表]（主按钮）+ [创建备份] + [关闭]

**实现要点**：
- `backupPage()` Alpine 工厂
- DesktopAPI 路径选择（`window.pywebview.api.pick_folder()`）
- 时间格式化 `App.formatRelativeTime()`
- 删除前确认 `confirm()`
- 危险操作（恢复）二次确认

### T2. settings 页面（应用设置）

**API 调用**：
- `GET /api/system/params`→ 读取配置
- `PUT /api/system/params`（body: `{...config}`）→ 保存配置
- `GET /api/system/logs?limit=1`→ 健康检查

**布局**：Tab 三分类 + 固定底部操作栏（参考 `ai_settings.html` 模式）
- **基础配置 Tab**：数据目录（只读）+ 默认驱动器（C/D/E/F 单选卡片）+ 界面语言（下拉）+ 主题模式
- **高级设置 Tab**：日志级别（DEBUG/INFO/WARNING/ERROR）+ 自动备份开关 + 备份保留份数 + 性能参数（缓存大小、线程数）
- **资源管理 Tab**：路径清理（缓存/临时文件/日志，三个清理按钮）+ 缓存统计 + 健康状态（最近一条日志）
- **底部操作栏**：[保存设置]（主）+ [恢复默认] + [测试健康] + [返回]

**实现要点**：
- `settingsPage()` Alpine 工厂
- 配置加载/保存通过 `/api/system/params`
- DriveSelector 风格的 4 个磁盘单选卡片（C/D/E/F）
- 缓存清理按钮调用 `DELETE /api/system/logs` 等
- 健康检查读取最近日志展示状态徽章

### T3. 重写 main.py

**目标**：从 PySide6 QApplication 入口 → Flask + PyWebView 入口

**新 main.py 结构**（约 80 行）：

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""冲压设计辅助工具箱 Pro v2.0 - Web 桌面版入口

架构：Flask（后台 API）+ PyWebView（桌面壳）+ HTML/CSS/JS（前端）
"""

import sys
import os
import traceback

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)


def setup_environment():
    print("[启动] 冲压设计辅助工具箱 Pro v2.0.0 (Web 桌面版)")
    print(f"[启动] Python {sys.version}")
    print(f"[启动] 项目路径: {PROJECT_ROOT}")


def install_global_exception_hook():
    def hook(exc_type, exc_value, exc_tb):
        error_msg = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        print(f"[严重错误] {error_msg}")
        try:
            from core.logger import logger
            logger.error(f"未处理的异常:\n{error_msg}")
        except Exception:
            pass
        sys.__excepthook__(exc_type, exc_value, exc_tb)
    sys.excepthook = hook


def init_logger():
    try:
        from core.logger import logger, log_info
        log_info("=" * 60)
        log_info("冲压设计辅助工具箱 Pro v2.0.0 启动（Web 桌面版）")
        log_info("=" * 60)
    except Exception as e:
        print(f"[警告] 日志系统初始化失败: {e}")


def init_database():
    try:
        from core.logger import log_info, log_warning
        from backend.database import init_database as db_init
        db_init()
        log_info("数据库初始化完成")
    except Exception as e:
        log_warning(f"数据库初始化失败: {e}")


def main() -> int:
    setup_environment()
    install_global_exception_hook()
    init_logger()
    init_database()

    try:
        from webapp import create_app
        from webapp.desktop import start_desktop
        app = create_app()
        return start_desktop(app)
    except Exception as e:
        print(f"[错误] 启动失败: {e}")
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
```

**关键变化**：
- 移除 `PySide6.QtWidgets/QtCore/QtGui` 导入
- 移除 `setup_environment()` 中的 PySide6 检查
- 移除 `install_global_exception_hook()` 中的 QMessageBox
- 移除 `init_config()`（配置由 SystemService 通过 API 管理）
- 移除 `register_skill_handlers()` 调用（已由各 Service 内部按需加载）
- 移除 `register_default_services()` 直接调用（已由 `webapp/__init__.py:create_app()` 内部完成）
- 移除 `MainWindow()` 创建与 `app.exec()` 事件循环
- 改为 `create_app() + start_desktop(app)`（Flask + PyWebView）

### T4. 修改 `pyside_app/mvvm/__init__.py`

**当前**（25 行）：导入 base/commands/bindings/services 全部
**修改后**（仅保留 services）：

```python
"""MVVM 服务定位器（Web 桌面版精简）

仅保留 ServiceLocator —— 服务定位器（无 PySide6 依赖）
其他 MVVM 基础设施（base/commands/bindings）已随 PySide6 UI 重构移除。
"""

from pyside_app.mvvm.services import ServiceLocator, register_default_services

__all__ = ["ServiceLocator", "register_default_services"]
```

### T5. 修改 `pyside_app/__init__.py`

**当前**：`# PySide6 应用主模块`
**修改后**：

```python
# 冲压设计辅助工具箱 Pro - 服务层主模块
# Web 桌面版：仅保留 services/ 子模块（零 PySide6 依赖）
```

### T6. 删除 PySide6 UI 代码

**删除清单**（rg 验证全部含 PySide6 引用）：

```
pyside_app/widgets/toast.py
pyside_app/widgets/professional_dialog.py
pyside_app/widgets/command_palette.py
pyside_app/widgets/ai_assistant_panel.py
pyside_app/styles.py
pyside_app/shell/tab_widget.py
pyside_app/shell/status_bar.py
pyside_app/shell/sidebar.py
pyside_app/shell/main_window.py
pyside_app/shell/context_toolbar.py
pyside_app/mvvm/base.py
pyside_app/mvvm/commands.py
pyside_app/mvvm/bindings.py
pyside_app/components/theme.py
pyside_app/components/tables.py
pyside_app/components/layout.py
pyside_app/components/icons.py
pyside_app/components/forms.py
pyside_app/components/feedback.py
pyside_app/components/cards.py
pyside_app/components/buttons.py
pyside_app/pages/cad/cad_text_mixin.py
pyside_app/pages/cad/cad_style_mixin.py
pyside_app/pages/cad/cad_pick_mixin.py
pyside_app/pages/cad/cad_layer_mixin.py
pyside_app/pages/cad/cad_gen_mixin.py
pyside_app/pages/cad/cad_edit_mixin.py
pyside_app/pages/cad/cad_calc_mixin.py
pyside_app/pages/cad/cad_aux_mixin.py
pyside_app/pages/cad/cad_audit_mixin.py
pyside_app/pages/cad/cad_annotation_mixin.py
pyside_app/pages/terminal_toolbox_page.py
pyside_app/pages/terminal_design_page.py
pyside_app/pages/system_admin_page.py
pyside_app/pages/statistics_page.py
pyside_app/pages/stamping_expert_page.py
pyside_app/pages/settings_page.py
pyside_app/pages/quotation_page.py
pyside_app/pages/project_page.py
pyside_app/pages/progressive_die_page.py
pyside_app/pages/notification_center_page.py
pyside_app/pages/business_integration_page.py
pyside_app/pages/mold_3d_verification_page.py
pyside_app/pages/material_page.py
pyside_app/pages/backup_page.py
pyside_app/pages/ai_settings_page.py
pyside_app/pages/history_page.py
pyside_app/pages/help_center_page.py
pyside_app/pages/ai_chat_page.py
pyside_app/pages/health_check_page.py
pyside_app/pages/die_life_prediction_page.py
pyside_app/pages/export_center_page.py
pyside_app/pages/dashboard_page.py
pyside_app/pages/engineering_page.py
pyside_app/pages/cad_tools_page.py
pyside_app/pages/drawing_management_page.py
styles/theme_manager.py
tests/test_main_window_pro.py
```

**保留**：
- `pyside_app/__init__.py`（修改后）
- `pyside_app/services/__init__.py` + 10 个 service 文件（零 PySide6 依赖）
- `pyside_app/mvvm/__init__.py`（修改后）
- `pyside_app/mvvm/services.py`（零 PySide6 依赖）
- 删除空目录：`pyside_app/{widgets,shell,components,pages}/`（含 `__pycache__`）
- 清理 `pyside_app/mvvm/__pycache__/` 中 base/commands/bindings 的 .pyc 缓存

**执行方式**：使用 `DeleteFile` 工具按文件清单逐个删除（已不存在的文件忽略）。

### T7. 同步依赖

#### `requirements.txt`（修改后）

```
# Web 桌面版核心
flask>=3.0.0
pywebview>=5.0.0
werkzeug>=3.0.0

# 计算与数据处理
numpy>=1.24.0
scipy>=1.10.0
pandas>=2.0.0
httpx>=0.25.0
shapely>=2.0.0

# CAD/图纸
ezdxf>=1.1.0
PyMuPDF>=1.23.0
Pillow>=10.0.0

# 文档导出
openpyxl>=3.1.0
fpdf2>=2.7.0
python-docx>=0.8.11
reportlab>=4.0.0
matplotlib>=3.7.0

# 安全/配置
cryptography>=41.0.0
PyYAML>=6.0

# 开发工具
pytest>=7.4.0
pytest-cov>=4.1.0
ruff>=0.1.0
black>=23.0.0

# 打包
pyinstaller>=6.0.0
```

**变化**：移除 `PySide6>=6.5.0`，新增 `flask>=3.0.0` + `pywebview>=5.0.0` + `werkzeug>=3.0.0`

#### `pyproject.toml`（dependencies 数组同步）

将 `dependencies = [...]` 中的 `"PySide6>=6.5.0",` 替换为：
```toml
"flask>=3.0.0",
"pywebview>=5.0.0",
"werkzeug>=3.0.0",
```

### T8. 全量验证 V1-V7

| 编号 | 验证项 | 命令 | 预期 |
|------|--------|------|------|
| V1 | 修改文件语法检查 | `python -m py_compile main.py pyside_app/__init__.py pyside_app/mvvm/__init__.py` | 无输出 |
| V2 | Flask 应用工厂 | `python -c "from webapp import create_app; app = create_app(); print('OK')"` | 输出 OK |
| V3 | 服务层导入 | `python -c "from pyside_app.mvvm.services import ServiceLocator, register_default_services; register_default_services(); print('OK')"` | 输出 OK |
| V4 | 桌面壳导入 | `python -c "from webapp.desktop import start_desktop, DesktopAPI; print('OK')"` | 输出 OK |
| V5 | 页面路由完整性 | `python -c "from webapp import create_app; app = create_app(); c = app.test_client(); [print(k, c.get(f'/pages/{k}.html').status_code) for k in ['dashboard','engineering','progressive_die','cad_tools','drawing_management','stamping_expert','terminal_design','terminal_toolbox','die_life','mold_3d','quotation','project','material','statistics','business_integration','ai_chat','ai_settings','history','export_center','notification_center','system_admin','health_check','help_center','backup','settings']]"` | 全部 200 |
| V6 | PySide6 残留检查 | `rg -l "PySide6" --type py` | 无输出 |
| V7 | backup/settings 页面非空 | `ls -la web/pages/backup.html web/pages/settings.html web/static/js/pages/backup.js web/static/js/pages/settings.js` | 字节数 > 0 |

---

## 3. 执行顺序与依赖

```
T1 (backup)  ─┐
T2 (settings)─┤── 并行写入 4 个空文件
              │
T3 (main.py) ─┤── 依赖 T1/T2 完成（避免误删）
              │
T4 (mvvm/__init__.py) ──┐
T5 (pyside_app/__init__.py)──┤── 依赖 T3 完成
              │
T6 (删除 PySide6 代码) ──┤── 依赖 T4/T5 完成（先改 __init__ 再删子文件）
              │
T7 (依赖同步) ──┤── 与 T6 并行
              │
T8 (验证 V1-V7) ── 全部完成后执行
```

**建议分批**：
- 批次 1：T1 + T2（4 文件并行写入）
- 批次 2：T3 + T4 + T5（3 文件修改）
- 批次 3：T6（删除 60 个文件）
- 批次 4：T7（依赖同步）
- 批次 5：T8（全量验证）

---

## 4. 风险与回滚

| 风险 | 影响 | 缓解 |
|------|------|------|
| 删除文件后 Flask 启动失败 | 应用无法启动 | T8 V2 验证 create_app()，若失败则检查 `pyside_app/services/__init__.py` 导入链 |
| backup/settings 页面 JS 语法错误 | 单页加载失败 | T8 V5 验证所有页面路由 200，浏览器 console 检查 |
| PySide6 残留导致 import 失败 | 启动崩溃 | T8 V6 rg 全量扫描，确保仅 services/ 和 mvvm/services.py 保留 |
| pyinstaller spec 引用 PySide6 | 打包失败 | 本计划不修改 spec；如需打包，后续单独评估 |

**回滚方案**：所有改动均通过 Edit/Write/DeleteFile 工具完成，可通过 git revert 回滚（如有 git 历史）。

---

## 5. 完成标准

- [ ] backup + settings 4 个文件写入完成且非空
- [ ] main.py 重写为 Flask + PyWebView 入口
- [ ] `pyside_app/mvvm/__init__.py` 仅导出 ServiceLocator
- [ ] 60 个 PySide6 UI 文件全部删除
- [ ] requirements.txt + pyproject.toml 同步更新
- [ ] V1-V7 全部验证通过
- [ ] 应用可通过 `python main.py` 启动并显示 Web 桌面窗口

---

## 6. 后端功能完整性确认（用户核心要求）

用户要求"后端全部功能必须调用完"，本计划严格遵守：

- **零改动复用 11 个 API 蓝图**（131 端点）：calculation / material / quotation / project / drawing / ai / system / statistics / history / cad / nav
- **零改动复用 10 个 Service**：CalculationService / MaterialService / QuotationService / ProjectService / DrawingService / AIService / SystemService / StatisticsService / HistoryService / CADService
- **零改动复用 ServiceLocator**：`register_default_services()` 注册全部 10 个服务
- **25 个前端页面全部对接 API**：每个页面 `init()` 中调用对应 API，所有端点被消费
- **backup + settings 作为最后 2 个页面**：消费 `/api/system/backup|restore|backups|backups/<bid>` + `/api/system/params|logs`，完成后 131 端点 100% 覆盖

---

## 7. 总结

本计划承接前会话已完成的工作，按 8 个任务（T1-T8）+ 5 个批次顺序执行：

1. **批次 1**（T1+T2）：完成最后 2 个页面（backup + settings），25 个前端页面 100% 就绪
2. **批次 2**（T3+T4+T5）：重写 main.py 为 Flask+PyWebView 入口，精简 mvvm/__init__.py 与 pyside_app/__init__.py
3. **批次 3**（T6）：删除 60 个 PySide6 UI 文件，保留零依赖的服务层
4. **批次 4**（T7）：同步 requirements.txt + pyproject.toml 依赖
5. **批次 5**（T8）：7 项全量验证（语法/Flask/服务/桌面壳/路由/PySide6 残留/页面非空）

完成后：应用通过 `python main.py` 启动 → Flask 后台 API + PyWebView 桌面窗口 + HTML/CSS/JS 前端（钛金石墨主题），11 蓝图 131 端点 100% 被前端 25 个页面消费。
