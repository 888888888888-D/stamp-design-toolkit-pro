# 冲压设计辅助工具箱 Pro · PySide6 → Web 迁移方案

## Context（背景）

**项目现状**：当前项目使用 Python + PySide6 + SQLite 实现，5 层架构（core/backend/pyside_app/config/scripts），25 个 PySide6 页面 + 50+ 个 backend 业务模块 + 10 个 Service 类。

**用户需求**：
1. 删除所有 PySide6 前端代码
2. 用 HTML/CSS/JS 重新设计前端，布局要好看
3. 后端功能**必须完全保留不变**，且**全部功能必须被调用**
4. 做成"系统型"桌面应用
5. 必须打包为桌面应用，用户数据存 `%APPDATA%\StampDesignToolkit\`

**已确认技术决策**：
- 后端 API 框架：**Flask**
- 桌面壳：**PyWebView** 包装为原生桌面应用
- 前端技术栈：**原生 HTML/CSS/JS + Alpine.js**（无构建步骤）
- 迁移范围：**一次性全部迁移 25 个页面**

**核心约束**：保留 `backend/`、`core/`、`config/`、`pyside_app/services/`、`pyside_app/mvvm/services.py`、`pyside_app/nav_config.py` 零改动。

---

## 1. 目录结构

### 1.1 保留不变（后端 100% 保留）
- `backend/` — 50+ 业务模块，纯 Python，零改动
- `core/` — 基础设施（logger, config_manager, app_paths, common_data, result_labels）
- `config/` — 配置文件（ai_prompts.py, knowledge_base.json, layers.json, standard_parts.json, tolerances.json）
- `pyside_app/services/` — 10 个 Service 类（CalculationService, MaterialService, QuotationService, ProjectService, DrawingService, AIService, SystemService, StatisticsService, HistoryService, CADService），零改动
- `pyside_app/mvvm/services.py` — ServiceLocator，零改动
- `pyside_app/nav_config.py` — 导航配置（5 分组 25 项 + settings），作为前后端共享数据源，零改动
- `app/resources/` — 图标资源
- `locales/`、`drawings/`

### 1.2 新建
```
webapp/                     # Flask API 层 + PyWebView 桌面壳
├── __init__.py             # create_app() 工厂，注册服务+蓝图+错误处理
├── server.py               # FlaskServer（werkzeug make_server，后台线程）
├── desktop.py              # PyWebView 窗口 + 单实例锁 + 退出清理 + JS API 桥
├── response.py             # ok()/fail() 统一响应 {success,data,error}
├── cors.py                 # 轻量 CORS 中间件
└── api/                    # 11 个蓝图（每 Service 一个 + nav + pages）
    ├── calculation.py      # /api/calc/*
    ├── material.py         # /api/material/*
    ├── quotation.py        # /api/quotation/*
    ├── project.py          # /api/project/*
    ├── drawing.py          # /api/drawing/*（含上传/下载/预览）
    ├── ai.py               # /api/ai/*（含 SSE 流式）
    ├── system.py           # /api/system/*
    ├── statistics.py       # /api/statistics/*
    ├── history.py          # /api/history/*
    ├── cad.py              # /api/cad/*
    ├── nav.py              # /api/nav（导出 nav_config 为 JSON）
    └── pages.py            # /pages/<name>（提供 HTML 片段）

web/                        # 前端静态资源
├── templates/
│   └── index.html          # 应用外壳（侧边栏+顶栏+内容区+状态栏）
├── static/
│   ├── css/
│   │   ├── tokens.css      # CSS 变量（从 tokens.py 机械转换，钛金石墨主题）
│   │   ├── base.css        # 重置 + 全局 + 滚动条
│   │   ├── layout.css      # CSS Grid 布局
│   │   ├── components.css  # Card/FormRow/Table/Modal/Tabs/Toast 等
│   │   └── pages.css       # 页面专属样式
│   ├── js/
│   │   ├── lib/            # vendored 第三方库（无构建）
│   │   │   ├── alpine.min.js
│   │   │   ├── lucide.min.js
│   │   │   ├── chart.min.js
│   │   │   └── marked.min.js
│   │   ├── app.js          # hash 路由 + 全局状态 + 快捷键 + Toast store
│   │   ├── api.js          # fetch 封装 + SSE 流式 + 上传 + 错误处理
│   │   ├── components.js   # Alpine 组件工厂（card/formRow/table/modal...）
│   │   └── pages/          # 25 个页面 Alpine data 模块
│   │       ├── dashboard.js
│   │       ├── engineering.js
│   │       └── ... (25 个)
└── pages/                  # 25 个 HTML 片段（fetch 注入 #view）
    ├── dashboard.html
    ├── engineering.html
    └── ... (25 个)

