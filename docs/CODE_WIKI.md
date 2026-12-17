# 冲压设计辅助工具箱 Pro — Code Wiki

> 版本：v2.0.0 | 架构：Flask（后台 API）+ PyWebView（桌面壳）+ HTML/CSS/JS（前端）
> 本文档由代码库静态分析生成，作为项目的结构化代码知识库。

---

## 目录

1. [项目概述](#1-项目概述)
2. [整体架构](#2-整体架构)
3. [目录结构总览](#3-目录结构总览)
4. [启动流程与运行方式](#4-启动流程与运行方式)
5. [核心层：core/（基础设施）](#5-核心层core基础设施)
6. [业务层：backend/（领域逻辑）](#6-业务层backend领域逻辑)
7. [服务层：app/（MVVM 服务）](#7-服务层appmvvm-服务)
8. [API 层：webapp/（Flask 后端）](#8-api-层webappflask-后端)
9. [前端：web/（页面与静态资源）](#9-前端web页面与静态资源)
10. [数据库设计](#10-数据库设计)
11. [依赖关系](#11-依赖关系)
12. [测试体系](#12-测试体系)
13. [工程化配置](#13-工程化配置)

---

## 1. 项目概述

**冲压设计辅助工具箱 Pro** 是一款面向冲压模具设计工程师的专业桌面工具，涵盖：

- **工程计算**：冲压力、展开、回弹、模具寿命等计算引擎
- **级进模设计**：排样设计、模架选型、氮气弹簧选型
- **CAD 工具**：基于 ezdxf 的 DXF 图纸绘制、编辑、预览、3D 转换
- **端子设计**：端子类零件（110/187/250/312/375 系列等）专用设计工具箱与图纸库
- **业务管理**：报价、项目、材料库、统计、导出
- **AI 助手**：LLM 对话（多提供商适配）、AI 绘图审查、AI 工作台
- **3D 冲压中心**：参数化建模、冲压仿真、STL 导出

技术演进：项目由 PySide6 桌面版迁移为 **Web 桌面版**（详见 `.trae/documents/PySide6到Web技术迁移方案.md`），后端服务层零改动复用，前端 30 个页面消费 131 个 API 端点。

---

## 2. 整体架构

采用**分层 + MVVM 服务定位器**架构：

```
┌─────────────────────────────────────────────────────┐
│  PyWebView 桌面壳 (webapp/desktop.py)                │
│  - 单实例锁 / 原生文件对话框 / DesktopAPI JS Bridge │
├─────────────────────────────────────────────────────┤
│  前端 (web/)                                         │
│  Alpine.js + 原生JS + Chart.js / Three.js            │
│  25+ 页面 · 统一 API 封装 (api.js)                   │
├──────────────────────── HTTP ───────────────────────┤
│  Flask API 层 (webapp/)                             │
│  应用工厂 create_app() · 17 蓝图 · 统一响应/CORS     │
│  认证装饰器 · 请求ID中间件 · Swagger 文档            │
├─────────────────────────────────────────────────────┤
│  MVVM 服务层 (app/)                                  │
│  ServiceLocator（11 个延迟初始化服务）              │
│  CalculationService / MaterialService / AIService…  │
├─────────────────────────────────────────────────────┤
│  领域逻辑层 (backend/)                               │
│  calculation / cad / design / cost / database …    │
├─────────────────────────────────────────────────────┤
│  基础设施层 (core/)                                  │
│  路径 / 配置 / 日志 / 缓存 / 分页 / SQL安全        │
├─────────────────────────────────────────────────────┤
│  SQLite 数据库 (_data/calculation_history.db)        │
└─────────────────────────────────────────────────────┘
```

**关键设计决策**：

| 决策 | 说明 |
|------|------|
| 服务定位器模式 | `ServiceLocator` 集中管理服务单例，工厂延迟创建，便于测试注入 mock |
| 数据库 Mixin 组合 | `Database` 类通过多继承组合 7 个 Repo Mixin + SchemaMixin |
| 双启动模式 | `main.py`（生产桌面版）与 `run_web.py`（开发浏览器模式）共用 `create_app()` |
| 安全加固 | 强制 127.0.0.1 绑定、Bearer Token 认证、SQL 标识符校验、错误不透传 |
| 前端指纹缓存 | `build-manifest.json` 生成资源 hash，`?v=xxx` 防缓存过期 |

---

## 3. 目录结构总览

```
模具冲压设计辅助工具/
├── main.py                 # 桌面版入口（Flask + PyWebView）
├── run_web.py              # 开发模式入口（仅 Flask，端口 61550）
├── pyproject.toml          # 项目元数据 + 工具链配置（ruff/black/mypy/pytest）
├── requirements.txt        # 生产依赖
├── StampDesignToolkit.spec # PyInstaller 打包配置
├── version.json            # 版本信息
│
├── core/                   # 基础设施层（无业务语义）
│   ├── app_paths.py        #   开发/打包路径适配
│   ├── config_manager.py  #   配置管理器（加密敏感字段）
│   ├── logger.py           #   全局日志（控制台/主/错误/慢日志 + 请求ID）
│   ├── calc_cache.py      #   计算结果缓存（TTL/FIFO/线程安全）
│   ├── pagination.py      #   通用分页 Page/Paginator
│   ├── sql_security.py    #   SQL 标识符注入防护
│   └── constants.py / common.py / common_data.py / locale_manager.py …
│
├── backend/                # 领域逻辑层
│   ├── ai/                 #   LLM 适配器（llm_adapter.py）
│   ├── cad/               #   CAD 绘图（drawer/工具/图层/样式）
│   ├── calculation/        #   计算引擎（engine.py）
│   ├── cost/               #   成本计算（calculator.py）
│   ├── database/           #   SQLite 数据库（Mixin 组合）
│   ├── design/             #   模具设计（die_design/strip_layout）
│   ├── drawing_tools/      #   DXF 预览与 3D 转换
│   ├── material/           #   材料知识库
│   ├── quality/            #   质量控制
│   ├── stamping_3d/        #   3D 冲压建模、仿真与导出
│   ├── tools/              #   辅助工具与工具箱引擎
│   └── *.py                #   尚未归类的独立模块（见 §6.3）
│
├── app/                    # MVVM 服务层
│   ├── mvvm/services.py    #   ServiceLocator + 默认服务注册
│   ├── nav_config.py       #   导航配置（唯一权威数据源）
│   └── services/           #   11 个 Service 类
│
├── webapp/                 # Flask API 层
│   ├── __init__.py         #   create_app() 应用工厂
│   ├── server.py           #   FlaskServer 后台线程（强制 127.0.0.1）
│   ├── desktop.py          #   PyWebView 桌面壳
│   ├── response.py         #   统一响应 ok/fail/normalize
│   ├── auth_decorator.py   #   require_permission 认证装饰器
│   ├── cors.py             #   CORS 安装
│   ├── api_doc.py          #   Swagger 文档路由
│   └── api/                #   17 个蓝图模块（smart 主蓝图下挂 5 个子模块）
│
├── web/                    # 前端资源
│   ├── templates/index.html#   SPA 主模板
│   ├── pages/              #   30 个功能页面 HTML
│   └── static/
│       ├── css/            #   tokens/components/layout/pages…
│       ├── js/
│       │   ├── api.js      #   统一 API 客户端
│       │   ├── app.js      #   页面工厂 + 路由
│       │   ├── components.js / smart_presets.js
│       │   ├── pages/      #   各页面 JS
│       │   └── lib/        #   alpine/chart/lucide/marked/purify
│       ├── vendor/three/   #   three.js r128 / r147（本地化，3D 页面按需加载）
│       ├── die-viewer/     #   0.3散粒插片 3D 静态视图页（5 个 HTML，供 3D 仿真中心 iframe 嵌入）
│       └── build-manifest.json
│
├── die-3d-viewer/         # 0.3散粒插片 3D 模具查看器原型/迭代版 HTML（设计源文件，非运行时依赖）
├── progressive-die-sim/   # 级进模仿真原型 HTML（设计源文件，非运行时依赖）
│
├── config/                 # 领域配置数据
│   ├── ai_prompts.py       #   AI 提示词
│   ├── knowledge_base.json / layers.json / standard_parts.json / tolerances.json
│
├── _data/                  # 运行时数据（用户数据目录）
│   ├── calculation_history.db   # SQLite 主库
│   ├── drawings/            #   端子图纸库（DXF/SVG）
│   ├── exports/             #   导出产物（3D STL 等）
│   └── logs/                #   运行日志
│
├── tests/                  # pytest 测试
├── tools/                  # 构建脚本（build_frontend.py 等）
├── scripts/                # 运维脚本（dev.ps1 / check_db.py 等）
└── docs/                   # 项目文档（导航索引见 docs/README.md）
    ├── README.md           #   文档索引
    ├── CODE_WIKI.md / API_DESIGN.md
    ├── prompts/            #   AI 提示词体系（3 份）
    ├── manuals/            #   端子设计手册 / 修模手册
    └── archive/            #   归档文档（PySide6 时期分析文档）
```

---

## 4. 启动流程与运行方式

### 4.0 环境准备（首次运行必读）

**系统要求**：

- Windows 10/11（桌面壳依赖 PyWebView，基于系统 WebView2）
- Python ≥ 3.10（项目虚拟环境当前使用 3.13）
- 磁盘空间：约 1GB（含依赖与运行数据）

**步骤 1：创建虚拟环境**（项目根目录执行）

```powershell
# 已有 .venv 可跳过
python -m venv .venv

# 激活（PowerShell）
.\.venv\Scripts\Activate.ps1
# 激活失败提示"禁止运行脚本"时，先执行：
# Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

**步骤 2：安装依赖**

项目采用 **pip-tools** 依赖管理（[requirements.in](../requirements.in) 声明顶层依赖，编译锁定为 `requirements.txt`）：

```powershell
# 方式 A：安装锁定版本（推荐，可复现环境）
pip install -r requirements.txt

# 方式 B：安装开发依赖（含 pytest/ruff/black/mypy/bandit 等）
pip install -r requirements-dev.txt
```

**步骤 3：验证安装**

```powershell
python -c "import flask, webview, ezdxf, shapely; print('依赖 OK')"
```

> 无需手动创建数据库或配置文件——首次启动时 `init_database()` 会自动建表、建索引、执行迁移并写入默认数据（材料库/弹簧库/端子库/CAD 工具箱），用户数据目录 `_data/` 亦自动生成。

### 4.1 桌面版（生产模式）

```powershell
# 方式一：直接运行（前端模式由 build-manifest.json 决定，默认 dev）
python main.py

# 方式二：通过开发脚本（显式指定前端模式）
.\scripts\dev.ps1 run         # prod 前端模式
.\scripts\dev.ps1 run-dev     # dev 前端模式
```

**内部启动流程**（[main.py](../main.py)）：

1. `setup_environment()` — 打印环境信息
2. `install_global_exception_hook()` — 全局异常捕获并写日志
3. `init_logger()` — 初始化日志系统
4. `init_database()` — 建表 / 索引 / 迁移 / 默认数据（失败不阻塞启动）
5. `create_app()` — Flask 应用工厂：注册服务 → CORS → 16 蓝图 → 错误处理器 → Swagger 文档 → 静态指纹 → 请求ID中间件 → 首页路由
6. `start_desktop(app)` —（[webapp/desktop.py](../webapp/desktop.py)）：
   - `SingleInstance` 获取单实例锁（绑定 127.0.0.1:52147；**获取失败说明已有实例在运行**，直接退出）
   - `FlaskServer` 在后台线程启动 Flask（`port=0` 由 OS 分配空闲端口，避免冲突；强制 127.0.0.1）
   - 创建 PyWebView 窗口（1280×800，最小 1024×600）
   - 暴露 `DesktopAPI` 给 JS（`window.pywebview.api`）：原生文件对话框、全屏切换等
   - `webview.start()` 阻塞运行；退出时关闭 Flask 并释放锁

### 4.2 开发模式（浏览器访问，推荐前端迭代用）

```powershell
.\.venv\Scripts\python.exe run_web.py
# 浏览器访问 http://127.0.0.1:61550/
```

仅启动 Flask，不启动 PyWebView：

- 改 HTML 模板 → 浏览器刷新即生效（`TEMPLATES_AUTO_RELOAD=True`）
- 改静态 JS/CSS → 刷新即生效（无需重启）
- 改 Python 代码 → 需重启 `run_web.py`
- 启动时同样注册服务并初始化数据库，与 `main.py` 行为一致

### 4.3 前端模式切换

前端资源加载方式由 `FRONTEND_MODE` 环境变量或 `web/static/build-manifest.json` 决定（优先级：环境变量 > manifest）：

| 模式 | 加载方式 | 适用场景 |
|------|---------|---------|
| `dev`（默认） | JS/CSS 分文件加载，带指纹 `?v=xxx` | 日常开发调试 |
| `prod` | 加载合并后的 `app.bundle.js` + `production.bundle.css` | 打包发布、性能验证 |

```powershell
# 切换方式
$env:FRONTEND_MODE = 'prod'; python main.py     # 当前会话生效
.\scripts\dev.ps1 run                           # 脚本内部已设置 prod
.\scripts\dev.ps1 build-frontend                # 生成 prod 构建产物（bundle + 压缩 + 指纹）
.\scripts\dev.ps1 build-frontend-dev            # 退回 dev 构建（仅生成指纹 manifest）
.\scripts\dev.ps1 status                        # 查看当前构建状态
```

### 4.4 开发命令速查（[scripts/dev.ps1](../scripts/dev.ps1)）

统一入口：`.\scripts\dev.ps1 <command> [args...]`，`help` 查看全部命令。

| 分类 | 命令 | 说明 |
|------|------|------|
| **运行** | `run` / `run-dev` | 启动桌面应用（prod / dev 前端模式） |
| **测试** | `test` | 运行全部测试 |
| | `test-fast` | 排除 slow 标记 |
| | `test-unit` | 仅单元测试（tests/unit/） |
| | `test-coverage` | 测试 + 覆盖率（HTML 报告 `htmlcov/index.html`） |
| | `test-file <path>` | 测试指定文件 |
| **代码质量** | `lint` / `lint-fix` | Ruff 检查 / 自动修复 |
| | `format` / `format-check` | Black 格式化 / 检查 |
| | `typecheck` | Mypy 渐进式类型检查 |
| **安全** | `security` | Bandit + pip-audit 扫描 |
| | `pre-commit` | 运行所有 pre-commit 钩子 |
| **前端构建** | `build-frontend` / `build-frontend-dev` | prod / dev 构建 |
| | `build-icons` | 重建 Lucide 图标子集 |
| | `clean-build` / `status` | 清理产物 / 查看构建状态 |
| **打包** | `build-exe` | PyInstaller 打包（见 §4.5） |
| | `clean-dist` | 清理 dist/ build/ |
| **依赖管理** | `deps-lock` / `deps-lock-dev` | pip-compile 锁定生产/开发依赖 |
| | `deps-sync` | pip-sync 同步本地环境到锁定版本 |
| | `deps-check` | pip-audit 漏洞扫描 |
| **一键流程** | `check-all` | 格式 + Lint + 安全 + 测试 |

### 4.5 桌面应用打包（PyInstaller）

```powershell
.\scripts\dev.ps1 build-exe
```

脚本自动执行三步：

1. **前端 prod 构建**（`tools/build_frontend.py --prod`）——确保打包的是合并压缩后的静态资源
2. **PyInstaller 打包**（`pyinstaller --noconfirm --clean StampDesignToolkit.spec`，配置见 [StampDesignToolkit.spec](../StampDesignToolkit.spec)）
3. **验证产物**——`dist/StampDesignToolkit/StampDesignToolkit.exe`，输出体积信息

打包后的应用通过 [core/app_paths.py](../core/app_paths.py) 自动切换路径（`get_app_root()` 返回 exe 所在目录），用户数据仍写入独立的 `_data/` 目录。

### 4.6 运维脚本

| 脚本 | 用途 | 执行方式 |
|------|------|---------|
| [scripts/dev.ps1](../scripts/dev.ps1) | 开发命令统一入口（见 §4.4） | `.\scripts\dev.ps1 <command>` |
| [scripts/check_db.py](../scripts/check_db.py) | 数据库完整性检查 | `python scripts/check_db.py` |
| [scripts/verify_integration.py](../scripts/verify_integration.py) | 模块集成验证 | `python scripts/verify_integration.py` |
| [scripts/import_legacy_drawings.py](../scripts/import_legacy_drawings.py) | 旧图纸批量导入图纸库 | `python scripts/import_legacy_drawings.py` |
| [scripts/init_terminal_data.py](../scripts/init_terminal_data.py) | 端子基础数据初始化 | `python scripts/init_terminal_data.py` |

### 4.7 常见问题排查

| 现象 | 原因与解决 |
|------|-----------|
| 启动即退出，无窗口 | 已有实例在运行（单实例锁占用 127.0.0.1:52147）。关闭已有实例，或任务管理器结束残留 `StampDesignToolkit` 进程 |
| 窗口白屏 | 前端构建状态异常。运行 `.\scripts\dev.ps1 build-frontend-dev` 重置为 dev 构建；或设 `$env:FRONTEND_MODE='dev'` 启动 |
| 数据库初始化警告但不退出 | 属预期行为（初始化失败不阻塞启动）。查看 `_data/logs/mold_studio.error.log` 定位原因 |
| `Activate.ps1` 无法执行 | PowerShell 执行策略限制：`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| 依赖安装失败 | 确认 Python ≥ 3.10；科学计算包（numpy/scipy）建议直接安装 `requirements.txt` 锁定版本 |
| 浏览器访问 61550 无响应 | `run_web.py` 绑定 127.0.0.1，仅本机可访问，且需确认脚本正在运行 |

> 运行日志统一位于 `_data/logs/`（主日志 `mold_studio.log`、错误日志 `mold_studio.error.log`、慢查询日志 `mold_studio.slow.log`），日志自动携带请求 ID 便于追踪。

---

## 5. 核心层：core/（基础设施）

无业务语义、被所有上层依赖的基础模块。

### 5.1 [app_paths.py](../core/app_paths.py)

统一处理**开发环境 vs PyInstaller 打包环境**的路径差异。

| 函数 | 说明 |
|------|------|
| `get_app_root()` | 应用根目录（开发=项目根；打包=exe 所在目录） |
| `get_user_data_dir()` | 用户数据目录（`_data/`） |
| `get_config_path()` / `get_db_path()` / `get_log_dir()` | 配置 / 数据库 / 日志路径 |
| `ensure_within_dir()` | 路径安全校验，防止目录穿越 |

### 5.2 [config_manager.py](../core/config_manager.py)

| 要素 | 说明 |
|------|------|
| 默认配置 dict | 应用全量默认配置（含敏感字段清单、LLM 提供商配置） |
| `ConfigManager`（单例） | 加载 `config.json`、敏感字段加密/解密（基于 `cryptography`）、原子写入 |
| `get_llm_providers()` 等 | LLM 提供商配置读取 API |

### 5.3 [logger.py](../core/logger.py)

全局日志系统：控制台 + 主日志 + 错误日志 + 慢日志，支持：
- `set_request_id()` / `get_request_id()` — 请求 ID 追踪（contextvars，贯穿单请求全链路）
- `apply_log_config()` — 运行时从 config.json 调整级别
- 过期日志自动清理

### 5.4 其他

| 模块 | 关键类/函数 | 说明 |
|------|------------|------|
| [calc_cache.py](../core/calc_cache.py) | `CalcCache`, `make_cache_key` | 计算结果缓存：TTL、FIFO 淘汰、分类失效、命中率统计、线程安全 |
| [pagination.py](../core/pagination.py) | `Page`, `Paginator`, `paginate` | 通用分页：COUNT(*) + LIMIT/OFFSET 封装 |
| [sql_security.py](../core/sql_security.py) | `validate_table_name`, `build_set_clause` | SQL 标识符白名单校验，防注入（mypy strict 模块） |
| `constants.py` / `common.py` / `common_data.py` | — | 常量与公共数据 |
| `terminal_data.py` / `furniture_terminal_data.py` | — | 端子/小家具端子内置数据 |
| `db_maintenance.py` | — | 数据库维护（VACUUM 等） |
| `result_labels.py` | — | 计算结果展示标签 |

> 国际化文案位于根目录 `locales/en.json` / `zh.json`。

---

## 6. 业务层：backend/（领域逻辑）

### 6.1 子包职责

| 子包 | 导出的关键类 | 职责 |
|------|-------------|------|
| [ai/](../backend/ai/) | `LLMProvider`, `LLMAdapter`, `get_llm_adapter` | LLM 多提供商适配（OpenAI 兼容协议等） |
| [cad/](../backend/cad/) | `TerminalCADDrawer`, `DrawingEditTools`, `SymbolAnnotationTools`, `TextBlockTools`, `LayerManager`, `StyleManager` | DXF 绘图核心：图元绘制、编辑工具、符号标注、文字块、图层与样式管理 |
| [calculation/](../backend/calculation/) | `TerminalCalculationEngine`, `get_terminal_engine` | 端子冲压计算引擎及结果类型 |
| [cost/](../backend/cost/) | `TerminalCostCalculator` | 端子成本核算 |
| [database/](../backend/database/) | `Database`, `get_db`, `init_database` | SQLite 持久层（见 §10） |
| [design/](../backend/design/) | `TerminalDieDesign`, `TerminalStripLayout` | 模具结构设计与料带排样 |
| [drawing_tools/](../backend/drawing_tools/) | `dxf_preview`, `dxf_to_3d` | DXF/DWG 图纸预览生成与 3D 转换 |
| [material/](../backend/material/) | `TerminalMaterialKnowledge` | 材料知识库（性能参数、选材规则） |
| [quality/](../backend/quality/) | `TerminalQualityControl` | 质量控制（公差、缺陷分析） |
| [stamping_3d/](../backend/stamping_3d/) | `Stamping3DBuilder`, `StampingSimulator`, `GeometryAnalyzer`, `Stamping3DExporter` | 3D 参数化建模、冲压仿真、几何分析、STL 导出 |
| [tools/](../backend/tools/) | `AuxiliaryTools`, `TerminalToolboxEngine` | 辅助计算工具与工具箱引擎 |

### 6.2 stamping_3d 子包结构

- `model_builder.py` — 参数化建模
- `geometry_utils.py` — 几何工具（shapely/numpy）
- `exporter.py` — 3D 导出（STL/OBJ/Three.js/JSON）
- `stamping_simulation.py` — 冲压仿真

### 6.3 backend 根目录独立模块（迁移中间态）

以下模块尚未归入子包，属于历史遗留（多来自 PySide6 版），正逐步重组：

| 模块 | 职责 |
|------|------|
| `calculation_engine.py` / `unfold_calculation_engine.py` / `expression_parser.py` | 通用计算引擎框架、展开计算、表达式解析 |
| `high_speed_progressive_die.py` | 高速级进模设计 |
| `mold_base_selector.py` / `nitrogen_spring_selector.py` | 模架选型 / 氮气弹簧选型 |
| `punch_die_generator.py` | 冲针模具生成 |
| `quotation_engine.py` / `quotation_manager.py` / `quotation_database.py` / `quotation_template_manager.py` / `cost_estimator.py` | 报价体系 |
| `ai_integration.py` / `ai_cad_center.py` / `ai_drawing_review.py` / `ai_workbench.py` / `skill_handlers.py` | AI 集成（对话、CAD 中心、图纸审查、工作台、技能） |
| `auto_cad_drawer.py` / `drawing_manager.py` / `batch_export_engine.py` / `export_engine.py` | 自动绘图、图纸管理、批量/统一导出 |
| `auth_manager.py` / `system_manager.py` / `notification_manager.py` / `backup_manager.py` / `update_checker.py` | 系统服务（认证、系统、通知、备份、更新） |
| `project_manager.py` / `history_analyzer.py` / `statistics_manager.py` / `report_generator.py` / `review_manager.py` | 业务管理 |
| `handbook_knowledge.py` / `validation_engine.py` / `mcp_3d_service.py` / `query_repository.py` | 设计手册、校验引擎、MCP 3D 服务、查询仓储 |

---

## 7. 服务层：app/（MVVM 服务）

### 7.1 [ServiceLocator](../app/mvvm/services.py)

静态服务定位器，核心 API：

| 方法 | 说明 |
|------|------|
| `register(name, instance)` | 注册服务实例 |
| `register_factory(name, factory)` | 注册工厂（延迟创建） |
| `get(name)` | 获取服务（实例 → 工厂创建并缓存 → KeyError） |
| `try_get(name)` | 获取失败返回 None |
| `clear()` | 清空（测试用） |

`register_default_services()` 注册 11 个服务（全部工厂延迟初始化）：

`calculation` / `material` / `quotation` / `project` / `drawing` / `ai` / `system` / `statistics` / `history` / `cad` / `stamping_3d`

### 7.2 [app/services/](../app/services/) 服务清单

| 服务 | 职责与关键方法 |
|------|---------------|
| `CalculationService` | 延迟初始化各计算引擎；`get_calc_types()`、`_get_adapter()` 统一计算入口 |
| `MaterialService` | 材料列表、统一材料库、搜索、按 ID 查询、添加材料 |
| `QuotationService` | 报价计算、重量/材料费计算、报价单创建 |
| `ProjectService` | 项目 CRUD 与管理 |
| `DrawingService` | 图纸管理（DXF 库浏览、导入导出） |
| `AIService` | 延迟初始化 AI 子服务；`chat()` 同步对话、`chat_stream()` 流式对话 |
| `SystemService` | 认证（`auth_manager`）、备份、通知、更新等系统服务聚合 |
| `StatisticsService` | 统计分析 |
| `HistoryService` | 计算历史读写 |
| `CADService` | CAD 工具箱（线型、块、符号、工具历史） |
| `Stamping3DService` | 3D 冲压中心服务 |

### 7.3 [nav_config.py](../app/nav_config.py)

导航结构**唯一权威数据源**，同时驱动侧边栏、扁平导航项、页面中文名、页面分组：

- `PRO_NAV_CONFIG` — 5 个分组的导航树：设计核心 / 高级设计 / 业务管理 / AI 助手 / 系统管理
- `NAV_ITEMS` — 扁平化导航项（派生）
- `PAGE_NAMES` / `GROUP_OF_PAGE` — key → 中文名 / 分组（派生）

修改导航只需维护 `PRO_NAV_CONFIG` 与 `_STANDALONE_NAV_ITEMS`。

---

## 8. API 层：webapp/（Flask 后端）

### 8.1 应用工厂 [create_app()](../webapp/__init__.py)

1. 模板/静态目录指向 `web/templates`、`web/static`
2. 注册默认服务（`register_default_services()`）
3. 安装 CORS（`webapp/cors.py`）
4. 注册 17 个蓝图（`register_blueprints()`）
5. 注册全局错误处理器（400/404/405/413/500/未捕获异常；错误详情仅写日志）
6. 注册 Swagger 文档路由（`/api/docs`、`/api/openapi.json`，仅开发模式）
7. 注入静态资源版本号（context_processor：`use_bundle` / `static_version` / `fp()` 指纹函数）
8. 请求 ID 中间件（`X-Request-ID` 请求头透传）
9. 从 `config.json` 应用日志配置
10. 首页 `/` 渲染 `index.html`；`/favicon.ico` 返回 204 + Cache-Control

### 8.2 蓝图清单（[webapp/api/__init__.py](../webapp/api/__init__.py)）

| 蓝图 | URL 前缀 | 职责 |
|------|---------|------|
| `calculation` | `/api/calc` | 工程计算 |
| `material` | `/api/material` | 材料库 |
| `quotation` | `/api/quotation` | 报价管理 |
| `project` | `/api/project` | 项目管理 |
| `drawing` | `/api/drawing` | 图纸管理 |
| `ai` | `/api/ai` | AI 对话/设置/工作台 |
| `system` | `/api/system` | 系统（认证/备份/通知/更新） |
| `statistics` | `/api/statistics` | 统计分析 |
| `history` | `/api/history` | 计算历史 |
| `cad` | `/api/cad` | CAD 工具 |
| `nav` | `/api` | 导航配置 |
| `smart` | `/api/smart` | 智能化功能（主蓝图 33 行，挂载 5 个子模块：`smart_diagnose` / `smart_knowledge` / `smart_mold_knowledge` / `smart_project` / `smart_recommend`） |
| `terminal` | `/api/terminal` | 端子模块 |
| `furniture_terminal` | `/api/furniture_terminal` | 小家具端子手册 |
| `terminal_designer` | `/api/terminal_designer` | 端子设计器 |
| `stamping_3d` | `/api/stamping-3d` | 3D 冲压中心 |
| `pages` | `/pages/<name>` | HTML 页面路由（无前缀） |

API 设计规范详见 [docs/API_DESIGN.md](API_DESIGN.md)：统一响应 `{success, data, error, meta?}`、路径 kebab-case、字段 snake_case、Bearer Token 零信任认证。

### 8.3 关键支撑组件

| 模块 | 说明 |
|------|------|
| [server.py](../webapp/server.py) | `FlaskServer`：werkzeug 后台线程；`port=0` 自动分配空闲端口；**强制 127.0.0.1 白名单**（`localhost`/`127.0.0.1`），防局域网暴露；`shutdown()` 供 PyWebView 退出清理 |
| [response.py](../webapp/response.py) | `ok()` → `{success:true, data, error:null}`；`fail()` → `{success:false, data:null, error}`；`normalize()` 将 service 返回值自动归一化 |
| [auth_decorator.py](../webapp/auth_decorator.py) | `@require_permission(perm)`：解析 `Authorization: Bearer <token>`，经 `SystemService.auth_manager` 校验；失败返回 401/403/503；已认证用户注入 `request.current_user` |
| [desktop.py](../webapp/desktop.py) | `SingleInstance`（端口锁 52147）、`DesktopAPI`（JS Bridge：`pick_open_path` / `pick_save_path` 等原生对话框） |
| [api_doc.py](../webapp/api_doc.py) | `@api_doc` 装饰器声明元数据，自动生成 Swagger UI |

---

## 9. 前端：web/（页面与静态资源）

### 9.1 页面组织

- **主模板** `web/templates/index.html`：SPA 壳，侧边栏按 `navGroups` 分组渲染（Alpine.js `x-for`），顶部 Tab 导航切换分组
- **页面文件** `web/pages/*.html`：30 个功能页面片段，经 `/pages/<name>` 路由按需加载（白名单 `_ALLOWED_PAGES` 位于 `webapp/api/pages.py`）
- **页面 JS** `web/static/js/pages/*.js`：每页一个控制器

页面与导航分组（`app/nav_config.py`）：

| 分组 | 页面 |
|------|------|
| 设计核心 | dashboard / engineering / progressive_die / cad_tools / drawing_management |
| 高级设计 | stamping_expert / terminal_design / terminal_toolbox / terminal_library / terminal_drawings / furniture_terminal_handbook / die_life / stamping_3d_center / mold_3d / mold_3d_visualization |
| 0.3散粒插片项目 | die_3d_center（3D 仿真中心：标签切换 `/static/die-viewer/` 下 5 个静态 3D 视图，快捷键 1–5 / R / F） |
| 业务管理 | quotation / project / material / statistics |
| AI 助手 | ai_chat / ai_settings |
| 系统管理 | history / export_center / notification_center / system_admin / health_check / help_center / backup |
| 独立 | settings |

### 9.2 JS 架构（`web/static/js/`）

| 文件 | 职责 |
|------|------|
| [api.js](../web/static/js/api.js) | 统一 API 客户端：`request()` 封装 fetch、认证 header、超时、401 登出；`get/post/put/del` 快捷方法 |
| [app.js](../web/static/js/app.js) | `App.pageFactories` 页面渲染函数缓存；`PAGE_LIB_DEPS` 定义各页面按需加载的第三方库（如 dashboard 用 chart，ai_chat 用 marked/purify）；路由 `navigate(key)` |
| `components.js` | 公共组件 |
| `smart_presets.js` | 智能预设 |
| `lib/` | alpine.min.js / chart.min.js / lucide.min.js / marked.min.js / purify.min.js |
| `../vendor/three/` | three.js r128 / r147 + OrbitControls（`mold_3d_visualization`、`stamping_3d_center` 等 3D 页面按需加载） |
| `../die-viewer/` | 0.3散粒插片 5 个静态 3D 视图（`real_structure` / `bom_assembly` / `grinding` / `wirecut` / `ultimate_sim`），由 `die_3d_center` 页面以 iframe 嵌入 |
| `app.bundle.js` / `production.bundle.css` | prod 模式合并产物（`tools/build_frontend.py` 生成） |

### 9.3 CSS 架构（`web/static/css/`）

`tokens.css`（设计变量）→ `base.css` → `layout.css` → `components.css` → `pages.css` / `pages-extras.css` / 专项样式（progressive_die、terminal_drawings）。prod 模式合并为 `production.bundle.css`。

### 9.4 资源加载策略

- **dev**：公共 JS/CSS 分文件加载，`?v={{ fp(path) }}` 指纹
- **prod**：`use_bundle=True` 时加载合并 bundle
- 模式由环境变量 `FRONTEND_MODE` 或 `build-manifest.json` 决定
- Alpine.js 最后初始化，避免闪烁

---

## 10. 数据库设计

**存储**：SQLite，单库 `_data/calculation_history.db`（WAL 模式，`synchronous`/`busy_timeout`/`foreign_keys` 已配置）。

### 10.1 组合结构（[backend/database/](../backend/database/)）

`Database` 类通过多继承组合（顺序敏感）：

```
Database(
  DatabaseBase,        # 连接管理 + 单例 + IO 重试装饰器
  SchemaMixin,        # 表结构定义 + 初始化与迁移
  HistoryRepoMixin,   # 计算历史 CRUD
  MaterialRepoMixin,  # 材料库 CRUD
  SpringRepoMixin,    # 弹簧库 CRUD
  ChatRepoMixin,      # AI 聊天记录 CRUD
  TerminalRepoMixin,  # 端子模块 CRUD
  CadRepoMixin,       # CAD 工具箱 CRUD
)
```

- 单例：`Database()` / `get_db()` 返回同一实例
- **统一 IO 重试**：所有 CRUD 方法在包 `__init__.py` 中批量挂 `_retry_on_io_error()` 装饰器（应对 SQLite IO 偶发错误）

### 10.2 关键文件

| 文件 | 说明 |
|------|------|
| `base.py` | `DatabaseBase`：`_connect_with_retry()` 连接重试、WAL 配置；`DB_FILENAME`、`SCHEMA_VERSION` |
| `schema.py` | `init_database()`：`_init_database_once()` → 索引创建 → **schema 迁移**（`MigrationRunner`，失败不阻塞启动）→ 启动维护 → 材料/弹簧/端子/CAD 默认数据初始化 |
| `migrations/` | `base.py`（迁移基类）+ `runner.py`（迁移执行器），兼容旧库升级 |
| 各 `*_repo.py` | 业务表 CRUD Mixin |

### 10.3 主要数据域

计算历史、材料库、弹簧库、AI 聊天会话与消息、端子（材料/缺陷/分类/镀层工艺）、CAD 工具箱（线型/块/符号/工具历史/技能/MCP 服务/设计会话）、报价、项目、用户与权限。

---

## 11. 依赖关系

### 11.1 内部分层依赖（单向）

```
webapp (API)  →  app (Service)  →  backend (领域)  →  core (基础)
      ↑                                                    ↑
      └────────────── web (前端，仅经 HTTP) ────────────────┘
```

- `core` 不依赖任何上层；被所有层引用
- `backend` 依赖 `core`
- `app.services` 封装 `backend`，不直接暴露领域类
- `webapp.api` 通过 `ServiceLocator` 获取服务（不直接 import backend，便于 mock）
- 例外：`webapp/__init__.py` 直接引用 `core.logger` / `core.app_paths` / `core.config_manager`（基础设施允许跨层）

### 11.2 运行时第三方依赖（[pyproject.toml](../pyproject.toml)）

| 依赖 | 用途 |
|------|------|
| `flask` / `werkzeug` | Web 框架与服务器 |
| `pywebview` | 桌面壳 |
| `numpy` / `scipy` / `pandas` | 数值计算与数据处理 |
| `ezdxf` | DXF 读写与绘制 |
| `shapely` | 几何运算（排样/3D） |
| `httpx` | LLM API 调用 |
| `openpyxl` / `fpdf2` / `python-docx` / `reportlab` / `PyMuPDF` | Excel/PDF/Word 导出与文档处理 |
| `cryptography` | 配置敏感字段加密 |
| `Pillow` | 图像处理（安全基线版本） |
| `PyYAML` | YAML 解析 |

Python ≥ 3.10（开发环境为 3.13）。

### 11.3 前端依赖（本地 vendored，`web/static/js/lib/`）

Alpine.js（响应式）、Chart.js（图表）、Lucide（图标）、marked + DOMPurify（Markdown 渲染与 XSS 防护）；3D 页面额外使用本地化的 three.js（`web/static/vendor/three/`，r128 供页面运行时加载，r147 备用）。

---

## 12. 测试体系

- **框架**：pytest（`tests/`），标记：`unit` / `integration` / `e2e` / `slow`
- **结构**：
  - `tests/unit/` — 24 个单元测试文件（auth_decorator、auth_manager、backup_manager、bugfix_regression、common、config_manager、database_crud、die_3d_center、engineering、expression_parser、frontend_build、logger_enhanced、migrations、notification_manager、performance、project_manager、quotation_engine、response、review_manager、sql_security、statistics_manager、system_manager、update_checker、validation_engine）
  - `tests/` 根 — 集成测试（ai_integration、calculations、llm_providers、terminal_cad_drawer）
  - `tests/conftest.py` — 公共 fixture
  - 截至 2026-12-17 共收集 891 个用例
- **覆盖率**：coverage source = `core/backend/webapp/app`，`fail_under = 9`（渐进提升：20 → 40 → 60）；核心模块已达 expression_parser 96% / config_manager 87% / database 60%
- **安全扫描**：bandit（跳过 B101/B311）、pip-audit

```bash
# 运行测试
.venv\Scripts\python.exe -m pytest

# 仅单元测试（排除慢测试）
.venv\Scripts\python.exe -m pytest -m "not slow"
```

---

## 13. 工程化配置

| 工具 | 配置要点 |
|------|---------|
| **ruff** | line-length=120，规则 E/W/F/I，isort first-party = `core/backend/webapp/config/app` |
| **black** | line-length=120，target py310-312 |
| **mypy** | 渐进式（非 strict）；`core.sql_security` / `core.pagination` / `core.calc_cache` 例外启用 strict；CI 不阻塞 |
| **pre-commit** | `.pre-commit-config.yaml` |
| **pytest** | `-v --tb=short --strict-markers` |
| **GitHub Actions** | `ci.yml`（检查）/ `build.yml`（构建） |

### 13.1 约定速查

- 响应格式：所有 API 返回 `{success, data, error, meta?}`
- 路径 kebab-case，字段 snake_case
- 服务获取：`ServiceLocator.get("calculation")` 等 11 个服务名
- 日志：`from core.logger import logger`，自动携带请求 ID
- 导航新增页面：改 `app/nav_config.py` + `web/pages/<key>.html` + `web/static/js/pages/<key>.js`
- 数据库新表：在 `backend/database/schema.py` 定义 + 新建 Repo Mixin 并组合进 `Database`

---

## 14. 项目优化与改进分析

> 基于 2026-08-28 的代码静态分析与数据度量（文件规模、重复结构、测试覆盖、仓库状态）；2026-12-17 更新完成状态。

### 14.1 P0 — 工程基础设施（最紧急）

**① 版本控制缺失 — ✅ 已解决**

仓库已初始化 Git，`.gitignore` 生效，CI 配置就绪。

**② 仓库卫生 — ✅ 已整理（2026-12-17）**

| 类型 | 示例 | 处置 |
|------|------|------|
| 临时调试脚本 | 根目录 `_tmp_diag_endpoint.py`、`_tmp_diag_preview.py`、`_tmp_flask_test.py` | 已删除 |
| 运行时产物 | `_data/logs/` 日志、`calculation_history.db-wal/-shm` | `.gitignore` 覆盖 |
| IDE/工具缓存 | `.idea/`、`.pytest_cache/`、`.ruff_cache/`、`__pycache__/`、`.cache/` | `.gitignore` 覆盖 |
| 双日志目录 | `core/logs/` 与 `_data/logs/` 并存 | 迁移后清理旧目录 |
| 覆盖率产物 | `.coverage`、`coverage.json` | 已删除（可再生），`.gitignore` 覆盖 |
| 根目录散落文件 | `trae_*.png` 截图、`output.dxf`、4 份根目录 Markdown | 截图移至 `.screenshots/`（忽略）；`output.dxf` 移至 `_data/exports/`；文档归入 `docs/` 子目录（见 `docs/README.md`） |

### 14.2 P1 — 架构与代码组织

**③ backend「双轨结构」——最大技术债**

根目录 38 个散落模块与 11 个子包平行共存，且存在同名职责重复：

| 根目录（旧） | 子包（新） | 冲突 |
|------|------|------|
| `calculation_engine.py`（682 行 `CalculationEngine`） | `backend/calculation/engine.py`（1389 行 `TerminalCalculationEngine`） | 两套并行计算引擎 |
| `quotation_database.py`（231 行） | `backend/database/` | 绕过主数据库的独立报价存储 |
| `mcp_3d_service.py`（353 行） | `backend/stamping_3d/` | 3D 服务两处实现 |
| `ai_integration.py` 等 4 个 AI 模块 | `backend/ai/`（仅 llm_adapter） | AI 拆分只做了一半 |

`CalculationService._get_adapter()` 实际是在用适配层弥合新旧引擎。**建议**：制定迁移清单，按「quotation → ai → 3d → calculation」顺序收编进子包，每迁移一个模块补一组测试后删除旧文件。

**④ 巨型文件（God File）**

| 文件 | 规模 | 建议 |
|------|------|------|
| `backend/calculation/engine.py` | 1389 行 | 按计算类型拆分（展开/回弹/接触力） |
| `backend/handbook_knowledge.py` | 816 行 | 手册知识改为 JSON/YAML 数据文件驱动 |
| `web/static/js/pages/furniture_terminal_handbook.js` | 56.5 KB | 前端最大文件，见 §14.4 |
| `backend/database/terminal_repo.py` + `schema.py` | 383 + 494 行 | 表定义集中膨胀，见 §14.3 |

> `webapp/api/smart.py`（曾 1321 行）已拆分为主蓝图（33 行）+ 5 个子模块（`smart_diagnose` / `smart_knowledge` / `smart_mold_knowledge` / `smart_project` / `smart_recommend`）。

**⑤ 数据库层设计隐患**

- `Database` God Class：8 个 Mixin 组合出 60+ CRUD 方法的单例类，任何新业务都要改这个类（违反开闭原则）
- 单连接 + threaded Flask：SQLite 连接默认不可跨线程，当前靠 WAL + busy_timeout 缓解，高并发下（如 3D 计算 + 导出同时进行）可能出现 `database is locked`
- **建议**：迁移到 thread-local 连接；新表不再进 Mixin，改为独立 Repository 类

**⑥ 启动链路冗余**

`run_web.py` 手动调用 `register_default_services()` + `init_database()`，而 `create_app()` 内部又会再注册一次（幂等但冗余）。**建议**：初始化逻辑全部收敛进 `create_app()`，入口只保留参数解析。

**⑦ 认证兼容回退风险 — ✅ 已解决**

`webapp/auth_decorator.py` 已移除 `_current_user` 共享内存回退，改为从请求解析 Bearer token 校验后注入 `request.current_user` / `g.current_user`。

### 14.3 P1 — 测试体系

**⑧ 覆盖率基线过低**

- `fail_under = 9`（即 9%），注释里的目标 20→40→60 尚未启动
- 大模块零测试：`handbook_knowledge.py`（816 行）、`drawing_manager.py`（709 行）
- 已有测试质量不错（24 个单测文件覆盖安全/配置/迁移，当前共 891 个用例），问题在**广度**而非深度
- **建议**：优先给「有状态、有 IO」的模块补测（database repos、drawing_manager）；每次迁移双轨模块时同步补测，目标半年内到 30%

### 14.4 P2 — 前端工程化

**⑨ 无模块化体系**

- 页面 JS 均为全局脚本（最大 56KB），30 个页面间大量复制粘贴模式（表格渲染、表单校验、toast）
- `tools/build_frontend.py` 只做拼接压缩，无 Tree-shaking、无 Source Map、无类型检查
- **建议**：渐进式引入 Vite + ES Module（可保留 Alpine.js），先从最大 3 个页面 JS 开始改写

**⑩ 国际化覆盖不明**

`locales/en.json` / `zh.json` 存在，但 30 个页面 HTML/JS 中硬编码中文比例未知。若双语是目标，需建立 lint 规则拦截硬编码字符串。

### 14.5 P2 — 性能与运维

**⑪ 可优化点**

- **CalcCache 利用率**：缓存设施完善（TTL/FIFO/命中率统计），但 API 层未见普遍接线——计算类端点可统一套缓存装饰器
- **前端按需加载**：`PAGE_LIB_DEPS` 已实现库级懒加载，但页面 JS 本身全部预加载，可改为 fetch 页面时并行拉取
- **打包体积**：PyInstaller 打包 numpy/scipy/pandas 全量，可通过 `--exclude-module` + 按需导入削减（预计可减 40%+）

### 14.6 改进路线图

| 阶段 | 内容 | 状态 |
|------|------|------|
| 第 1 步 | git init + 仓库清理 + `.gitignore` 完善，让 CI 真正跑起来 | ✅ 已完成（本次） |
| 第 2 步 | 拆分 smart.py；移除 auth 回退逻辑；收敛启动链路 | 部分完成（smart.py 已拆分、auth 回退已移除；启动链路收敛待办） |
| 第 3 步 | backend 双轨收编（每次一个模块 + 补测试），覆盖率 9% → 20% | 待办 |
| 第 4 步 | 数据库 Repository 化；前端 Vite 化改造 | 待办 |

---

*文档生成时间：2026-08-28 · 2026-12-17 更新（目录结构、页面/蓝图/测试数量、3D 仿真中心、优化项完成状态）· 基于代码库当前状态静态分析*
