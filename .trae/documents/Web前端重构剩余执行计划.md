# 冲压设计辅助工具 —— Web 前端重构剩余执行计划

## 一、Summary 概述

将冲压设计辅助工具的桌面端前端从 PySide6 完全迁移到 HTML/CSS/JS(Alpine.js)技术栈,后端 Flask API(11 蓝图 131 端点)零改动复用,通过 PyWebView 打包为系统型桌面应用。

**核心原则**:后端功能 100% 保留,前端必须调用全部后端功能,布局美观统一(钛金石墨主题)。

---

## 二、Current State Analysis 当前状态分析

### 已完成(前会话)

**前端基础设施(就绪)**:
- `web/static/css/`:tokens.css(主题变量)、base.css(全局重置)、layout.css(Grid 布局)、components.css(组件库 41KB)、pages.css(页面样式)
- `web/static/js/lib/`:alpine.min.js、chart.min.js、lucide.min.js、marked.min.js(4 个 vendored 库)
- `web/templates/index.html`:应用外壳(侧边栏 + 顶栏 + 路由容器)
- `web/static/js/api.js`:API 封装(request/upload/download/stream + Toast 工具)
- `web/static/js/components.js`:Alpine 组件工厂(appShell/toastStore/commandPalette + 10 通用工厂)
- `web/static/js/app.js`:全局工具函数