stamp_design_toolkit.spec   # PyInstaller spec（新）
```

### 1.3 删除
- `pyside_app/pages/`（25 页面 + cad/ 子目录）
- `pyside_app/components/`（buttons/cards/feedback/forms/icons/layout/tables/theme/tokens）
- `pyside_app/widgets/`（ai_assistant_panel/command_palette/professional_dialog/toast）
- `pyside_app/shell/`（main_window/sidebar/status_bar/tab_widget/context_toolbar）
- `pyside_app/styles.py`
- `pyside_app/mvvm/{base.py,bindings.py,commands.py,__init__.py}`（保留 services.py）
- `qss/`、`styles/`
- 修改 `pyside_app/__init__.py` 与 `pyside_app/mvvm/__init__.py` 为最小内容

---

## 2. Flask API 层设计

### 2.1 统一响应格式（`webapp/response.py`）
```python
def ok(data=None, meta=None):  return jsonify({"success":True,  "data":data, "error":None})
def fail(error, status=400):   return jsonify({"success":False, "data":None,  "error":error}), status
```
Service 方法返回 `{"error":...}` 或纯数据，蓝图层归一化：含 `error` 键则 `fail()`，否则 `ok()`。

### 2.2 ServiceLocator 集成（`webapp/__init__.py`）
```python
def create_app():
    app = Flask(__name__, template_folder=..., static_folder=...)
    from pyside_app.mvvm.services import register_default_services
    register_default_services()          # 等价原 main.py 的 MVVM 注册
    install_cors(app); register_blueprints(app); _register_error_handlers(app)
    @app.route("/")  def index(): return render_template("index.html")
    return app
