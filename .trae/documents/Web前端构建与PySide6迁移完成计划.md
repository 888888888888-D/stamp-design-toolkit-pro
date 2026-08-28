# Web 前端构建与 PySide6 迁移完成计划

## 摘要

本计划承接上一会话已完成的工作，目标是**完成 PySide6 → Web 桌面应用迁移的最后四块拼图**：

1. **前端 `web/` 目录从零构建**：HTML/CSS/JS 应用外壳 + 钛金石墨主题 + Alpine.js 组件库 + 25 个页面
2. **`main.py` 重写**：移除 PySide6，改为 Flask + PyWebView 入口
3. **删除旧 PySide6 代码**：`pyside_app/{pages,components,widgets,shell,styles.py}` + `qss/` + `styles/` + `mvvm/{base,bindings,commands}.py`
4. **打包配置**：更新 `requirements.txt` / `pyproject.toml`，新建 `stamp_design_toolkit.spec`

后端 API 层（`webapp/` 17 文件，80+ 端点 1:1 暴露 10 个 Service 全部方法，含 SSE 流式 / 文件上传 / PyWebView JS Bridge）已完整就绪，**零改动复用**。

---

## 当前状态分析

### 已完成（前一会话，零改动保留）

| 模块 | 文件数 | 状态 |
|---|---|---|
| `webapp/__init__.py` | 1 | Flask 工厂 + ServiceLocator 注册 + 错误处理 |
| `webapp/server.py` | 1 | FlaskServer（werkzeug make_server 后台线程） |
| `webapp/desktop.py` | 1 | SingleInstance 锁 + DesktopAPI + start_desktop（PyWebView） |
| `webapp/response.py` | 1 | ok()/fail()/normalize() 统一响应 |
| `webapp/cors.py` | 1 | CORS 中间件 |
| `webapp/api/__init__.py` | 1 | register_blueprints() 注册 11 蓝图 |
| `webapp/api/*.py` | 11 | calculation/material/quotation/project/drawing/ai/system/statistics/history/cad/nav+pages |
| `.trae/documents/PySide6到Web技术迁移方案.md` | 1 | 完整迁移方案文档（已批准） |

**API 端点总计 80+，覆盖 10 个 Service 全部方法**。AI 蓝图含 SSE 流式（`/api/ai/chat/stream`），drawing 蓝图含文件上传/下载/预览。

### 待完成（本计划范围）

| 模块 | 工作量 | 说明 |
|---|---|---|
| `web/templates/index.html` | 1 文件 | 应用外壳（侧边栏+顶栏+内容区+状态栏） |
| `web/static/css/*.css` | 5 文件 | tokens/base/layout/components/pages |
| `web/static/js/lib/*.min.js` | 4 文件 | vendored Alpine/Lucide/Chart/marked |
| `web/static/js/{app,api,components}.js` | 3 文件 | 路由 + API 封装 + 组件工厂 |
| `web/static/js/pages/*.js` | 25 文件 | 每页一个 Alpine data 模块 |
| `web/pages/*.html` | 25 文件 | 每页一个 HTML 片段 |
| `main.py` | 重写 | 移除 PySide6，改为 Flask+PyWebView |
| 旧 PySide6 代码删除 | 37+ 文件 | pages/components/widgets/shell/styles + qss + styles + mvvm 部分 |
| `pyside_app/__init__.py` / `mvvm/__init__.py` | 2 文件 | 改为最小内容 |
| `requirements.txt` / `pyproject.toml` | 2 文件 | 移除 PySide6，新增 flask+pywebview |
| `stamp_design_toolkit.spec` | 1 文件 | PyInstaller 打包配置 |

### 25 个页面 key（已从 main_window.py 与 nav_config.py 双向确认）

```
设计核心: dashboard, engineering, progressive_die, cad_tools, drawing_management
高级设计: stamping_expert, terminal_design, terminal_toolbox, die_life, mold_3d
业务管理: quotation, project, material, statistics, business_integration
AI 助手: ai_chat, ai_settings
系统管理: history, export_center, notification_center, system_admin, health_check, help_center, backup
独立: settings
```

---

## 假设与决策（已确认，无需再问）

