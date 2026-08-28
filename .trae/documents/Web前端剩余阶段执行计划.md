# Web 前端剩余阶段执行计划

> 本计划承接前一会话：阶段 1（前端基础设施：5 CSS + 4 lib + index.html）与阶段 2（JS 核心：api.js + components.js + app.js）已完成。本计划覆盖**阶段 3（25 页面）→ 阶段 4（main.py 重写）→ 阶段 5（清理 PySide6 UI 代码）→ 阶段 6（依赖与打包）→ 验证**。

---

## 一、当前状态确认（Phase 1 探索结论）

### 1.1 已就绪（零改动复用）

| 类别 | 文件 | 说明 |
|---|---|---|
| 后端 Flask 工厂 | `webapp/__init__.py` `webapp/server.py` `webapp/response.py` `webapp/cors.py` | create_app / FlaskServer / ok·fail·normalize / CORS |
| 桌面壳 | `webapp/desktop.py` | SingleInstance + DesktopAPI + start_desktop |
| 后端 API 蓝图 | `webapp/api/*.py`（11 蓝图） | 80+ 端点，全部通过 `ServiceLocator.get()` 调用 backend |
| 业务后端 | `backend/*.py`（50+ 模块） | 计算引擎/材料/报价/项目/图纸/AI/系统/统计/历史/CAD |
| Service 层 | `pyside_app/services/*.py`（10 Service + __init__） | **零 PySide6 依赖**，封装 backend |
| ServiceLocator | `pyside_app/mvvm/services.py` | **零 PySide6 依赖**，注册 10 Service 工厂 |
| 导航数据源 | `pyside_app/nav_config.py` | **零 PySide6 依赖**，PRO_NAV_CONFIG + 25 页面 key |
| 前端基础设施 | `web/static/css/{tokens,base,layout,components,pages}.css` | 钛金石墨主题，85KB |
| 前端 JS 库 | `web/static/js/lib/{alpine,lucide,chart,marked}.min.js` | 离线 vendored，700KB |
| 前端 JS 核心 | `web/static/js/{api,components,app}.js` | API 封装 + Alpine 工厂 + 工具函数 |
| 应用外壳 | `web/templates/index.html` | appShell + toastStore + commandPalette |

### 1.2 待创建 / 待修改

| 待办 | 数量 | 说明 |
|---|---|---|
| 页面 HTML 片段 | `web/pages/<key>.html` × 25 | 不存在，需创建 |
| 页面 JS 模块 | `web/static/js/pages/<key>.js` × 25 | 不存在，需创建 |
| `main.py` 重写 | 1 | 仍是 PySide6 入口，改为 Flask+PyWebView |
| `pyside_app/mvvm/__init__.py` | 1 | 删除 base/commands/bindings 导入，只保留 ServiceLocator |
| 依赖配置 | `requirements.txt` `pyproject.toml` | 移除 PySide6，添加 flask+pywebview |
| PySide6 UI 代码删除 | 4 目录 + 3 文件 | pages/components/widgets/shell + mvvm/{base,commands,bindings}.py |

### 1.3 后端 API 端点 ↔ 前端页面映射（131 端点全覆盖）

| 蓝图 | 端点数 | 主要消费页面 |
|---|---|---|
| `/api/calc/*` | 8 | engineering, stamping_expert, terminal_toolbox, die_life, history |
| `/api/material/*` | 11 | material, statistics |
| `/api/quotation/*` | 14 | quotation, business_integration, export_center |
| `/api/project/*` | 7 | project, dashboard, business_integration, export_center |
| `/api/drawing/*` | 13 | drawing_management, terminal_design, business_integration |
| `/api/ai/*` | 12 | ai_chat, ai_settings, stamping_expert, terminal_design, cad_tools |
| `/api/system/*` | 20 | settings, system_admin, notification_center, backup, health_check, export_center |
| `/api/statistics/*` | 6 | dashboard, statistics, health_check |
| `/api/history/*` | 6 | history, statistics, dashboard |
| `/api/cad/*` | 8 | cad_tools, progressive_die, terminal_design, mold_3d |
| `/api/nav` | 1 | appShell（全局） |
| `/pages/<name>` | 25 | appShell._loadPage()（路由） |

---

## 二、阶段 3：25 个页面 HTML + JS（按 5 分组分批）

### 2.0 统一页面模式

**HTML 片段**（`web/pages/<key>.html`）：
- 顶层 `<section class="page-container" x-data="<key>Page()" x-init="init()">`
- 必含 `.page-header`（标题 + 副标题 + 操作按钮区）+ 主内容区
- 调用 `API.get/post/put/del/stream` 访问后端
- 使用全局组件：`.card` / `.form-row` / `.data-table` / `.btn-*` / `.tab` / `.modal-*` / `.toast`