```

### 2.3 API 端点清单（80+ 端点）

#### calculation（`/api/calc`）
- `GET /types` → `get_calc_types()`
- `POST /calculate` `{calc_type,params}` → `calculate()`
- `POST /unfold` `{params}` → `calculate_unfold()`
- `POST /springback` `{params}` → `predict_springback()`
- `POST /validate-value` `{value,min,max,name}` → `validate_value()`
- `POST /validate-material` `{material}` → `validate_material()`
- `POST /history` `{calc_type,params,result}` → `save_history()`
- `GET /history?limit=&calc_type=` → `get_history()`

#### material（`/api/material`）
`GET /`、`GET /unified`、`GET /builtin`、`GET /spring-table`、`GET /search?keyword=`、`GET /<id>`、`POST /`、`PUT /<id>`、`DELETE /<id>`、`POST /import`(multipart)、`POST /export`

#### quotation（`/api/quotation`）
`POST /calculate`、`POST /weight`、`POST /material-cost`、`GET /`、`GET /<id>`、`POST /`、`PUT /<id>`、`DELETE /<id>`、`POST /<id>/submit`、`POST /<id>/approve`、`POST /<id>/reject`、`GET /templates`、`POST /templates`

#### project（`/api/project`）
`GET /`、`GET /<id>`、`POST /`、`PUT /<id>`、`DELETE /<id>`、`POST /<id>/status`、`GET /<id>/track`

#### drawing（`/api/drawing`） — 含文件上传/下载
- `GET /`、`GET /search?keyword=`、`GET /<id>`、`DELETE /<id>`
- `POST /upload`(multipart，先落盘到 `%APPDATA%\StampDesignToolkit\uploads\`，再传路径给 Service)
- `POST /batch-upload`、`POST /<id>/classify`、`POST /<id>/version`、`GET /<id>/versions`
- `GET /<id>/download`(send_file)、`GET /<id>/preview`(send_file)
- `GET /formats`、`GET /wear-parts`、`GET /high-speed-parts`

#### ai（`/api/ai`） — 含 SSE 流式
- `POST /chat` → 同步对话
- **`POST /chat/stream`** → SSE 流式（`Response(stream_with_context(generate()), mimetype="text/event-stream")`），每 chunk `data: {"chunk":"..."}\n\n`，结尾 `data: {"done":true}\n\n`
- `POST /prepare`、`GET /prompts`、`POST /prompts`、`DELETE /prompts/<id>`
- `GET /sessions`、`POST /sessions`、`DELETE /sessions/<id>`
- `POST /analyze-drawing`、`POST /suggest-design`、`POST /cad-command`

#### system（`/api/system`）
`GET/PUT /params`、`GET /logs`、`DELETE /logs`、`POST /backup`、`POST /restore`、`GET /backups`、`DELETE /backups/<id>`、`POST /export`、`POST /report`、`GET /notifications`、`GET /notifications/unread-count`、`POST /notifications/<id>/read`、`POST /notifications/send`、`POST /review/submit`、`POST /review/<id>/approve`、`POST /review/<id>/reject`、`POST /auth/login`、`POST /auth/logout`、`GET /auth/permission`

#### statistics（`/api/statistics`）
`GET /dashboard-kpis`、`GET /sales`、`GET /profit`、`GET /customers`、`GET /products`、`GET /calc`

#### history（`/api/history`）
`GET /trends`、`GET /most-used-materials`、`GET /frequency`、`GET /time-distribution`、`GET /`、`DELETE /`

#### cad（`/api/cad`）
`POST /auto-draw`、`POST /punch-die`、`POST /mold-base`、`POST /nitrogen-spring`、`POST /progressive-die`、`POST /strip-layout`、`POST /3d/verify`、`POST /3d/load`

#### 辅助
- `GET /api/nav` → 序列化 `PRO_NAV_CONFIG + _STANDALONE_NAV_ITEMS`
- `GET /pages/<name>` → 返回 `web/pages/<name>.html` 片段

### 2.4 错误处理
全局 `@app.errorhandler(Exception)` 返回 `fail(500)`；每个端点 try/except 包裹 Service 调用。

### 2.5 Flask 服务器（`webapp/server.py`）
`FlaskServer` 用 `werkzeug.make_server(host, 0, app, threaded=True)`，`port=0` 让 OS 分配空闲端口；`threading.Thread(daemon=True)` 后台运行；`shutdown()` 方法清理。

---

## 3. 前端架构设计

### 3.1 路由方案：Hash 路由
`location.hash = "#/dashboard"` → fetch `/pages/dashboard.html` 注入 `#view` → 动态注入 `<script src="/static/js/pages/dashboard.js">` → `lucide.createIcons()` → 侧边栏高亮。

### 3.2 页面布局（CSS Grid 三行两列）
```
┌──────────────────────────────────────┐
│ Topbar (56px, 跨两列)                 │
├──────────┬───────────────────────────┤
│ Sidebar  │  Content (#view, 可滚动)   │
│ (260px)  │                            │
├──────────┴───────────────────────────┤
│ Statusbar (28px, 跨两列)              │
└──────────────────────────────────────┘
```
侧边栏可折叠至 64px。

### 3.3 组件系统（Alpine x-data 工厂）
`web/static/js/components.js` 定义工厂函数：
- **Card**（含 collapsed 折叠态）
- **FormRow**（标签 140px 右对齐 + input flex:1 + unit 40px）
- **dataTable**（排序/分页/loading）
- **Modal**（open/close/title）
- **Toast store**（success/error/warning/info，3s 自动消失）
- **Tabs / Collapsible / ActionBar / FilterBar / ValidatedInput / PathSelector**

### 3.4 API 调用封装（`web/static/js/api.js`）
- `API.get/post/put/del(path, ...)` — 统一 fetch + JSON + 错误提示
- `API.stream(path, body, onChunk)` — SSE 流式（fetch + ReadableStream 解析 `data: ...\n\n`）
- `API.upload(path, file, extra)` — multipart FormData