| 决策项 | 选择 | 依据 |
|---|---|---|
| 后端 API 框架 | Flask | 前会话用户确认 |
| 桌面壳 | PyWebView | 前会话用户确认 |
| 前端技术栈 | 原生 HTML/CSS/JS + Alpine.js（无构建） | 前会话用户确认 |
| 迁移范围 | 一次性全量迁移 25 页 | 前会话用户确认 |
| 主题 | 钛金石墨（保留原 PySide6 主题色） | tokens.py 机械转换 |
| 路由方案 | Hash 路由（`#/dashboard`） | 无需服务端路由配合 |
| 图标库 | Lucide Icons（vendored 本地） | 无 CDN 依赖，可打包 |
| 图表库 | Chart.js（vendored） | dashboard/statistics/die_life 需要 |
| Markdown 渲染 | marked.js（vendored） | ai_chat 需要 |
| 后端功能保留 | 100%，10 个 Service 全部方法被前端调用 | 用户硬性要求 |
| 用户数据目录 | `%APPDATA%\StampDesignToolkit\` | core/app_paths.py 已处理 |
| 打包 | PyInstaller，excludes PySide6 | 减小体积 200MB+ |

---

## 提议的变更

### 阶段 1：前端基础设施（CSS 主题 + JS 工具库 + 应用外壳）

#### 1.1 `web/static/css/tokens.css` — 钛金石墨主题 CSS 变量

从 `pyside_app/components/tokens.py` 的 COLORS/SIZES/FONTS/SHADOWS 机械转换。**核心变量**：

```css
:root {
  /* 背景层级（石墨灰，由深到浅）*/
  --bg-deepest: #13131A;  --bg-primary: #1B1B24;  --bg-panel: #242431;
  --bg-surface: #2E2E3C;  --bg-hover: #383848;    --bg-pressed: #101018;

  /* 边框 */
  --border-light: #33333F; --border-medium: #48485A; --border-strong: #E8943A;
  --divider: #2A2A36;

  /* 品牌（钛金橙）*/
  --brand: #E8943A; --brand-light: #F5A85B; --brand-dark: #C77A28;
  --brand-soft: rgba(232,148,58,0.12); --brand-glow: rgba(232,148,58,0.22);
  --brand-gradient: linear-gradient(135deg, #E8943A 0%, #F5A85B 100%);

  /* 语义色 */
  --success: #4ADE80; --warning: #FACC15; --danger: #F87171; --info: #60A5FA;
  --success-soft: rgba(74,222,128,0.12); --warning-soft: rgba(250,204,21,0.12);
  --danger-soft: rgba(248,113,113,0.12); --info-soft: rgba(96,165,250,0.12);

  /* 文字四级 */
  --text-primary: #F5F5F7; --text-secondary: #C7C7CC;
  --text-tertiary: #8E8E93; --text-disabled: #4A4A52; --text-brand: #F5A85B;

  /* 间距（8px 栅格）*/
  --sp-4: 4px; --sp-8: 8px; --sp-12: 12px; --sp-16: 16px;
  --sp-20: 20px; --sp-24: 24px; --sp-32: 32px;

  /* 圆角 */
  --r-xs: 4px; --r-sm: 6px; --r-md: 8px; --r-lg: 12px; --r-xl: 16px;

  /* 字体 */
  --font-family: "Microsoft YaHei", "微软雅黑", sans-serif;
  --font-mono: "Consolas", "Courier New", monospace;
  --fs-11: 11px; --fs-12: 12px; --fs-13: 13px; --fs-14: 14px;
  --fs-16: 16px; --fs-18: 18px; --fs-22: 22px; --fs-28: 28px;

  /* 组件高度 */
  --h-input: 36px; --h-btn-sm: 30px; --h-btn-md: 36px; --h-btn-lg: 44px;
  --w-sidebar: 260px; --w-sidebar-collapsed: 64px;
  --h-topbar: 56px; --h-statusbar: 28px; --h-tab: 40px;
  --h-table-row: 36px; --h-table-header: 40px;

  /* 阴影 */
  --shadow-subtle: 0 1px 2px rgba(0,0,0,0.20);
  --shadow-medium: 0 2px 8px rgba(0,0,0,0.30);
  --shadow-elevated: 0 8px 24px rgba(0,0,0,0.45);
  --shadow-brand: 0 2px 8px rgba(232,148,58,0.3);

  /* 聚焦 */
  --focus-ring: 0 0 0 3px rgba(232,148,58,0.45);

  /* 动效 */
  --transition: 200ms cubic-bezier(0.4, 0, 0.2, 1);

  /* 图表系列 */
  --chart-1: #E8943A; --chart-2: #60A5FA; --chart-3: #4ADE80;
  --chart-4: #C084FC; --chart-5: #FACC15; --chart-6: #22D3EE;
  --chart-7: #F87171; --chart-8: #A78BFA;
}
```

#### 1.2 `web/static/css/base.css` — 重置 + 全局 + 滚动条

- `*` box-sizing: border-box；margin/padding: 0
- `body` 使用 `--font-family`、`--bg-deepest`、`--text-primary`、`font-size: 13px`、`overflow: hidden`
- 自定义滚动条（webkit）：宽 8px，handle `--border-medium`，hover `--text-tertiary`
- 选中文本：背景 `--brand-soft`，文字 `--text-brand`
- `a` 默认无下划线，颜色 `--info`
- `code/pre` 使用 `--font-mono`

#### 1.3 `web/static/css/layout.css` — CSS Grid 应用布局

```css
.app-shell {
  display: grid;
  grid-template-areas:
    "topbar topbar"
    "sidebar content"
    "statusbar statusbar";
  grid-template-columns: var(--w-sidebar) 1fr;
  grid-template-rows: var(--h-topbar) 1fr var(--h-statusbar);
  height: 100vh; width: 100vw;
  transition: grid-template-columns var(--transition);
}
.app-shell.collapsed { grid-template-columns: var(--w-sidebar-collapsed) 1fr; }
.app-topbar { grid-area: topbar; }
.app-sidebar { grid-area: sidebar; overflow-y: auto; }
.app-content { grid-area: content; overflow-y: auto; padding: var(--sp-16); }
.app-statusbar { grid-area: statusbar; }
```

顶栏左侧：折叠按钮 + 面包屑；中间：全局搜索（Ctrl+P 命令面板触发）；右侧：AI 助手按钮 + 通知图标 + 设置图标。
侧边栏：5 分组可折叠，每项 Lucide 图标 + 文字，active 态左侧 3px 钛金橙边条 + `--brand-soft` 背景。
状态栏：左侧版本号 + 当前页 key；中间数据目录路径；右侧 Flask 端口 + 时间。

#### 1.4 `web/static/css/components.css` — 组件样式（核心）

**三级按钮**：
- `.btn-primary`：`--brand-gradient` 背景，白色文字，`--shadow-brand`
- `.btn-secondary`：透明背景，`--border-medium` 1px 边框，`--text-secondary` 文字
- `.btn-text`：无背景无边框，`--text-brand` 文字，hover `--brand-soft` 背景
- 统一高度 `--h-btn-md`，圆角 `--r-sm`，padding `0 16px`，间距 8px

**Card 卡片**：
- 背景 `--bg-panel`，1px `--border-light` 边框，圆角 `--r-lg`，`--shadow-subtle`
- `.card-header`：标题 16px 600 + 副标题 12px tertiary + 右侧操作区
- `.card-body`：padding `--sp-16`
- `.card.collapsed .card-body`：display: none（带 transition）

**FormRow 表单行**：
- 标签 140px 右对齐 `--text-secondary`；input flex:1 高度 `--h-input`
- input：`--bg-surface` 背景，1px `--border-light`，聚焦 `--border-strong` + `--focus-ring`
- 单位标签嵌入 label 尾部（如 "厚度(mm)"），input 仅数字
- 校验失败：边框 `--danger` + 下方 12px 红色提示

**Table 数据表**：
- 表头 `--bg-surface`，行高 `--h-table-row`，斑马纹偶数行 `--bg-primary`
- hover 行 `--bg-hover`；固定列宽；空态居中提示

**Modal 模态框**：
- 遮罩 `rgba(0,0,0,0.65)`，居中卡片 480px，圆角 `--r-lg`，`--shadow-elevated`
- header + body + footer（右对齐按钮组）

**Tabs 选项卡**：
- 高度 `--h-tab`，紧凑样式，active 态底部 2px `--brand` 下划线 + `--text-primary` 文字
- 非 active：`--text-tertiary`，hover `--text-secondary`

**Toast 通知**：
- 右上角堆叠，宽度 320px，4 种类型（success/warning/danger/info）左侧 4px 色条
- 3s 自动消失，hover 暂停

**其他**：Tag 状态标签 / Badge 徽章 / Drawer 抽屉 / FilterBar 筛选栏 / Dropzone 拖拽上传区 / EmptyState 空状态 / Skeleton 骨架屏 / StatCard 统计卡 / ToolCard 工具入口卡 / ChatBubble 聊天气泡 / Timeline 时间线 / KpiCard。

#### 1.5 `web/static/css/pages.css` — 页面专属样式

各页面特殊布局（dashboard 工具墙、engineering 双栏、ai_chat 三栏、cad_tools Tabs 等）。

#### 1.6 `web/static/js/lib/*.min.js` — Vendored 第三方库

| 文件 | 版本 | 用途 | 获取方式 |
|---|---|---|---|
| `alpine.min.js` | 3.x | 响应式数据绑定 | CDN 下载本地化 |
| `lucide.min.js` | latest | 矢量图标 | CDN 下载本地化 |
| `chart.min.js` | 4.x | 图表 | CDN 下载本地化 |
| `marked.min.js` | latest | Markdown 渲染 | CDN 下载本地化 |

**实施方式**：用 `Invoke-WebRequest` 从 jsdelivr/cdnjs 下载到 `web/static/js/lib/`，**不依赖 CDN 运行时**（桌面应用离线可用）。

#### 1.7 `web/templates/index.html` — 应用外壳

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <title>冲压设计辅助工具箱 Pro</title>
  <link rel="stylesheet" href="/static/css/tokens.css">
  <link rel="stylesheet" href="/static/css/base.css">
  <link rel="stylesheet" href="/static/css/layout.css">
  <link rel="stylesheet" href="/static/css/components.css">
  <link rel="stylesheet" href="/static/css/pages.css">
</head>
<body>
  <div id="app" class="app-shell" x-data="appShell()" x-init="init()"
       :class="{ 'collapsed': sidebarCollapsed }">
    <!-- 顶栏 -->
    <header class="app-topbar">...</header>
    <!-- 侧边栏 -->
    <aside class="app-sidebar">...</aside>
    <!-- 内容区（路由注入）-->
    <main class="app-content" id="view"></main>
    <!-- 状态栏 -->
    <footer class="app-statusbar">...</footer>
    <!-- Toast 容器 -->
    <div class="toast-container" x-data="toastStore()">...</div>
    <!-- 命令面板 Modal -->
    <div class="modal" x-data="commandPalette()" x-show="open">...</div>
  </div>
  <script src="/static/js/lib/alpine.min.js" defer></script>
  <script src="/static/js/lib/lucide.min.js"></script>
  <script src="/static/js/lib/chart.min.js"></script>
  <script src="/static/js/lib/marked.min.js"></script>
  <script src="/static/js/api.js"></script>
  <script src="/static/js/components.js"></script>
  <script src="/static/js/app.js"></script>
</body>
</html>
```

---

### 阶段 2：前端 JS 核心（路由 + API 封装 + 组件工厂）

#### 2.1 `web/static/js/api.js` — API 调用封装

```javascript
const API = {
  async get(path, params) { /* fetch GET + query string + 解析 {success,data,error} */ },
  async post(path, body) { /* fetch POST JSON */ },
  async put(path, body) { /* fetch PUT JSON */ },
  async del(path) { /* fetch DELETE */ },
  async upload(path, file, extra) { /* FormData multipart */ },
  async stream(path, body, onChunk, onDone, onError) {
    // SSE 流式：fetch + ReadableStream + TextDecoder 解析 "data: {...}\n\n"
  }
};
// 统一错误处理：success:false 时 toast.error(error)
```

#### 2.2 `web/static/js/components.js` — Alpine 组件工厂

定义全局 Alpine data 工厂函数（挂到 window）：

- `appShell()` — 应用外壳状态：sidebarCollapsed / currentPage / navConfig / init()（fetch /api/nav）/ navigate(key) / 快捷键监听
- `toastStore()` — Toast 队列：success(msg) / error(msg) / warning(msg) / info(msg) / 自动消失
- `commandPalette()` — 命令面板：open / query / 结果列表（搜索 nav + 操作）
- `card(title, subtitle, collapsible)` — 卡片：collapsed / toggle()
- `formRow()` — 表单行（基本由 HTML 模板使用，无需 data）
- `dataTable(columns, rows, options)` — 表格：sortKey / sortDir / page / pageSize / loading
- `modal(title)` — 模态：open / close / confirm
- `tabs(items, activeIndex)` — 选项卡：active / switch(index)
- `filterBar(filters)` — 筛选栏：values / collapsed / apply()
- `validatedInput(value, min, max, name)` — 校验输入：error / validate()
- `pathSelector(value)` — 路径选择：pick()（调 window.pywebview.api.pick_save_path）
- `drawer(side)` — 抽屉：open / close
- `chatBubble(role, content)` — 聊天气泡
- `statCard(label, value, unit, icon, trend)` — 统计卡
- `toolCard(key, label, icon, desc)` — 工具入口卡
- `statusTag(text, type)` — 状态标签
- `emptyState(text, icon)` — 空状态
- `skeleton(rows)` — 骨架屏
- `timeline(items)` — 时间线
- `kpiCard(label, value, unit, delta)` — KPI 卡

#### 2.3 `web/static/js/app.js` — 全局路由 + 快捷键 + 初始化

```javascript
// Hash 路由
window.addEventListener('hashchange', route);
function route() {
  const key = location.hash.slice(2) || 'dashboard';
  loadPage(key);
}
async function loadPage(key) {
  const res = await fetch(`/pages/${key}.html`);
  document.getElementById('view').innerHTML = await res.text();
  // 动态注入页面 JS
  const script = document.createElement('script');
  script.src = `/static/js/pages/${key}.js`;
  document.getElementById('view').appendChild(script);
  lucide.createIcons();  // 渲染图标
  // 更新侧边栏高亮、面包屑、状态栏
}
// 全局快捷键
document.addEventListener('keydown', (e) => {
  if (e.ctrlKey && e.shiftKey && e.key === 'A') toggleAIPanel();
  if (e.ctrlKey && e.key === 'p') { e.preventDefault(); openCommandPalette(); }
  if (e.key === 'F5') { e.preventDefault(); loadPage(currentPage); }
  if (e.key === 'F11') { e.preventDefault(); window.pywebview.api.toggle_fullscreen(); }
  if (e.ctrlKey && e.key === ',') location.hash = '#/settings';
});
```

---

### 阶段 3：25 个页面 HTML + JS（按 5 分组分批实施）

**统一模式**：每页 2 文件
- `web/pages/<key>.html` — HTML 片段（含 `x-data="<key>Page()"` 根元素）
- `web/static/js/pages/<key>.js` — Alpine data 工厂，定义 `window.<key>Page = function() { return {...} }`

**每页必含**：PageHeader（标题+副标题+操作按钮区）+ 主内容 + 调用对应 API 端点。

#### 3.1 设计核心组（5 页）

##### 3.1.1 `dashboard` — 仪表盘
- **区块**：PageHeader → KPI 条（6 张 StatCard）→ 工具入口墙（4 组 Card，每组 ToolCard 网格，从 /api/nav 加载）→ 双栏（最近通知列表 + 最近项目列表）
- **API**：`GET /api/statistics/dashboard-kpis`、`GET /api/nav`、`GET /api/system/notifications?limit=5`、`GET /api/project?limit=5`
- **JS**：`dashboardPage()` — kpis / navGroups / notifications / projects / loading / refresh()

##### 3.1.2 `engineering` — 工程计算
- **区块**：PageHeader → Tabs（13 计算类型 + 4 特殊：折弯展开/拉伸展开/表达式/模具寿命）→ 双栏（左：参数表单 FormRow 网格；右：结果卡 + 历史侧栏）→ ActionBar（计算/保存历史/重置）
- **API**：`GET /api/calc/types`、`POST /api/calc/calculate`、`GET /api/calc/history?limit=20`、`POST /api/calc/history`、`POST /api/calc/validate-value`、`POST /api/calc/validate-material`
- **JS**：`engineeringPage()` — calcTypes / activeType / params / result / history / fieldSchemas（前端维护字段定义字典）/ calculate() / reset() / applyHistory(item)
- **字段 Schema**：每个 calc_type 对应一组 `{name, label, unit, min, max, default, type}`，前端硬编码（参考原 PySide6 engineering_page.py 的字段定义）

##### 3.1.3 `progressive_die` — 级进模排样
- **区块**：PageHeader → 双栏（左：工序列表 + 排样参数表单；右：条料预览 SVG + 工位表）→ ActionBar
- **API**：`POST /api/cad/progressive-die`、`POST /api/cad/strip-layout`
- **JS**：`progressiveDiePage()` — params / result / stations / svgPreview / calculate()

##### 3.1.4 `cad_tools` — CAD 工具
- **区块**：PageHeader → Tabs（5 工具集：自动绘图/冲裁模生成/模架选型/氮气弹簧选型/级进模设计）→ 参数表单 Card → 输出路径 PathSelector（调 `window.pywebview.api.pick_save_path()`）→ 结果区 → ActionBar（执行/重置/导出）
- **API**：`POST /api/cad/auto-draw`、`POST /api/cad/punch-die`、`POST /api/cad/mold-base`、`POST /api/cad/nitrogen-spring`
- **JS**：`cadToolsPage()` — activeTab / params / outputPath / result / execute() / pickPath()

##### 3.1.5 `drawing_management` — 图纸管理
- **区块**：PageHeader → 上传区（Dropzone，支持 .dxf/.dwg 拖拽）→ 筛选栏（可折叠）→ 表格（名称/版本/分类/上传日期/操作）→ 详情抽屉（右侧滑出，含预览图 + 版本列表 + 元数据）→ ActionBar（上传/打开 CAD/删除）
- **API**：`GET /api/drawing`、`GET /api/drawing/search`、`POST /api/drawing/upload`(multipart)、`POST /api/drawing/batch-upload`、`GET /api/drawing/<id>`、`DELETE /api/drawing/<id>`、`POST /api/drawing/<id>/classify`、`POST /api/drawing/<id>/version`、`GET /api/drawing/<id>/versions`、`GET /api/drawing/<id>/download`、`GET /api/drawing/<id>/preview`、`GET /api/drawing/formats`、`GET /api/drawing/wear-parts`、`GET /api/drawing/high-speed-parts`
- **JS**：`drawingManagementPage()` — drawings / filters / selected / drawerOpen / upload(file) / preview(id) / download(id) / openInCAD(id)（调 `/api/drawing/<id>/download` 拿路径后 `window.pywebview.api.open_external`）

#### 3.2 高级设计组（5 页）

##### 3.2.1 `stamping_expert` — 模具设计专家
- **区块**：PageHeader → 工况表单 Card → 推荐结果 Card（含 BOM 表）→ ActionBar
- **API**：`POST /api/cad/punch-die`、`POST /api/ai/suggest-design`

##### 3.2.2 `terminal_design` — 端子设计
- **区块**：PageHeader → 端子类型 RadioCard 选择 → 参数表单 → 展开图 SVG → 工艺表
- **API**：`POST /api/calc/unfold`、`POST /api/cad/auto-draw`

##### 3.2.3 `terminal_toolbox` — 端子工具箱
- **区块**：PageHeader → 工具网格（9 工具 Card）→ 点击弹窗 Modal 表单 → 执行结果
- **API**：`POST /api/calc/calculate`、`POST /api/cad/*`（按工具类型分发）

##### 3.2.4 `die_life` — 模具寿命预测
- **区块**：PageHeader → 参数表单 → 寿命结果卡（大数字）→ 磨损曲线 Chart.js → 维护建议列表
- **API**：`POST /api/calc/calculate`(calc_type=die_life)

##### 3.2.5 `mold_3d` — 3D 模具验证
- **区块**：PageHeader → 模型上传 PathSelector → 3D 预览占位区（iframe 或 canvas 占位）→ 干涉检查结果 Card
- **API**：`POST /api/cad/3d/verify`、`POST /api/cad/3d/load`

#### 3.3 业务管理组（5 页）

##### 3.3.1 `quotation` — 报价管理
- **区块**：PageHeader → 参数表单 Card（材料/厚度/重量/工序/管理费率/利润率/税率）→ 计算结果 Card（KPI 网格：材料费/加工费/管理费/利润/税额/总价）→ 报价单列表 Table + 搜索 + 状态筛选 → 详情抽屉（明细 + 审核操作：提交/通过/驳回）→ ActionBar（计算/保存报价单/导出 PDF）
- **API**：`POST /api/quotation/calculate`、`POST /api/quotation/weight`、`POST /api/quotation/material-cost`、`GET /api/quotation`、`GET /api/quotation/<id>`、`POST /api/quotation`、`PUT /api/quotation/<id>`、`DELETE /api/quotation/<id>`、`POST /api/quotation/<id>/submit`、`POST /api/quotation/<id>/approve`、`POST /api/quotation/<id>/reject`、`GET /api/quotation/templates`、`POST /api/quotation/templates`

##### 3.3.2 `project` — 项目管理
- **区块**：PageHeader → 项目卡片网格 → 新建弹窗 Modal → 详情 Modal（含状态时间线 Timeline）
- **API**：`GET /api/project`、`GET /api/project/<id>`、`POST /api/project`、`PUT /api/project/<id>`、`DELETE /api/project/<id>`、`POST /api/project/<id>/status`、`GET /api/project/<id>/track`

##### 3.3.3 `material` — 材料管理
- **区块**：PageHeader → 筛选栏 FilterBar → 材料表 Table（名称/牌号/厚度/密度/抗拉强度/操作）→ Tabs（自定义库 / 内置库）→ 导入导出按钮 → 编辑弹窗 Modal
- **API**：`GET /api/material`、`GET /api/material/unified`、`GET /api/material/builtin`、`GET /api/material/spring-table`、`GET /api/material/search`、`GET /api/material/<id>`、`POST /api/material`、`PUT /api/material/<id>`、`DELETE /api/material/<id>`、`POST /api/material/import`(multipart)、`POST /api/material/export`

##### 3.3.4 `statistics` — 统计分析
- **区块**：PageHeader → 日期范围选择器 → KPI 卡网格 → 销售柱状图 Chart.js → 利润折线图 Chart.js → 客户表 → 产品表
- **API**：`GET /api/statistics/dashboard-kpis`、`GET /api/statistics/sales`、`GET /api/statistics/profit`、`GET /api/statistics/customers`、`GET /api/statistics/products`、`GET /api/statistics/calc`

##### 3.3.5 `business_integration` — 业务集成
- **区块**：PageHeader → 集成状态卡（ERP/MES/CRM 连接状态）→ 配置表单 Card → 接口日志 Table
- **API**：`GET /api/system/params`、`PUT /api/system/params`

#### 3.4 AI 助手组（2 页）

##### 3.4.1 `ai_chat` — AI 聊天
- **区块**：三栏布局 → 左：会话列表 Drawer（240px，新建/切换/删除）→ 中：消息流（user 右 / assistant 左，Markdown 渲染，流式追加）→ 右：提示词库 Drawer（可折叠）→ 底部输入区 + 发送 + 清空 + 导出
- **API**：`POST /api/ai/chat/stream`(SSE)、`GET /api/ai/sessions`、`POST /api/ai/sessions`、`DELETE /api/ai/sessions/<id>`、`GET /api/ai/prompts`、`POST /api/ai/analyze-drawing`、`POST /api/ai/suggest-design`、`POST /api/ai/cad-command`
- **SSE 关键代码**：
```javascript
async send() {
  this.messages.push({role:'user', content:this.input});
  this.messages.push({role:'assistant', content:''});
  const idx = this.messages.length - 1;
  const msg = this.input; this.input = ''; this.streaming = true;
  try {
    await API.stream('/ai/chat/stream',
      {message: msg, context:{session_id:this.activeSessionId}},
      (chunk) => { this.messages[idx].content += chunk; this.scrollToBottom(); }
    );
  } finally { this.streaming = false; this.renderMarkdown(idx); }
}
```

##### 3.4.2 `ai_settings` — AI 设置
- **区块**：PageHeader → Tabs（模型配置/提示词管理/测试连接）→ 模型配置表单（provider/api_key/base_url/model）→ 提示词管理表（左表+右显示）→ 测试连接按钮
- **API**：`GET /api/ai/prompts`、`POST /api/ai/prompts`、`DELETE /api/ai/prompts/<id>`、`POST /api/ai/chat`

#### 3.5 系统管理组（7 页）+ 独立（1 页）

##### 3.5.1 `history` — 历史记录
- **区块**：PageHeader → 趋势图 Chart.js → 历史表 Table → 清理操作 ActionBar
- **API**：`GET /api/history/trends`、`GET /api/history/most-used-materials`、`GET /api/history/frequency`、`GET /api/history/time-distribution`、`GET /api/history`、`DELETE /api/history`

##### 3.5.2 `export_center` — 导出中心
- **区块**：PageHeader → 导出类型 Card 网格 → 参数表单 → 格式选择（PDF/Excel/Word）→ PathSelector → 历史 Table
- **API**：`POST /api/system/export`、`POST /api/system/report`

##### 3.5.3 `notification_center` — 通知中心
- **区块**：PageHeader → 未读过滤 FilterBar → 通知表 Table → 标记已读按钮
- **API**：`GET /api/system/notifications`、`GET /api/system/notifications/unread-count`、`POST /api/system/notifications/<id>/read`、`POST /api/system/notifications/send`

##### 3.5.4 `system_admin` — 系统管理
- **区块**：PageHeader → 用户卡网格 → 权限表 Table → 系统参数表单 → 操作日志 Table
- **API**：`POST /api/system/auth/login`、`POST /api/system/auth/logout`、`GET /api/system/auth/permission`、`GET /api/system/logs`、`DELETE /api/system/logs`、`GET /api/system/params`、`PUT /api/system/params`

##### 3.5.5 `health_check` — 健康检查
- **区块**：PageHeader → 健康指标卡网格 → 依赖检查表 Table → 自检按钮
- **API**：`GET /api/system/params`

##### 3.5.6 `help_center` — 帮助中心
- **区块**：PageHeader → 分类卡 → FAQ 折叠列表 → 快捷键表 → 版本信息
- **API**：`GET /api/nav`（静态内容为主）

##### 3.5.7 `backup` — 备份管理
- **区块**：PageHeader → 备份列表 Table → 立即备份/恢复/删除 ActionBar → 恢复确认 Modal
- **API**：`POST /api/system/backup`、`POST /api/system/restore`、`GET /api/system/backups`、`DELETE /api/system/backups/<id>`

##### 3.5.8 `settings` — 设置（独立页）
- **区块**：PageHeader → Tabs（通用/外观/路径/AI/关于）→ 表单 → 固定底部 ActionBar（保存/重置）
- **API**：`GET /api/system/params`、`PUT /api/system/params`、`GET /api/nav`

---

### 阶段 4：main.py 重写

完全重写 `e:\xmpy\模具冲压设计辅助工具\main.py`，移除所有 PySide6 依赖：

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""冲压设计辅助工具箱 Pro v2.0 - Web 桌面版入口"""

import sys, os, traceback

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)


def init_logger():
    from core.logger import logger, log_info
    log_info("=" * 60)
    log_info("冲压设计辅助工具箱 Pro v2.0.0 (Web 桌面版) 启动")
    log_info("=" * 60)

def init_config():
    from core.config_manager import ConfigManager
    from core.app_paths import get_user_data_dir
    config = ConfigManager(); config.load()
    print(f"[启动] 数据目录: {get_user_data_dir()}")
    return config

def init_database():
    from backend.database import init_database as db_init
    db_init()

def register_skills():
    from backend.skill_handlers import register_skill_handlers
    register_skill_handlers()

def install_exception_hook():
    sys.excepthook = lambda t, v, tb: (print("".join(traceback.format_exception(t, v, tb))), 
                                       __import__('core.logger', fromlist=['logger']).logger.error("".join(traceback.format_exception(t, v, tb))))

def main():
    install_exception_hook()
    init_logger()
    init_config()
    init_database()
    register_skills()
    from webapp import create_app
    app = create_app()
    from webapp.desktop import start_desktop
    return start_desktop(app)

if __name__ == "__main__":
    sys.exit(main())
```

**移除**：QApplication、QFont、QSS、MainWindow、Qt 事件循环、QMessageBox。

---

### 阶段 5：删除旧 PySide6 代码

#### 5.1 删除目录（整个删除）

| 路径 | 内容 | 文件数 |
|---|---|---|
| `pyside_app/pages/` | 25 个 PySide6 页面 + cad/ 子目录 | 37 |
| `pyside_app/components/` | buttons/cards/feedback/forms/icons/layout/tables/theme/tokens | ~30 |
| `pyside_app/widgets/` | ai_assistant_panel/command_palette/professional_dialog/toast | ~8 |
| `pyside_app/shell/` | main_window/sidebar/status_bar/tab_widget/context_toolbar | ~6 |
| `qss/` | QSS 样式表 | 若存在 |
| `styles/` | 样式资源 | 若存在 |

#### 5.2 删除文件

- `pyside_app/styles.py`（若存在）
- `pyside_app/mvvm/base.py`
- `pyside_app/mvvm/bindings.py`
- `pyside_app/mvvm/commands.py`

#### 5.3 修改为最小内容

**`pyside_app/__init__.py`**：
```python
"""pyside_app 包 —— Web 桌面版仅保留 services 与 mvvm.services"""
```

**`pyside_app/mvvm/__init__.py`**：
```python
"""mvvm 包 —— Web 桌面版仅保留 services.py（ServiceLocator）"""
```

#### 5.4 保留（零改动）

- `pyside_app/services/`（10 个 Service 类）
- `pyside_app/mvvm/services.py`（ServiceLocator + register_default_services）
- `pyside_app/nav_config.py`（导航配置，前后端共享）

---

### 阶段 6：依赖与打包配置

#### 6.1 `requirements.txt` 更新

**移除**：`PySide6>=6.5.0`
**新增**：
```
flask>=3.0.0
pywebview>=4.4.0
```
**保留**：numpy/scipy/pandas/httpx/ezdxf/openpyxl/fpdf2/python-docx/PyMuPDF/cryptography/Pillow/shapely/PyYAML/matplotlib/reportlab/pytest 等（backend 依赖）

#### 6.2 `pyproject.toml` 更新

同步移除 PySide6 依赖，新增 flask + pywebview。

#### 6.3 新建 `stamp_design_toolkit.spec`

```python
# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all, collect_submodules

datas = [
    ('web', 'web'),
    ('config', 'config'),
    ('locales', 'locales'),
    ('app/resources', 'app/resources'),
    ('drawings', 'drawings'),
    ('pyside_app/services', 'pyside_app/services'),
    ('pyside_app/mvvm/services.py', 'pyside_app/mvvm'),
    ('pyside_app/nav_config.py', 'pyside_app'),
]
binaries = []
hiddenimports = (
    collect_submodules('backend') +
    collect_submodules('flask') +
    collect_submodules('werkzeug') +
    collect_submodules('jinja2') +
    collect_submodules('markupsafe') +
    ['webview.platforms.edgechromium', 'webview.platforms.winforms'] +
    collect_submodules('webapp')
)

for pkg in ('pywebview', 'flask', 'jinja2'):
    d, b, h = collect_all(pkg)
    datas += d; binaries += b; hiddenimports += h

excludes = ['PySide6', 'shiboken6', 'PyQt6', 'PyQt5', 'tkinter']

a = Analysis(['main.py'], pathex=[], binaries=binaries, datas=datas,
             hiddenimports=hiddenimports, hookspath=[], runtime_hooks=[],
             excludes=excludes, noarchive=False)
pyz = PYZ(a.pure, a.zipped_data)
exe = EXE(pyz, a.scripts, a.binaries, a.zipfiles, a.datas, [],
          name='StampDesignToolkitPro', console=False, disable_windowed_traceback=False,
          icon='app/resources/app.ico')
```

---

## 验证步骤

### V1. 语法检查
```powershell
Get-ChildItem -Path webapp, pyside_app\services, pyside_app\mvvm\services.py, main.py -Recurse -Filter *.py | ForEach-Object { python -m py_compile $_.FullName }
```
全部通过，无 SyntaxError。

### V2. Flask 独立启动
```powershell
python -c "from webapp import create_app; create_app().run(host='127.0.0.1', port=5000, debug=True)"
```
浏览器访问 `http://127.0.0.1:5000/` → 看到应用外壳 + 侧边栏 25 项 + dashboard 渲染。

### V3. API 端点抽样验证
```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/nav
Invoke-RestMethod http://127.0.0.1:5000/api/calc/types
Invoke-RestMethod http://127.0.0.1:5000/api/material
Invoke-RestMethod http://127.0.0.1:5000/api/statistics/dashboard-kpis
```
全部返回 `{success:true, data:...}`。

### V4. 桌面应用启动
```powershell
python main.py
```
- PyWebView 窗口弹出（1280x800），标题"冲压设计辅助工具箱 Pro v2.0"
- 显示 dashboard，无白屏
- 单实例锁：第二次启动立即退出

### V5. 25 页面功能验证
逐页点击侧边栏，验证：
- 渲染无 JS 报错（F12 控制台）
- 调用对应 API 成功
- 核心交互（计算/CRUD/SSE 流式/上传下载）闭环
- 图标正确显示（Lucide）

### V6. 后端功能保留验证
```powershell
python -m pytest tests/ -q
python tools/verify_integration.py
python scripts/check_db.py
```
全部通过，证明 10 个 Service 业务逻辑零回归。

### V7. 打包验证
```powershell
pyinstaller stamp_design_toolkit.spec --clean
```
- 生成 `dist/StampDesignToolkitPro/StampDesignToolkitPro.exe`
- 双击运行，窗口弹出，无黑框，无缺失 DLL
- 体积 < 250MB（移除 PySide6 后）

---

## 实施顺序（单会话内全量执行）

1. **阶段 1**（前端基础设施）：tokens.css → base.css → layout.css → components.css → pages.css → 下载 4 个 lib → index.html
2. **阶段 2**（JS 核心）：api.js → components.js → app.js
3. **阶段 3**（25 页面）：按 5 分组顺序实施，每页 HTML + JS 配对
   - 3.1 设计核心（5 页）
   - 3.2 高级设计（5 页）
   - 3.3 业务管理（5 页）
   - 3.4 AI 助手（2 页）
   - 3.5 系统管理（7 页）+ settings（1 页）
4. **阶段 4**（main.py 重写）
5. **阶段 5**（删除旧 PySide6 代码）
6. **阶段 6**（依赖 + spec）
7. **验证**（V1-V7 逐步）

---

## 风险与缓解

| 风险 | 缓解 |
|---|---|
| 25 页面工作量大，单会话可能超时 | 按分组分批实施，每批完成后即可验证；页面 HTML/JS 采用统一模板减少重复 |
| Alpine.js 大列表性能 | 25 页懒加载（路由切换才注入 JS）；表格 >500 行用虚拟滚动 |
| SSE 在 PyWebView 中被缓冲 | ai.py 已设 `X-Accel-Buffering: no` + `Cache-Control: no-cache`；chunk 末尾 `\n\n` |
| PyWebView EdgeChromium 缺失 | spec `collect_all("pywebview")`；运行时检测提示安装 WebView2 Runtime |
| 文件上传大文件超时 | Flask `MAX_CONTENT_LENGTH=256MB`；超大文件先落盘再调 Service |
| PyInstaller backend 动态 import 缺失 | spec `hiddenimports=collect_submodules('backend')` 自动扫描 |
| 删除 PySide6 后 backend 间接依赖断裂 | 删除前用 `python -c "import backend.*"` 逐模块验证；backend 是纯 Python 不依赖 PySide6 |
| 前端字段 Schema 与后端 calc_type 不匹配 | 参考 `pyside_app/pages/engineering_page.py` 的字段定义机械转换；启动后用 `/api/calc/types` 校验 |

---

## 关键文件清单（实施时优先处理）

**前端基础设施**：
- `e:\xmpy\模具冲压设计辅助工具\web\templates\index.html`
- `e:\xmpy\模具冲压设计辅助工具\web\static\css\tokens.css`
- `e:\xmpy\模具冲压设计辅助工具\web\static\css\components.css`
- `e:\xmpy\模具冲压设计辅助工具\web\static\js\api.js`
- `e:\xmpy\模具冲压设计辅助工具\web\static\js\components.js`
- `e:\xmpy\模具冲压设计辅助工具\web\static\js\app.js`

**5 个核心页面**（优先完成以验证全链路）：
- `web/pages/dashboard.html` + `web/static/js/pages/dashboard.js`
- `web/pages/engineering.html` + `web/static/js/pages/engineering.js`
- `web/pages/quotation.html` + `web/static/js/pages/quotation.js`
- `web/pages/ai_chat.html` + `web/static/js/pages/ai_chat.js`
- `web/pages/cad_tools.html` + `web/static/js/pages/cad_tools.js`

**入口与打包**：
- `e:\xmpy\模具冲压设计辅助工具\main.py`（重写）
- `e:\xmpy\模具冲压设计辅助工具\requirements.txt`（更新）
- `e:\xmpy\模具冲压设计辅助工具\stamp_design_toolkit.spec`（新建）

**参考源（零改动复用）**：
- `e:\xmpy\模具冲压设计辅助工具\pyside_app\components\tokens.py`（主题源）
- `e:\xmpy\模具冲压设计辅助工具\pyside_app\nav_config.py`（导航源）
- `e:\xmpy\模具冲压设计辅助工具\pyside_app\mvvm\services.py`（ServiceLocator）
- `e:\xmpy\模具冲压设计辅助工具\pyside_app\services\*.py`（10 个 Service 接口签名）
- `e:\xmpy\模具冲压设计辅助工具\webapp\api\*.py`（API 蓝图，前端调用目标）