**JS 模块**（`web/static/js/pages/<key>.js`）：
```javascript
function <key>Page() {
  return {
    // 状态
    loading: false,
    items: [],
    // 初始化
    async init() { /* 加载数据 */ },
    // 业务方法
    async loadData() { /* API 调用 */ },
    async submit() { /* 表单提交 */ },
    // 工具
    get statusText() { /* 派生属性 */ }
  };
}
```
- 通过 `window.API` / `window.Toast` / `window.App` 调用全局工具
- 文件末尾将工厂函数挂载到 `window`，由 `appShell._loadPage()` 动态注入 `<script>` 后 Alpine 自动初始化

### 2.1 阶段 3.1 —— 设计核心组（5 页）

| # | 页面 key | 标题 | 调用 API | 布局要点 |
|---|---|---|---|---|
| 1 | `dashboard` | 仪表盘 | `GET /api/statistics/dashboard-kpis` `GET /api/system/notifications?limit=5` `GET /api/system/notifications/unread-count` `GET /api/project?limit=5` `GET /api/quotation?limit=5` `GET /api/history/trends?days=30` | KPI 6 卡网格 + 趋势 Chart + 通知/项目双栏 |
| 2 | `engineering` | 工程计算 | `GET /api/calc/types` `POST /api/calc/calculate` `POST /api/calc/unfold` `POST /api/calc/springback` `POST /api/calc/validate-value` `POST /api/calc/validate-material` `GET /api/calc/history?limit=20` `POST /api/calc/history` | 13 计算类型 Tabs（左）+ 参数表单 + 结果卡 + 历史侧栏 |
| 3 | `progressive_die` | 级进模排样 | `POST /api/cad/progressive-die` `POST /api/cad/strip-layout` | 条料参数表单 + 排样结果 SVG 预览 + 工位时间线 |
| 4 | `cad_tools` | CAD 工具集 | `POST /api/cad/auto-draw` `POST /api/cad/punch-die` `POST /api/cad/mold-base` `POST /api/cad/nitrogen-spring` `POST /api/cad/3d/verify` `POST /api/cad/3d/load` | 5 工具集 Tabs（自动绘图/冲模/模架/氮气弹簧/3D）+ PathSelector + 结果卡 |
| 5 | `drawing_management` | 图纸管理 | 全部 `/api/drawing/*`（13 端点） | Dropzone 上传区 + 筛选 FilterBar + 数据表 + 详情 Drawer（含版本时间线 + 预览 + 下载） |

### 2.2 阶段 3.2 —— 高级设计组（5 页）

| # | 页面 key | 标题 | 调用 API | 布局要点 |
|---|---|---|---|---|
| 6 | `stamping_expert` | 冲压专家 | `POST /api/calc/calculate` `POST /api/ai/suggest-design` | 专家参数向导（3 步）+ AI 建议卡 + 一键回填 |
| 7 | `terminal_design` | 端子设计 | `POST /api/cad/punch-die` `POST /api/ai/analyze-drawing` `GET /api/drawing?category=terminal` | 端子参数表单 + SVG 预览 + AI 审图结果 |
| 8 | `terminal_toolbox` | 端子工具箱 | `GET /api/calc/types` `POST /api/calc/calculate` | 双栏布局：左工具列表 + 右参数表单/结果（固定 520:680 比例） |
| 9 | `die_life` | 模具寿命预测 | `POST /api/calc/calculate`（die_life 类型） | 寿命参数表单 + 寿命曲线 Chart + 维护建议卡 |
| 10 | `mold_3d` | 3D 模具 | `POST /api/cad/3d/load` `POST /api/cad/3d/verify` | 模型路径选择 + 3D 预览占位 + 验证结果列表 |

### 2.3 阶段 3.3 —— 业务管理组（5 页）