### 3.5 主题 CSS 变量（`web/static/css/tokens.css`）
由 `pyside_app/components/tokens.py` 的 COLORS/SIZES 机械转换，钛金石墨主题：
- 背景：`#13131A` / `#1B1B24` / `#242431` / `#2E2E3C` / `#383848`
- 品牌色（钛金橙）：`#E8943A` / `#F5A85B` / `#C77A28`
- 语义色：`#4ADE80`(成功) / `#FACC15`(警告) / `#F87171`(危险) / `#60A5FA`(信息)
- 文字四级：`#F5F5F7` / `#C7C7CC` / `#8E8E93` / `#4A4A52`
- 字体：`Microsoft YaHei, 微软雅黑, sans-serif`
- 间距：4/8/12/16/20/24/32（8px 栅格）
- 圆角：4/6/8/12/16
- 组件高度：input 36 / btn sm30-md36-lg44 / sidebar 260 / tab 40 / table-row 36
- 三级按钮：`.btn-primary`(品牌渐变) / `.btn-secondary`(线框) / `.btn-text`(文字链接)

### 3.6 图标方案
**Lucide Icons** vendored 到 `web/static/js/lib/lucide.min.js`，用法 `<i data-lucide="calculator"></i>`，DOM 注入后调用 `lucide.createIcons()`。

25 个页面图标映射（部分）：
- dashboard→layout-dashboard, engineering→calculator, progressive_die→layers, cad_tools→pen-tool
- quotation→receipt, project→folder-kanban, material→package, statistics→bar-chart-3
- ai_chat→sparkles, ai_settings→settings-2, history→history, settings→settings

### 3.7 全局快捷键
- `Ctrl+P` 命令面板
- `Ctrl+Shift+A` AI 助手面板
- `F5` 刷新当前页
- `F11` 全屏（调 `window.pywebview.api.toggle_fullscreen()`）
- `Ctrl+,` 设置

### 3.8 PyWebView JS Bridge
`webapp/desktop.py` 注册 `DesktopAPI` 类，暴露给 JS：
- `pick_open_path(title, filter)` / `pick_save_path(title, filter)` / `pick_folder(title)` — 原生文件对话框
- `toggle_fullscreen()` / `open_external(url)` / `get_user_data_dir()`

---

## 4. 25 个页面设计

每页统一模式：HTML 片段 + 同名 JS 模块。重点详细设计 5 个核心页面。

### 4.1 页面总览