**已完成的 6 个页面(12 文件)**:
| 页面 key | 中文名 | 调用 API |
|---|---|---|
| dashboard | 仪表盘 | /api/statistics/dashboard-kpis, /api/system/notifications, /api/project, /api/quotation, /api/history/trends |
| engineering | 工程计算 | /api/calc/types, /calculate, /unfold, /springback, /validate-value, /validate-material, /history |
| ai_chat | AI 聊天 | /api/ai/chat/stream(SSE), /api/ai/sessions, /api/ai/prompts |
| progressive_die | 级进模排样 | /api/cad/progressive-die, /api/cad/strip-layout |
| cad_tools | CAD 工具 | /api/cad/auto-draw, /punch-die, /mold-base, /nitrogen-spring, /3d/verify, /3d/load |
| drawing_management | 图纸管理 | /api/drawing/*(13 端点全调用) |

**后端(零改动复用,已确认)**:
- `webapp/api/`:11 蓝图(calculation/material/quotation/project/drawing/ai/system/statistics/history/cad/nav + pages)
- `webapp/desktop.py`:PyWebView 桌面壳(SingleInstance + DesktopAPI + start_desktop),已就绪
- `pyside_app/services/`:10 个 Service(零 PySide6 依赖,保留)
- `pyside_app/mvvm/services.py`:ServiceLocator(零 PySide6 依赖,保留)
- `pyside_app/nav_config.py`:25 页面导航配置(零 PySide6 依赖,保留)

### 待完成

1. **19 个页面**(38 文件:HTML + JS 配对)
2. **main.py 重写**:从 PySide6 入口改为 Flask+PyWebView 入口
3. **删除 PySide6 UI 代码**:pages/components/widgets/shell + mvvm/base·commands·bindings
4. **依赖更新**:requirements.txt + pyproject.toml 移除 PySide6,添加 flask+pywebview
5. **验证**:语法/启动/API/路由/SSE/PySide6 残留检查

---

## 三、Proposed Changes 提议变更

### 阶段 3:创建剩余 19 个页面(38 文件)

#### 批次 C:高级设计组(5 页面,10 文件)

**C1. stamping_expert(模具设计专家)**
- 文件:`web/pages/stamping_expert.html` + `web/static/js/pages/stamping_expert.js`
- 调用 API:
  - `GET /api/calc/types` — 加载计算类型
  - `POST /api/calc/calculate` — 执行计算
  - `POST /api/ai/suggest-design` — AI 设计建议(params)
  - `GET /api/material/unified` — 材料库选择
- 布局:三栏(左:参数表单含材料选择 + 计算类型;中:计算结果卡 + AI 建议卡;右:推荐方案对比)
- 功能:输入冲压参数 → 计算力/展开 → AI 给出模具设计建议(凸模/凹模/间隙/寿命)

**C2. terminal_design(端子设计)**
- 文件:`web/pages/terminal_design.html` + `web/static/js/pages/terminal_design.js`
- 调用 API:
  - `POST /api/cad/punch-die` — 端子模具生成
  - `POST /api/ai/analyze-drawing` — AI 审图(drawing_id)
  - `GET /api/drawing?category=terminal` — 端子图纸列表
  - `POST /api/ai/cad-command` — AI CAD 命令生成(intent)
- 布局:双栏(左:端子参数表单 + 端子图纸列表;右:设计结果 + AI 分析报告)
- 功能:选择/上传端子图纸 → AI 审图分析 → 生成端子模具参数 → 调用 punch-die 生成

**C3. terminal_toolbox(端子工具箱)**
- 文件:`web/pages/terminal_toolbox.html` + `web/static/js/pages/terminal_toolbox.js`
- 调用 API:
  - `GET /api/calc/types` — 加载计算类型
  - `POST /api/calc/calculate` — 执行计算
  - `POST /api/calc/validate-value` — 参数校验
  - `POST /api/calc/validate-material` — 材料校验
  - `POST /api/calc/history` — 保存历史
- 布局:双栏固定比例 520:680(左:工具快捷操作区,按计算类型分组卡片;右:参数表单 + 结果 + 历史记录)
- 功能:端子设计专用计算工具集(冲裁力/弯曲力/成形力/回弹/展开),聚焦端子场景

**C4. die_life(模具寿命预测)**
- 文件:`web/pages/die_life.html` + `web/static/js/pages/die_life.js`
- 调用 API:
  - `POST /api/calc/calculate`(calc_type=die_life)— 寿命预测
  - `GET /api/material/search` — 材料搜索
  - `POST /api/calc/validate-value` — 参数校验
- 布局:上下分栏(上:参数表单 — 材料/冲压次数/刃口硬度/润滑条件;下:寿命预测结果卡 + 趋势 Chart + 维护建议)
- 功能:输入模具材料与工况 → 预测寿命次数/磨损曲线 → 给出维护/更换建议

**C5. mold_3d(3D 模具验证)**
- 文件:`web/pages/mold_3d.html` + `web/static/js/pages/mold_3d.js`
- 调用 API:
  - `POST /api/cad/3d/load` — 加载 3D 模型(model_path)
  - `POST /api/cad/3d/verify` — 验证 3D 模型(model_path)
- 布局:双栏(左:模型路径选择(PathSelector)+ 加载/验证按钮 + 参数;右:模型信息卡 + 验证结果:顶点/面/问题/警告/建议)
- 功能:选择 STEP/IGES 模型文件 → 加载解析 → 干涉/几何验证 → 展示问题清单

#### 批次 D:业务管理组(5 页面,10 文件)

**D1. quotation(报价管理)**
- 文件:`web/pages/quotation.html` + `web/static/js/pages/quotation.js`
- 调用 API(14 端点全覆盖):
  - `GET /api/quotation` — 列表(limit/status)
  - `POST /api/quotation` — 创建
  - `GET /api/quotation/<qid>` — 详情
  - `PUT /api/quotation/<qid>` — 更新
  - `DELETE /api/quotation/<qid>` — 删除
  - `POST /api/quotation/calculate` — 报价计算
  - `POST /api/quotation/weight` — 重量计算
  - `POST /api/quotation/material-cost` — 材料费
  - `POST /api/quotation/<qid>/submit` — 提交审核
  - `POST /api/quotation/<qid>/approve` — 审核通过
  - `POST /api/quotation/<qid>/reject` — 驳回
  - `GET /api/quotation/templates` — 模板列表
  - `POST /api/quotation/templates` — 添加模板
- 布局:表格 + Drawer 详情(列表:编号/客户/金额/状态/时间;详情 Drawer:基础信息 + 计算参数 + 审核流程 + 模板选择)
- 功能:报价单 CRUD + 计算(重量/材料费/总价)+ 审核流程 + 模板管理

**D2. project(项目管理)**
- 文件:`web/pages/project.html` + `web/static/js/pages/project.js`
- 调用 API(7 端点全覆盖):
  - `GET /api/project` — 列表
  - `POST /api/project` — 创建
  - `GET /api/project/<pid>` — 详情
  - `PUT /api/project/<pid>` — 更新
  - `DELETE /api/project/<pid>` — 删除
  - `POST /api/project/<pid>/status` — 设置状态
  - `GET /api/project/<pid>/track` — 状态跟踪
- 布局:看板视图(按状态分列:规划中/进行中/已完成/已暂停)+ 项目详情 Drawer + 状态时间线
- 功能:项目 CRUD + 看板拖拽状态切换 + 状态跟踪时间线

**D3. material(材料管理)**
- 文件:`web/pages/material.html` + `web/static/js/pages/material.js`
- 调用 API(11 端点全覆盖):
  - `GET /api/material` — 列表(category)
  - `GET /api/material/unified` — 统一材料库
  - `GET /api/material/builtin` — 内置材料
  - `GET /api/material/spring-table` — 弹簧表
  - `GET /api/material/search` — 搜索(keyword)
  - `GET /api/material/<id>` — 详情
  - `POST /api/material` — 添加
  - `PUT /api/material/<id>` — 更新
  - `DELETE /api/material/<id>` — 删除
  - `POST /api/material/import` — 导入(文件上传)
  - `POST /api/material/export` — 导出(format)
- 布局:双栏(左:材料分类筛选 + 搜索 + 数据表;右:材料详情/编辑表单 + 弹簧表 Tab)+ 顶部导入/导出按钮
- 功能:材料库 CRUD + 搜索 + 导入(Excel)+ 导出 + 弹簧选型表

**D4. statistics(统计分析)**
- 文件:`web/pages/statistics.html` + `web/static/js/pages/statistics.js`
- 调用 API(6 端点全覆盖):
  - `GET /api/statistics/dashboard-kpis` — KPI
  - `GET /api/statistics/sales` — 销售报表(start/end)
  - `GET /api/statistics/profit` — 利润分析
  - `GET /api/statistics/customers` — 客户统计
  - `GET /api/statistics/products` — 产品统计
  - `GET /api/statistics/calc` — 计算统计
- 布局:Tab 分类(销售/利润/客户/产品/计算)+ 每个 Tab 内 KPI 卡 + Chart 图表(柱状/饼图/折线)
- 功能:多维度统计图表 + 时间范围筛选 + Chart.js 可视化

**D5. business_integration(业务集成)**
- 文件:`web/pages/business_integration.html` + `web/static/js/pages/business_integration.js`
- 调用 API(聚合调用):
  - `GET /api/statistics/dashboard-kpis` — 全局 KPI
  - `GET /api/project` — 项目概览
  - `GET /api/quotation` — 报价概览
  - `GET /api/history/trends` — 活动趋势
  - `GET /api/statistics/customers` — 客户分布
- 布局:Dashboard 风格(顶部 KPI 6 卡 + 中部项目/报价双列表 + 底部趋势 Chart + 客户分布饼图)
- 功能:跨模块数据聚合看板,一页掌握业务全貌

#### 批次 E:AI 设置(1 页面,2 文件)

**E1. ai_settings(AI 设置)**
- 文件:`web/pages/ai_settings.html` + `web/static/js/pages/ai_settings.js`
- 调用 API:
  - `GET /api/ai/prompts` — 提示词列表
  - `POST /api/ai/prompts` — 添加提示词
  - `DELETE /api/ai/prompts/<pid>` — 删除提示词
  - `GET /api/ai/sessions` — 会话列表
  - `DELETE /api/ai/sessions/<sid>` — 删除会话
  - `GET /api/system/params` — 读取 LLM 配置
  - `PUT /api/system/params` — 保存 LLM 配置(provider/api_key/base_url/model)
  - `POST /api/ai/chat` — 测试连接
- 布局:Tab 三分类(基础配置:模型提供商/API 配置/基本参数;高级设置:执行模式/系统提示;资源管理:提示词库 + 会话管理)+ 固定底部操作栏(保存/测试连接/返回/清除)
- 功能:LLM 7 提供商配置 + 提示词库管理 + 会话清理 + 连接测试

#### 批次 F:系统管理组(8 页面,16 文件)

**F1. history(历史记录)**
- 文件:`web/pages/history.html` + `web/static/js/pages/history.js`
- 调用 API(6 端点全覆盖):
  - `GET /api/history` — 历史列表(limit/calc_type)
  - `DELETE /api/history` — 清理(before_date)
  - `GET /api/history/trends` — 趋势(days)
  - `GET /api/history/most-used-materials` — 常用材料
  - `GET /api/history/frequency` — 计算频率
  - `GET /api/history/time-distribution` — 时间分布
- 布局:上下分栏(上:趋势 Chart + 频率 Chart + 时间分布饼图;下:历史记录数据表 + 常用材料列表)+ 顶部清理按钮
- 功能:历史记录浏览 + 多维分析图表 + 按类型/日期筛选 + 批量清理

**F2. export_center(导出中心)**
- 文件:`web/pages/export_center.html` + `web/static/js/pages/export_center.js`
- 调用 API:
  - `POST /api/system/export` — 导出(data/file_path/format)
  - `POST /api/system/report` — 生成报告(report_type/params)
  - `POST /api/material/export` — 材料导出(format)
- 布局:双栏(左:导出类型选择卡片(Excel/CSV/JSON/PDF/Word)+ 数据范围选择 + 输出路径;右:报告模板选择 + 参数配置)
- 功能:多格式导出 + 报告生成 + 路径选择(DesktopAPI)

**F3. notification_center(通知中心)**
- 文件:`web/pages/notification_center.html` + `web/static/js/pages/notification_center.js`
- 调用 API:
  - `GET /api/system/notifications` — 列表(limit/unread_only)
  - `GET /api/system/notifications/unread-count` — 未读数
  - `POST /api/system/notifications/<nid>/read` — 标记已读
  - `POST /api/system/notifications/send` — 发送通知(title/content/type)
- 布局:双栏(左:通知列表(按类型分组:info/warning/error)+ 全部/未读筛选;右:通知详情 + 发送通知表单)
- 功能:通知浏览 + 标记已读 + 发送通知 + 类型筛选

**F4. system_admin(系统管理)**
- 文件:`web/pages/system_admin.html` + `web/static/js/pages/system_admin.js`
- 调用 API:
  - `GET /api/system/params` — 系统参数
  - `PUT /api/system/params` — 更新参数
  - `GET /api/system/logs` — 日志(limit/level)
  - `DELETE /api/system/logs` — 清理日志
  - `POST /api/system/auth/login` — 登录
  - `POST /api/system/auth/logout` — 登出
  - `GET /api/system/auth/permission` — 权限检查
  - `POST /api/system/review/submit` — 提交审核
  - `POST /api/system/review/<rid>/approve` — 审核通过
  - `POST /api/system/review/<rid>/reject` — 驳回
- 布局:Tab 四分类(系统参数/操作日志/用户认证/审核管理)+ 每个 Tab 独立内容区
- 功能:系统参数配置 + 日志查看/清理 + 用户登录/权限 + 审核流程管理

**F5. health_check(健康检查)**
- 文件:`web/pages/health_check.html` + `web/static/js/pages/health_check.js`
- 调用 API:
  - `GET /api/system/params` — 系统状态
  - `GET /api/system/logs?level=ERROR` — 错误日志
  - `GET /api/statistics/dashboard-kpis` — 数据库连通性
  - `GET /api/material` — 材料库连通性
- 布局:健康状态卡网格(数据库/文件系统/材料库/计算引擎/AI 服务/日志系统)+ 详细检查列表
- 功能:各子系统健康状态检查 + 连通性测试 + 错误日志快速查看

**F6. help_center(帮助中心)**
- 文件:`web/pages/help_center.html` + `web/static/js/pages/help_center.js`
- 调用 API:无直接 API(静态帮助内容),可选 `GET /api/system/params` 读取版本信息
- 布局:左侧目录树(快速入门/功能指南/快捷键/FAQ/关于)+ 右侧内容区(Markdown 渲染)
- 功能:静态帮助文档 + 快捷键参考 + 版本信息 + 使用指南

**F7. backup(备份管理)**
- 文件:`web/pages/backup.html` + `web/static/js/pages/backup.js`
- 调用 API:
  - `POST /api/system/backup` — 创建备份(dest_dir)
  - `POST /api/system/restore` — 恢复(backup_path)
  - `GET /api/system/backups` — 备份列表
  - `DELETE /api/system/backups/<bid>` — 删除备份
- 布局:上下分栏(上:操作区 — 备份路径选择 + 创建备份按钮 + 恢复操作;下:备份列表表格 + 操作列)
- 功能:创建备份 + 恢复备份 + 备份列表管理 + 路径选择(DesktopAPI)

**F8. settings(设置)**
- 文件:`web/pages/settings.html` + `web/static/js/pages/settings.js`
- 调用 API:
  - `GET /api/system/params` — 读取配置
  - `PUT /api/system/params` — 保存配置
  - `GET /api/system/logs?limit=1` — 健康检查
- 布局:Tab 三分类(基础配置:数据目录/默认驱动/界面语言;高级设置:日志级别/自动备份/性能参数;资源管理:路径清理/缓存管理)+ 固定底部操作栏(保存/返回)
- 功能:应用全局设置 + 数据目录管理 + 驱动器选择 + 日志/备份策略

---

### 阶段 4:重写 main.py 入口

**文件**:`e:\xmpy\模具冲压设计辅助工具\main.py`

**当前状态**:PySide6 入口(QApplication + MainWindow + Qt 事件循环)

**目标**:Flask + PyWebView 入口

**实现要点**:
- 保留 setup_environment / install_global_exception_hook / init_database / init_config / init_logger 不变
- 移除 PySide6 相关导入(QApplication/QFont/Qt/MainWindow/QMessageBox)
- 保留 Skill 处理器注册 + MVVM 服务层注册(Service 零 PySide6 依赖)
- 替换主入口为 `from webapp.desktop import start_desktop` + `from webapp.app import create_app`
- 执行前先 Read `webapp/app.py` 或 `webapp/__init__.py` 确认 `create_app()` 工厂函数存在

**main.py 新版本核心结构**:
```python
def main():
    setup_environment()
    install_global_exception_hook()
    init_logger()
    config = init_config()
    init_database()
    # 注册 Skill 处理器
    # 注册 MVVM 服务层(ServiceLocator,零 PySide6 依赖)
    # 启动 Flask + PyWebView
    from webapp.desktop import start_desktop
    from webapp.app import create_app
    app = create_app()
    return start_desktop(app)
```

---

### 阶段 5:删除 PySide6 UI 代码 + 修改 mvvm/__init__.py

**删除目录/文件**(PySide6 UI 层):
- `pyside_app/pages/`(整个目录,PySide6 View 页面)
- `pyside_app/components/`(整个目录,PySide6 UI 组件)
- `pyside_app/widgets/`(整个目录,PySide6 自定义小部件)
- `pyside_app/shell/`(整个目录,PySide6 MainWindow)
- `pyside_app/mvvm/base.py`(依赖 QObject/QWidget)
- `pyside_app/mvvm/commands.py`(依赖 QThread/Signal)
- `pyside_app/mvvm/bindings.py`(依赖 QWidget)

**保留**(零 PySide6 依赖):
- `pyside_app/services/`(10 个 Service,后端业务逻辑)
- `pyside_app/mvvm/services.py`(ServiceLocator)
- `pyside_app/mvvm/__init__.py`(需修改)
- `pyside_app/nav_config.py`(导航配置)
- `pyside_app/__init__.py`

**修改 `pyside_app/mvvm/__init__.py`**:
```python
"""MVVM 服务层 v2.0 (Web 版)

PySide6 UI 层已移除,仅保留 ServiceLocator 与 services 子模块。
服务层零 PySide6 依赖,供 Flask API 蓝图调用。
"""

from pyside_app.mvvm.services import ServiceLocator, register_default_services

__all__ = ["ServiceLocator", "register_default_services"]
```

**删除方式**:执行前先 `Get-ChildItem -Recurse` 列出待删目录内容确认,然后用 PowerShell `Remove-Item -Recurse -Force` 删除目录,用 `DeleteFile` 删除单个文件。

---

### 阶段 6:依赖更新

**文件 1**:`e:\xmpy\模具冲压设计辅助工具\requirements.txt`

将第 1 行 `PySide6>=6.5.0` 替换为:
```
Flask>=3.0.0
pywebview>=5.0.0
```
其余依赖(numpy/scipy/pandas/httpx/ezdxf/openpyxl/fpdf2/python-docx/PyMuPDF/cryptography/Pillow/shapely/PyYAML/matplotlib/reportlab/pytest/ruff/black/pyinstaller)保留不变。

**文件 2**:`e:\xmpy\模具冲压设计辅助工具\pyproject.toml`

执行时先 Read 该文件,将 `dependencies` 列表中的 `PySide6>=6.5.0` 替换为 `Flask>=3.0.0` 和 `pywebview>=5.0.0`,其余保留。

---

## 四、Assumptions & Decisions 假设与决策

### 假设
1. `webapp/app.py` 或 `webapp/__init__.py` 提供 `create_app()` 工厂函数(阶段 4 执行时确认)
2. `pyside_app/services/` 下 10 个 Service 确实零 PySide6 依赖(前会话已确认)
3. PyWebView 在 Windows 上使用 EdgeChromium 引擎,支持现代 ES6+
4. 后端 Flask 蓝图通过 `ServiceLocator.get("xxx")` 访问服务,不依赖任何 PySide6 UI 代码

### 决策
1. **前端技术栈**:原生 HTML/CSS/JS + Alpine.js 3.14.1(无构建步骤,vendored 本地库),避免 Node.js 依赖
2. **主题**:沿用钛金石墨主题(#E8943A 钛金橙 + #13131A 石墨基底),与已完成的 6 页面一致
3. **路由**:Hash 路由 `#/page_key` → fetch `/pages/<key>.html` 注入 `#view` → 动态注入 `<script src="/static/js/pages/<key>.js">`
4. **API 调用**:统一使用 `API.get/post/put/del/upload/download/stream` 封装,返回 `data` 字段
5. **页面组件工厂**:每页定义 `function <key>Page() { return {...} }` 挂载到 window,HTML 用 `x-data="<key>Page()"` 引用
6. **PySide6 代码删除策略**:删除 UI 层(pages/components/widgets/shell + mvvm/base·commands·bindings),保留 Service 层(services/ + mvvm/services.py)
7. **打包**:仍用 PyInstaller,spec 文件后续调整(本次不涉及 spec 修改)
8. **批次执行顺序**:C → D → E → F(按导航分组顺序,与用户工作流一致)

---

## 五、Verification 验证步骤

### V1:Python 语法检查
```powershell
Get-ChildItem -Path webapp, pyside_app, main.py -Recurse -Filter *.py | ForEach-Object { python -m py_compile $_.FullName }
```
所有文件应无语法错误。

### V2:Flask 应用启动
```powershell
python -c "from webapp.app import create_app; app = create_app(); print('Flask 启动成功'); print('路由数:', len(list(app.url_map.iter_rules())))"
```
应输出路由数 131。

### V3:API 端点自检
```powershell
python -c "from webapp.app import create_app; app = create_app(); rules = list(app.url_map.iter_rules()); from collections import Counter; print(Counter(r.endpoint.split('.')[0] for r in rules))"
```
应输出 11 蓝图分布。

### V4:桌面应用启动
```powershell
python main.py
```
应启动 PyWebView 窗口,显示仪表盘页面,无 PySide6 导入错误。

### V5:页面路由验证
在 PyWebView 中访问 25 个路由,每个页面应正确加载 HTML + JS,无 404。

### V6:SSE 流式验证
AI 聊天页面发送消息,应看到流式打字效果(chunk 逐字显示)。

### V7:PySide6 残留检查
```powershell
Get-ChildItem -Path webapp, pyside_app, main.py -Recurse -Filter *.py | Select-String -Pattern "PySide6|QApplication|QWidget|QThread" | Select-Object -First 20
```
应无任何 PySide6 残留(除可能的历史注释外)。

---

## 六、实施顺序与文件清单

| 步骤 | 内容 | 文件数 | 优先级 |
|---|---|---|---|
| 1 | 批次 C:stamping_expert + terminal_design + terminal_toolbox + die_life + mold_3d | 10 | 高 |
| 2 | 批次 D:quotation + project + material + statistics + business_integration | 10 | 高 |
| 3 | 批次 E:ai_settings | 2 | 高 |
| 4 | 批次 F:history + export_center + notification_center + system_admin + health_check + help_center + backup + settings | 16 | 高 |
| 5 | 阶段 4:main.py 重写 | 1 | 高 |
| 6 | 阶段 5:删除 PySide6 UI 代码 + 修改 mvvm/__init__.py | -7 目录/文件 | 高 |
| 7 | 阶段 6:requirements.txt + pyproject.toml | 2 | 高 |
| 8 | 验证 V1-V7 | - | 高 |

**总产出**:38 个页面文件 + 1 个 main.py + 1 个 mvvm/__init__.py + 2 个依赖文件 = 42 文件变更

**文件创建模式**(沿用前会话验证过的流程):
1. PowerShell `New-Item -ItemType File -Path <path> -Force` 批量创建空文件
2. `Read` 工具读取空文件(返回空文件警告)
3. `Write` 工具并行写入内容(每批 2-4 文件)

**页面文件模板**(基于已完成的 6 页面模式):
- HTML:`<section class="page-container" x-data="<key>Page()" x-init="init()" x-cloak>...`
- JS:`function <key>Page() { return { ...state, async init() {...}, ...methods }; } window.<key>Page = <key>Page;`