| # | 页面 key | 标题 | 调用 API | 布局要点 |
|---|---|---|---|---|
| 11 | `quotation` | 报价管理 | 全部 `/api/quotation/*`（14 端点） | KPI 4 卡 + 报价单数据表 + 计算器 Drawer + 审核流程时间线 |
| 12 | `project` | 项目管理 | 全部 `/api/project/*`（7 端点） | 项目卡片网格 + 状态看板（待办/进行中/完成）+ 详情 Modal |
| 13 | `material` | 材料库 | 全部 `/api/material/*`（11 端点） | 筛选侧栏 + 材料数据表（含 CRUD 行内编辑）+ 导入/导出按钮 |
| 14 | `statistics` | 统计分析 | 全部 `/api/statistics/*`（6 端点）+ `/api/history/*`（4 端点） | 时间范围选择 + 4 Chart 网格（销售/利润/客户/产品）+ 计算频率表 |
| 15 | `business_integration` | 业务整合 | `GET /api/quotation` `GET /api/project` `GET /api/drawing` `GET /api/statistics/profit` | 业务总览 KPI + 项目-报价-图纸关联表 + ERP 集成状态卡 |

### 2.4 阶段 3.4 —— AI 助手组（2 页）

| # | 页面 key | 标题 | 调用 API | 布局要点 |
|---|---|---|---|---|
| 16 | `ai_chat` | AI 对话 | `POST /api/ai/chat/stream`（SSE） `GET /api/ai/sessions` `POST /api/ai/sessions` `DELETE /api/ai/sessions/<id>` `GET /api/ai/prompts` | 三栏：会话列表（240px）+ 对话区（自适应）+ 提示词库（280px）；对话区含头像气泡 + 流式打字效果 |
| 17 | `ai_settings` | AI 设置 | `GET /api/ai/prompts` `POST /api/ai/prompts` `DELETE /api/ai/prompts/<id>` `GET /api/system/params` `PUT /api/system/params` | Tab 布局：基础配置（模型/API）+ 高级设置（系统提示）+ 资源管理（提示词库左表右显）+ 固定底部操作栏 |

### 2.5 阶段 3.5 —— 系统管理组（8 页）

| # | 页面 key | 标题 | 调用 API | 布局要点 |
|---|---|---|---|---|
| 18 | `history` | 历史记录 | 全部 `/api/history/*`（6 端点） `GET /api/calc/history` | 时间范围 Tabs + 趋势 Chart + 历史数据表 + 清理按钮 |
| 19 | `export_center` | 导出中心 | `POST /api/system/export` `POST /api/system/report` `GET /api/quotation` `GET /api/project` | 导出类型卡片选择 + 数据范围表单 + 格式 RadioCard + 导出按钮 |
| 20 | `notification_center` | 通知中心 | `GET /api/system/notifications` `GET /api/system/notifications/unread-count` `POST /api/system/notifications/<id>/read` `POST /api/system/notifications/send` | 未读/全部 Tabs + 通知列表 + 发送通知 Modal |
| 21 | `system_admin` | 系统管理 | `GET /api/system/params` `PUT /api/system/params` `POST /api/system/auth/login` `POST /api/system/auth/logout` `GET /api/system/auth/permission` `POST /api/system/review/submit` `POST /api/system/review/<id>/approve` `POST /api/system/review/<id>/reject` | Tab 布局：用户认证 + 权限管理 + 审核流程 + 系统参数 |
| 22 | `health_check` | 健康检查 | `GET /api/system/logs` `GET /api/system/backups` `GET /api/statistics/dashboard-kpis` | 健康状态卡（DB/磁盘/服务）+ 日志列表 + 备份状态 |
| 23 | `help_center` | 帮助中心 | `GET /api/nav`（页面列表） | FAQ 折叠列表 + 功能索引 + 版本信息 |
| 24 | `backup` | 备份恢复 | `POST /api/system/backup` `POST /api/system/restore` `GET /api/system/backups` `DELETE /api/system/backups/<id>` | 备份列表 + 创建备份卡 + 恢复操作 + 路径选择 |
| 25 | `settings` | 系统设置 | `GET /api/system/params` `PUT /api/system/params` | Tab 布局：基础配置 + 高级设置 + 资源管理 + 固定底部操作栏（保存/重置/返回） |

### 2.6 阶段 3 实施顺序

按依赖关系分批：
1. **批次 A**（核心骨架）：dashboard → engineering → ai_chat（验证路由/Alpine/SSE/Chart 全链路）
2. **批次 B**（设计核心）：progressive_die → cad_tools → drawing_management
3. **批次 C**（高级设计）：stamping_expert → terminal_design → terminal_toolbox → die_life → mold_3d
4. **批次 D**（业务管理）：quotation → project → material → statistics → business_integration
5. **批次 E**（AI 设置）：ai_settings
6. **批次 F**（系统管理）：history → export_center → notification_center → system_admin → health_check → help_center → backup → settings

---

## 三、阶段 4：main.py 重写

### 3.1 改造目标
- 移除所有 PySide6 依赖（QApplication / MainWindow / Qt 事件循环）
- 改为 Flask + PyWebView 入口
- 保留原有初始化逻辑：日志、配置、数据库、Skill 处理器、ServiceLocator 注册