| 分组 | page_key | 主要区块 | API 端点 | 复用组件 |
|---|---|---|---|---|
| 设计核心 | dashboard | KPI 条×6 / 工具入口墙 / 通知+项目双栏 | `/statistics/dashboard-kpis`, `/system/notifications`, `/project`, `/nav` | StatCard, ToolCard, Card |
| 设计核心 | engineering | Tabs(13+4 计算类型) / 参数表单 / 结果卡 / 历史侧栏 | `/calc/types`, `/calc/calculate`, `/calc/history` | Tabs, FormRow, ValidatedInput, ResultCard, ActionBar |
| 设计核心 | progressive_die | 工序列表 / 排样参数 / 条料预览 SVG / 工位表 | `/cad/progressive-die`, `/cad/strip-layout` | Card, FormRow, Table, SVG |
| 设计核心 | cad_tools | Tabs(5 工具集) / 参数表单 / PathSelector / 结果 | `/cad/auto-draw`, `/cad/punch-die`, `/cad/mold-base`, `/cad/nitrogen-spring` | Tabs, FormRow, PathSelector, ResultCard |
| 设计核心 | drawing_management | 上传区 / 筛选栏 / 表格 / 详情抽屉 / 版本列表 / 预览 | `/drawing/*` | FilterBar, Table, Drawer, Dropzone |
| 高级设计 | stamping_expert | 工况表单 / 推荐结果 / BOM 表 | `/cad/punch-die`, `/ai/suggest-design` | FormRow, ResultCard, Table |
| 高级设计 | terminal_design | 端子类型选择 / 参数表单 / 展开图 / 工艺表 | `/calc/unfold`, `/cad/auto-draw` | RadioCard, FormRow, SVG, Table |
| 高级设计 | terminal_toolbox | 工具网格×9 / 弹窗表单 | `/calc/calculate`, `/cad/*` | Card grid, Modal |
| 高级设计 | die_life | 参数表单 / 寿命结果 / 磨损曲线 / 维护建议 | `/calc/calculate`(die_life) | FormRow, Chart, ResultCard |
| 高级设计 | mold_3d | 模型上传 / 3D 预览占位 / 干涉检查 | `/cad/3d/verify`, `/cad/3d/load` | PathSelector, ResultCard |
| 业务管理 | quotation | 参数表单 / 计算结果 / 报价单列表 / 详情抽屉 / 审核 | `/quotation/*` | FormRow, Table, Drawer, ActionBar, StatusTag |
| 业务管理 | project | 项目卡片网格 / 新建弹窗 / 详情 / 状态时间线 | `/project/*` | Card grid, Modal, Timeline |
| 业务管理 | material | 筛选栏 / 材料表 / 内置库 Tabs / 导入导出 / 编辑 | `/material/*` | FilterBar, Table, Modal, Tabs |
| 业务管理 | statistics | 日期范围 / KPI 卡 / 销售柱图 / 利润折线 / 客户表 | `/statistics/*` | Chart, Table, KpiCard |
| 业务管理 | business_integration | 集成状态卡 / ERP/MES 配置 / 接口日志 | `/system/params` | Card, FormRow, Table |
| AI 助手 | ai_chat | 会话列表 / 消息流 / 输入框 / 流式渲染 / 提示词库 | `/ai/chat/stream`(SSE), `/ai/sessions`, `/ai/prompts` | ChatBubble, Drawer, Markdown |
| AI 助手 | ai_settings | 模型配置表单 / 提示词管理表 / 测试连接 | `/ai/prompts`, `/ai/chat` | FormRow, Table, Modal |
| 系统管理 | history | 趋势图 / 历史表 / 清理操作 / 材料使用排行 | `/history/*` | Chart, Table, FilterBar, ActionBar |
| 系统管理 | export_center | 导出类型卡 / 参数表单 / 格式选择 / 历史 | `/system/export`, `/system/report` | Card, FormRow, PathSelector |
| 系统管理 | notification_center | 未读过滤 / 通知表 / 标记已读 | `/system/notifications/*` | FilterBar, Table |
| 系统管理 | system_admin | 用户卡 / 权限表 / 系统参数 / 操作日志 | `/system/auth/*`, `/system/logs`, `/system/params` | Card, FormRow, Table |
| 系统管理 | health_check | 健康指标卡 / 依赖检查表 / 自检按钮 | `/system/params` | StatusCard, Table |
| 系统管理 | help_center | 分类卡 / FAQ 折叠 / 快捷键表 / 版本信息 | 静态 + `/api/nav` | Collapsible, Card |
| 系统管理 | backup | 备份列表 / 立即备份 / 恢复 / 删除 | `/system/backup`, `/system/backups`, `/system/restore` | Table, ActionBar, Modal |
| 独立 | settings | Tabs(通用/外观/路径/AI/关于) / 表单 | `/system/params`, `/nav` | Tabs, FormRow, PathSelector |

### 4.2 核心页面示范：dashboard.html
- **PageHeader**：标题 + 副标题 + [刷新]按钮
- **KPI 指标条**：6 张 StatCard（计算次数/模具设计/材料利用率/报价数/活跃项目/系统健康）
- **工具入口墙**：4 组 Card，每组 ToolCard 网格，从 `/api/nav` 加载
- **双栏**：最近通知列表 + 最近项目列表
- 调用：`API.get("/statistics/dashboard-kpis")`、`API.get("/nav")`、`API.get("/system/notifications", {limit:5})`、`API.get("/project", {limit:5})`

### 4.3 核心页面示范：engineering.html
- **Tabs**：13 计算类型 + 4 特殊（折弯展开/拉伸展开/表达式/模具寿命）
- **参数表单**：前端维护 `fieldSchemas` 字典，按 activeType 动态渲染 FormRow
- **结果卡片**：主结果大字 + 单位 + 辅助结果网格 + 公式 + 安全状态徽章
- **历史侧栏**：最近 20 条，点击复用参数
- **ActionBar**：[计算][保存历史][重置]
- 调用：`API.get("/calc/types")`、`API.post("/calc/calculate", {calc_type, params})`、`API.get("/calc/history", {limit:20})`、`API.post("/calc/history", {...})`

### 4.4 核心页面示范：quotation.html
- 参数表单 Card（材料/厚度/重量/工序/管理费率/利润率/税率）
- 计算结果 Card（KPI 网格：材料费/加工费/管理费/利润/税额/总价）
- 报价单列表 Table + 搜索 + 状态筛选
- 详情抽屉（明细 + 审核操作：提交/通过/驳回）
- ActionBar：[计算][保存报价单][导出 PDF]

### 4.5 核心页面示范：ai_chat.html
- 左侧会话列表 Drawer（240px）
- 中间消息流（user 右 / assistant 左，Markdown 渲染，流式追加）
- 右侧提示词库 Drawer（可折叠）
- 底部输入区 + 发送 + 清空 + 导出
- **SSE 流式关键代码**：
```javascript
async send() {
  this.messages.push({role:"user", content:this.input});
  this.messages.push({role:"assistant", content:""});
  const idx = this.messages.length - 1;
  this.input = ""; this.streaming = true;
  try {
    await API.stream("/ai/chat/stream",
      {message: msg, context:{session_id:this.activeSessionId}},
      (chunk) => { this.messages[idx].content += chunk; this.scrollToBottom(); }
    );
  } finally { this.streaming = false; }
}
```

### 4.6 核心页面示范：cad_tools.html
- Tabs：5 工具集（自动绘图/冲裁模生成/模架选型/氮气弹簧选型/级进模设计）
- 参数表单 Card（按 Tab 切换字段）
- 输出路径 PathSelector（调 `window.pywebview.api.pick_save_path()`）
- 结果区：文件路径 / 组件清单 / 选型结果 / 规格 / 工位+SVG
- ActionBar：[执行][重置][导出]

---

## 5. PyWebView 集成（`webapp/desktop.py`）

```python
class SingleInstance:
    LOCK_PORT = 52147  # 绑定 127.0.0.1:52147，bind 失败即二次启动
    def acquire(self): ...
    def release(self): ...

class DesktopAPI:
    """暴露给 JS 的原生能力桥接"""
    def pick_open_path(self, title, filter): ...
    def pick_save_path(self, title, filter): ...
    def pick_folder(self, title): ...
    def toggle_fullscreen(self): ...
    def open_external(self, url): ...
    def get_user_data_dir(self): ...

def start_desktop(app, host="127.0.0.1"):
    lock = SingleInstance()
    if not lock.acquire(): sys.exit(0)              # 单实例
    server = FlaskServer(app, host, port=0); server.start()  # OS 分配端口
    url = f"http://127.0.0.1:{server.port}/"
    # 轮询等待 Flask 就绪（避免白屏）
    window = webview.create_window(
        title="冲压设计辅助工具箱 Pro v2.0",
        url=url, width=1280, height=800, min_size=(1024,600),
        icon=..., 
    )
    webview.start(debug=False, http_server=True)    # 阻塞
    server.shutdown(); lock.release()
```

---

## 6. main.py 改造

完全重写，移除 PySide6，保留初始化步骤：

```python
def main():
    init_logger()                    # 保留
    install_exception_hook()         # 保留
    init_config()                    # 保留
    init_database()                  # 保留
    register_skills()                # 保留（backend.skill_handlers）
    from webapp import create_app
    app = create_app()               # 内部调用 register_default_services()
    from webapp.desktop import start_desktop
    start_desktop(app)               # 阻塞，启动 PyWebView
    return 0
```

移除：QApplication、QFont、QSS 加载、MainWindow、Qt 事件循环、QMessageBox。

---

## 7. PyInstaller 打包（`stamp_design_toolkit.spec`）

关键点：
- `collect_all("pywebview")` 收集 Windows EdgeChromium 后端 DLL
- `collect_all("flask")` + `collect_all("jinja2")`
- `datas` 添加：`web/`, `config/`, `locales/`, `app/resources/`, `drawings/`, `pyside_app/services/`, `pyside_app/mvvm/services.py`, `pyside_app/nav_config.py`
- `excludes=["PySide6","shiboken6","PyQt6","PyQt5"]` 减小体积 200MB+
- `hiddenimports`：所有 backend 模块（用脚本扫描 `backend/*.py` 自动生成）+ flask/werkzeug/jinja2/markupsafe + `webview.platforms.edgechromium`
- `console=False`，`icon="app/resources/app.ico"`
- `core/app_paths.get_app_root()` 已处理 `_MEIPASS`，Flask `template_folder`/`static_folder` 用绝对路径