### 3.2 新 main.py 结构

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""冲压设计辅助工具箱 Pro v2.0 - Web 桌面应用入口"""

import sys
import os
import traceback

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)


def init_logger(): ...          # 复用原逻辑
def init_config(): ...          # 复用原逻辑
def init_database(): ...        # 复用原逻辑
def register_services(): ...    # 调用 register_default_services()
def register_skill_handlers(): ...  # 复用原逻辑


def main():
    init_logger()
    config = init_config()
    init_database()
    register_skill_handlers()
    register_services()

    # 创建 Flask 应用（注册 11 蓝图 + 静态资源 + 模板）
    from webapp import create_app
    app = create_app()

    # 启动 PyWebView 桌面壳（含单实例锁 + Flask 后台线程）
    from webapp.desktop import start_desktop
    return start_desktop(app)


if __name__ == "__main__":
    sys.exit(main())
```

### 3.3 关键变更点
- 删除 `setup_environment()` 中的 PySide6 检测
- 删除 `install_global_exception_hook()` 中的 QMessageBox
- 删除 `QApplication` / `MainWindow` / `app.exec()`
- 改为 `webapp.create_app()` + `webapp.desktop.start_desktop(app)`

---

## 四、阶段 5：清理 PySide6 UI 代码

### 4.1 删除清单（确认零副作用）

| 路径 | 大小 | 删除原因 |
|---|---|---|
| `pyside_app/pages/` | 1.6 MB | PySide6 页面 View，已被 web/pages/ 取代 |
| `pyside_app/components/` | 233 KB | PySide6 UI 组件（CardGroup/FormRow 等），已被 web CSS 取代 |
| `pyside_app/widgets/` | 560 KB | PySide6 自定义小部件，已被 web 组件取代 |
| `pyside_app/shell/` | 94 KB | PySide6 MainWindow，已被 webapp/desktop.py 取代 |
| `pyside_app/mvvm/base.py` | 7.8 KB | ViewModelBase/ViewBase 依赖 QObject/QWidget |
| `pyside_app/mvvm/commands.py` | 5.4 KB | ActionCommand 依赖 QThread/Signal |
| `pyside_app/mvvm/bindings.py` | 4.3 KB | Binding 依赖 QWidget |
| `pyside_app/mvvm/__pycache__/` | - | 编译缓存 |

### 4.2 保留清单（后端依赖，零改动）

| 路径 | 保留原因 |
|---|---|
| `pyside_app/services/` | 10 个 Service 实现，零 PySide6 依赖，被所有 API 蓝图调用 |
| `pyside_app/mvvm/services.py` | ServiceLocator + register_default_services，零 PySide6 依赖 |
| `pyside_app/nav_config.py` | 25 页面导航配置，被 /api/nav 蓝图调用 |
| `pyside_app/__init__.py` | 包初始化 |
| `pyside_app/mvvm/__init__.py` | **需修改**：只保留 ServiceLocator 导出 |

### 4.3 修改 `pyside_app/mvvm/__init__.py`

```python
"""MVVM 服务定位器（精简版）