**依赖更新**：
- `requirements.txt` / `pyproject.toml` 移除 `PySide6`，新增 `flask>=3.0.0`、`pywebview>=4.4.0`

---

## 8. 实施步骤

按依赖顺序执行，每步可独立验证。

### 阶段 A：地基（不破坏现有 PySide6 应用）
- A1. 新建 `webapp/` 骨架（`__init__.py`、`response.py`、`cors.py`、`server.py`、`desktop.py`、`api/`）
- A2. `create_app()` + ServiceLocator 集成
- A3. 实现 `webapp/api/calculation.py` 全部端点
- A4. `web/templates/index.html` 外壳 + `tokens.css` + `layout.css` + `base.css`
- A5. hash 路由 + `dashboard.html` + `dashboard.js` 示范页

### 阶段 B：API 全量铺开
- B1. material/quotation/project/statistics/history/system 6 个蓝图
- B2. drawing 蓝图（含上传/下载/预览）
- B3. ai 蓝图（含 SSE）
- B4. cad 蓝图
- B5. nav.py + pages.py 辅助蓝图

### 阶段 C：前端组件库
- C1. `components.js`：Card/FormRow/Table/Modal/Tabs/Collapsible/ActionBar/FilterBar
- C2. Toast store + ValidatedInput + PathSelector
- C3. `api.js` 完整实现（stream/upload）
- C4. vendor Alpine.js / Lucide / Chart.js / marked.js
- C5. 5 个核心页面 HTML+JS（dashboard/engineering/quotation/ai_chat/cad_tools）

### 阶段 D：剩余 20 个页面
- D1. progressive_die / drawing_management
- D2. stamping_expert / terminal_design / terminal_toolbox / die_life / mold_3d
- D3. project / material / statistics / business_integration
- D4. ai_settings
- D5. history / export_center / notification_center / system_admin / health_check / help_center / backup / settings

### 阶段 E：桌面壳集成
- E1. `webapp/desktop.py` 完整实现（单实例锁+PyWebView+API桥）
- E2. 重写 `main.py`
- E3. 全局快捷键 + 命令面板 + AI 助手面板
- E4. 路径选择器原生桥接

### 阶段 F：删除旧代码 + 打包
- F1. 删除 `pyside_app/{pages,components,widgets,shell,styles.py}` + `qss/` + `styles/` + `pyside_app/mvvm/{base,bindings,commands}.py`
- F2. 修改 `pyside_app/__init__.py`、`pyside_app/mvvm/__init__.py` 为最小内容
- F3. 更新 `requirements.txt`、`pyproject.toml`
- F4. 编写 `stamp_design_toolkit.spec`
- F5. PyInstaller 打包验证

---

## 9. 验证方案

### 9.1 启动验证
- `python main.py` → PyWebView 窗口弹出，显示 dashboard，无白屏
- Flask 独立：`python -c "from webapp import create_app; create_app().run()"` → 浏览器访问看到外壳
- 单实例：同时启动两次，第二次立即退出
- 数据目录：`%APPDATA%\StampDesignToolkit\` 含 config.json / calculation_history.db / logs/ / drawings/

### 9.2 各页面功能验证（25 页）
每页验证：① 渲染无报错 ② 调用 API 成功 ③ CRUD 闭环 ④ 异常提示正确
关键页：
- dashboard：6 KPI 显示数值，工具入口墙点击跳转
- engineering：13 Tab 表单字段正确，计算返回结果，历史侧栏更新
- quotation：计算明细正确，报价单 CRUD 闭环，审核状态流转
- ai_chat：SSE 流式逐字渲染，会话切换，提示词应用
- cad_tools：5 Tab 切换，PathSelector 调起原生对话框，自动绘图返回文件路径
- drawing_management：上传 .dxf 成功，列表更新，下载能打开，预览图显示
- material：列表/搜索/新建/编辑/删除/导入/导出闭环

### 9.3 API 端点验证
PowerShell 批量 curl 验证 80+ 端点：
- 全部 GET 返回 200 + `success:true`
- POST 参数缺失返回 `success:false` + 友好 error
- 上传端点 multipart 正确接收
- SSE 端点 `Content-Type: text/event-stream`，持续接收 chunk
- 错误端点返回 4xx + `{success:false}`

### 9.4 打包验证
- `pyinstaller stamp_design_toolkit.spec` → 生成 `dist/StampDesignToolkitPro/`
- 双击 exe → 窗口弹出，无黑框，无缺失 DLL
- 资源：`sys._MEIPASS` 下 web/、config/、pyside_app/services/ 均存在
- 数据：写入计算历史后 `%APPDATA%\StampDesignToolkit\calculation_history.db` 更新
- 体积：< 250MB（移除 PySide6 后显著缩小）

### 9.5 回归验证（后端功能保留）
- `pytest tests/` 全部通过
- `python tools/verify_integration.py` 通过
- `python scripts/check_db.py` 通过
- 数据库 schema 与迁移前一致

---

## 10. 关键文件清单

实现时最关键的 5 个文件（绝对路径）：
- `e:\xmpy\模具冲压设计辅助工具\pyside_app\mvvm\services.py` — ServiceLocator，Flask 集成核心，零改动复用
- `e:\xmpy\模具冲压设计辅助工具\pyside_app\services\calculation_service.py` — 10 个 Service 的接口范式，API 蓝图按其方法签名 1:1 暴露
- `e:\xmpy\模具冲压设计辅助工具\pyside_app\components\tokens.py` — 主题令牌，机械转换为 `tokens.css`
- `e:\xmpy\模具冲压设计辅助工具\pyside_app\nav_config.py` — 25 页导航数据源，`/api/nav` 直接序列化
- `e:\xmpy\模具冲压设计辅助工具\core\app_paths.py` — `%APPDATA%\StampDesignToolkit\` 与 `_MEIPASS` 路径处理

辅助关键文件：
- `e:\xmpy\模具冲压设计辅助工具\pyside_app\services\ai_service.py` — SSE 流式接口签名（`chat_stream` 生成器）
- `e:\xmpy\模具冲压设计辅助工具\pyside_app\services\drawing_service.py` — 文件上传/下载接口签名（接收路径非内容）
- `e:\xmpy\模具冲压设计辅助工具\pyside_app\shell\main_window.py` — `_load_page` 的 25 个 elif 分支，Web 路由表 1:1 映射来源
- `e:\xmpy\模具冲压设计辅助工具\main.py` — 入口重写目标
- `e:\xmpy\模具冲压设计辅助工具\requirements.txt` — 依赖增删目标

---

## 11. 风险与缓解

| 风险 | 缓解 |
|---|---|
| Service 单例 + Flask 多线程 SQLite 锁竞争 | `backend/database.py` 已有 `_retry_on_io_error`；高频写场景用 `check_same_thread=False` + WAL 模式 |
| PyWebView 在某些 Windows 版本 EdgeChromium 缺失 | spec `collect_all("pywebview")`；运行时检测并提示安装 WebView2 Runtime |
| SSE 在 PyWebView 中可能被缓冲 | 响应头 `X-Accel-Buffering: no` + `Cache-Control: no-cache`；chunk 末尾强制 `\n\n` |
| Alpine.js 大列表性能 | 25 页懒加载（路由切换才注入 JS）；表格 >500 行用虚拟滚动 |
| 文件上传大文件超时 | Flask 默认无超时；超大文件先落盘再调 Service |
| 打包后 backend 动态 import 缺失 | spec `hiddenimports` 用脚本自动扫描 `backend/*.py` 生成清单 |

---

## 执行说明

本方案工作量较大（约 25-30 人日规模），单次会话中会**完整执行所有阶段 A-F**，按以下顺序交付：
1. 先建立 Flask API 层 + 前端外壳 + 1 个示范页（阶段 A）→ 可启动验证
2. 铺开全部 11 个 API 蓝图（阶段 B）→ API 完整
3. 前端组件库 + 5 核心页面（阶段 C）→ 核心功能可用
4. 剩余 20 个页面（阶段 D）→ 全部页面就绪
5. PyWebView 桌面壳 + main.py 重写（阶段 E）→ 桌面应用可运行
6. 删除旧代码 + 打包配置（阶段 F）→ 迁移完成

每个阶段完成后会阶段性验证，最终交付一个可启动、可打包、25 页全功能、后端 100% 保留的 Web 桌面应用。