原 MVVM UI 基础设施（base/commands/bindings）已随 PySide6 迁移至 Web 前端删除。
仅保留 ServiceLocator 供后端 API 蓝图调用。
"""
from pyside_app.mvvm.services import ServiceLocator, register_default_services

__all__ = ["ServiceLocator", "register_default_services"]
```

---

## 五、阶段 6：依赖与打包配置

### 5.1 `requirements.txt`

```
# Web 桌面框架
flask>=3.0.0
pywebview>=5.0.0
# 计算与数据
numpy>=1.24.0
scipy>=1.10.0
pandas>=2.0.0
httpx>=0.25.0
# 工程文件
ezdxf>=1.1.0
openpyxl>=3.1.0
fpdf2>=2.7.0
python-docx>=0.8.11
PyMuPDF>=1.23.0
Pillow>=10.0.0
shapely>=2.0.0
matplotlib>=3.7.0
reportlab>=4.0.0
# 安全与配置
cryptography>=41.0.0
PyYAML>=6.0
# 测试与构建
pytest>=7.4.0
pytest-cov>=4.1.0
ruff>=0.1.0
black>=23.0.0
pyinstaller>=6.0.0
```

**变更**：删除 `PySide6>=6.5.0`，新增 `flask>=3.0.0` `pywebview>=5.0.0`

### 5.2 `pyproject.toml`

`[project.dependencies]` 同步移除 PySide6，新增 flask + pywebview。

### 5.3 PyInstaller 打包（无 .spec 文件，按需创建）

打包时需 `collect_all` 以下包：flask / pywebview / jinja2 / werkzeug / markupsafe。
排除 PySide6（已不依赖）。
`web/` 目录作为 data files 打包（templates + static + pages）。

---

## 六、验证步骤

### V1. Python 语法检查
```powershell
Get-ChildItem -Recurse -Filter *.py | ForEach-Object { python -m py_compile $_.FullName }
```
所有修改/新建的 Python 文件必须通过编译。

### V2. Flask 应用启动
```powershell
python -c "from webapp import create_app; app = create_app(); print('OK', app.url_map)"
```
应输出 131 条路由规则（含 25 /pages/<name> + 80+ /api/*）。

### V3. 后端 API 自检
```powershell
python -c "from webapp import create_app; app = create_app(); c = app.test_client(); print(c.get('/api/nav').status_code)"
```
应返回 200。

### V4. 桌面应用启动
```powershell
python main.py
```
应：
1. 打印 Flask 服务 URL（如 `http://127.0.0.1:5xxxx/`）
2. 弹出 PyWebView 窗口（1280x800）
3. 显示仪表盘页面（钛金石墨主题）
4. 侧边栏 5 分组 25 项可点击切换

### V5. 路由切换验证
逐页点击侧边栏，确认：
- 每页 HTML 片段正确注入 `#view`
- 每页 JS 模块动态加载并 Alpine 初始化
- 每页 API 调用返回数据（无 404/500）

### V6. AI SSE 流式验证
打开 `#/ai_chat`，发送消息，确认：
- 流式 chunk 逐字渲染
- 结束时显示完成标记

### V7. PySide6 残留检查
```powershell
Get-ChildItem -Recurse -Filter *.py | Select-String "PySide6" | Measure-Object
```
应返回 0（除可能的历史注释外，无任何 `import PySide6`）。

---

## 七、假设与决策

1. **后端零改动**：所有 `webapp/api/*.py`、`backend/*.py`、`pyside_app/services/*.py`、`pyside_app/mvvm/services.py`、`pyside_app/nav_config.py` 保持原样，仅通过前端调用。
2. **ServiceLocator 注册时机**：在 `main.py` 启动时调用 `register_default_services()`，与原逻辑一致。
3. **页面 JS 加载机制**：`appShell._loadPage(key)` 已在 `components.js` 实现 —— fetch HTML 注入 `#view` 后，动态创建 `<script src="/static/js/pages/<key>.js">` 注入 `<head>`，Alpine 自动初始化 `x-data`。
4. **SSE 实现**：`api.js` 的 `API.stream()` 已实现 fetch + ReadableStream + TextDecoder 解析 `data: {...}\n\n`。
5. **Chart.js 主题**：`app.js` 的 `App.createChart()` 已注入钛金石墨主题色（--brand / --info / --success 等）。
6. **PySide6 删除范围**：仅删除 UI 层（pages/components/widgets/shell + mvvm/base·commands·bindings），保留 Service 层与 ServiceLocator。
7. **打包**：当前无 .spec 文件，阶段 6 暂不创建，仅在 requirements.txt / pyproject.toml 同步依赖；如需打包，后续单独创建 spec。
8. **图片资源**：help_center 等页面若需插图，使用项目内置 SVG 图标（Lucide），不引入外部图片。

---

## 八、实施顺序（最终）

1. **阶段 3 批次 A**（dashboard + engineering + ai_chat）→ 验证 V1-V6
2. **阶段 3 批次 B**（progressive_die + cad_tools + drawing_management）
3. **阶段 3 批次 C**（stamping_expert + terminal_design + terminal_toolbox + die_life + mold_3d）
4. **阶段 3 批次 D**（quotation + project + material + statistics + business_integration）
5. **阶段 3 批次 E**（ai_settings）
6. **阶段 3 批次 F**（history + export_center + notification_center + system_admin + health_check + help_center + backup + settings）
7. **阶段 4**（main.py 重写）
8. **阶段 5**（清理 PySide6 UI 代码 + 修改 mvvm/__init__.py）
9. **阶段 6**（requirements.txt + pyproject.toml）
10. **验证 V1-V7** 全量通过

每完成一个批次，运行 V1（语法检查）+ V2（Flask 启动）确保不破坏现有功能。完成全部阶段后运行 V4（桌面启动）+ V5（路由切换）+ V6（SSE）+ V7（PySide6 残留检查）做端到端验证。