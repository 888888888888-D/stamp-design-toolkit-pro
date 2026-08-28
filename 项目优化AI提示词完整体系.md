# 冲压设计辅助工具箱 Pro — 项目优化与改善 AI 提示词完整体系

> 版本：v1.0
> 适用：代码重构、性能优化、安全加固、工程化提升
> 使用方式：将对应模块的提示词复制给 AI，配合项目源代码使用

---

## 📋 项目基础信息（所有优化任务前置上下文）

### 项目概述
```
项目名称：冲压设计辅助工具箱 Pro (Stamp Design Toolkit Pro)
当前版本：v2.0.0
项目类型：桌面端工业软件（Flask + PyWebView + HTML/CSS/JS）
技术栈：
  - 后端：Python 3.10+, Flask 3.0, SQLite
  - 前端：HTML5 + CSS3 + Alpine.js + Chart.js
  - 桌面壳：PyWebView 5.0
  - CAD交互：ezdxf, Shapely, PyMuPDF
  - 文档导出：openpyxl, python-docx, fpdf2, reportlab
  - 科学计算：numpy, scipy, pandas
```

### 项目目录结构
```
项目根目录/
├── main.py                    # 应用入口（Web桌面版）
├── run_web.py                 # 纯Web模式入口
├── config.json                # 配置文件
├── requirements.txt           # 依赖清单
├── pyproject.toml             # 项目配置
├── _fix_cors.py               # CORS临时补丁
│
├── core/                      # 核心基础层
│   ├── app_paths.py           # 路径管理
│   ├── calc_cache.py          # 计算缓存
│   ├── common.py              # 通用工具
│   ├── common_data.py         # 公共数据
│   ├── config_manager.py      # 配置管理
│   ├── constants.py           # 常量定义
│   ├── locale_manager.py      # 国际化
│   ├── logger.py              # 日志系统
│   ├── result_labels.py       # 结果标签
│   ├── sql_security.py        # SQL安全
│   └── terminal_data.py       # 终端数据（58KB，较大）
│
├── backend/                   # 业务逻辑层（核心）
│   ├── database.py            # ⚠️ 数据库管理（71KB，69个函数，需拆分）
│   ├── calculation_engine.py  # 计算引擎（31KB）
│   ├── ai_integration.py      # AI集成
│   ├── ai_workbench.py        # AI工作台
│   ├── ai_cad_center.py       # AI CAD中心
│   ├── auth_manager.py        # 认证管理
│   ├── backup_manager.py      # 备份管理
│   ├── business_integration.py # 业务集成
│   ├── cost_estimator.py      # 成本估算
│   ├── drawing_manager.py     # 图纸管理
│   ├── erp_integration.py     # ERP集成
│   ├── export_engine.py       # 导出引擎
│   ├── batch_export_engine.py # 批量导出
│   ├── expression_parser.py   # 表达式解析
│   ├── handbook_knowledge.py  # 手册知识库（40KB）
│   ├── quotation_engine.py    # 报价引擎
│   ├── quotation_manager.py   # 报价管理
│   ├── quotation_database.py  # 报价数据库
│   ├── review_manager.py      # 审核管理
│   ├── statistics_manager.py  # 统计管理
│   ├── validation_engine.py   # 校验引擎
│   ├── project_manager.py     # 项目管理
│   ├── report_generator.py    # 报告生成
│   ├── notification_manager.py # 通知管理
│   ├── system_manager.py      # 系统管理
│   ├── update_checker.py      # 更新检查
│   ├── mcp_3d_service.py      # 3D服务
│   ├── springback_model.py    # 回弹模型
│   ├── mold_base_selector.py  # 模架选择
│   ├── nitrogen_spring_selector.py # 氮气弹簧选择
│   ├── punch_die_generator.py # 凸凹模生成
│   ├── high_speed_progressive_die.py # 高速级进模
│   ├── unfold_calculation_engine.py # 展开计算
│   ├── auto_cad_drawer.py     # 自动CAD绘图
│   ├── skill_handlers.py      # Skill处理器
│   ├── query_repository.py    # 查询仓库
│   ├── history_analyzer.py    # 历史分析
│   │
│   └── ⚠️ terminal_ 系列模块（15个，命名待优化）
│       ├── terminal_cad_drawer.py          # 77KB（最大）
│       ├── terminal_calculation_engine.py  # 40KB
│       ├── terminal_cost_calculator.py     # 33KB
│       ├── terminal_die_design.py          # 38KB
│       ├── terminal_quality_control.py     # 45KB
│       ├── terminal_strip_layout.py        # 30KB
│       ├── terminal_material_knowledge.py  # 35KB
│       ├── terminal_auxiliary_tools.py     # 28KB
│       ├── terminal_drawing_tools.py       # 23KB
│       ├── terminal_symbol_tools.py        # 27KB
│       ├── terminal_text_block_tools.py    # 16KB
│       ├── terminal_layer_manager.py       # 15KB
│       ├── terminal_style_manager.py       # 13KB
│       ├── terminal_llm_adapter.py         # 17KB
│       └── terminal_toolbox_engine.py      # 16KB
│
├── webapp/                    # Flask Web层
│   ├── __init__.py            # 应用工厂
│   ├── auth_decorator.py      # 认证装饰器
│   ├── cors.py                # CORS配置
│   ├── desktop.py             # 桌面启动
│   ├── response.py            # 响应封装
│   ├── server.py              # 服务器
│   └── api/                   # API蓝图（11个蓝图，131个端点）
│       ├── ai.py
│       ├── cad.py
│       ├── calculation.py
│       ├── drawing.py
│       ├── history.py
│       ├── material.py
│       ├── nav.py
│       ├── pages.py
│       ├── project.py
│       ├── quotation.py
│       ├── statistics.py
│       └── system.py
│
├── web/                       # 前端资源
│   ├── pages/                 # 25个HTML页面
│   ├── templates/             # 模板（index.html）
│   └── static/
│       ├── css/               # 6个CSS文件，~200KB
│       └── js/
│           ├── lib/           # 第三方库，~720KB
│           └── pages/         # 25个页面对应JS
│
├── pyside_app/                # PySide遗留代码（迁移中）
├── tests/                     # 测试（仅4个文件，覆盖不足）
├── docs/                      # 文档
├── tools/                     # 工具脚本
├── scripts/                   # 脚本
├── config/                    # 配置
├── locales/                   # 国际化
├── qss/                       # 样式（PySide遗留）
├── drawings/                  # 图纸
├── _data/                     # 业务数据
└── _data_tmp/                 # 临时数据
```

### 核心设计原则（优化时必须遵守）
1. **向后兼容**：所有优化不得破坏现有API接口和数据格式
2. **渐进式重构**：优先保留外部接口，内部逐步替换
3. **单例模式**：Database、ConfigManager 等核心组件使用单例
4. **线程安全**：SQLite 连接使用 threading.local 线程隔离
5. **错误重试**：数据库操作支持临时性错误自动重试
6. **日志完整**：关键操作必须有日志记录，异常必须有堆栈

---

## 🔧 优化任务一：数据库模块拆分重构

### 提示词
```
【角色】资深Python架构师，精通SQLite数据库设计和模块化重构

【任务】将 backend/database.py（71KB，69个函数）拆分为模块化的数据库包

【项目背景】
这是一个冲压模具设计辅助工具，使用SQLite作为本地数据库。当前 database.py 是一个71KB的巨型文件，
包含了数据库连接管理、10+张表的CRUD操作、初始化逻辑、查询方法等所有内容，维护成本极高。

【拆分目标】
1. 创建 backend/database/ 包，按职责拆分为多个文件
2. 保持 Database 单例类作为统一入口，外部调用接口不变
3. 保留所有现有功能，不破坏业务层代码
4. 每个文件职责单一，不超过300行

【拆分方案】
backend/database/
├── __init__.py          # 导出 Database 单例，保持向后兼容
├── base.py              # 基础连接管理
│   ├── Database 单例类框架
│   ├── 连接创建与重试逻辑（_connect_with_retry）
│   ├── 线程本地存储（threading.local）
│   ├── WAL模式、busy_timeout等PRAGMA配置
│   ├── 连接关闭方法
│
├── schema.py            # 表结构定义与初始化
│   ├── SCHEMA_VERSION 常量
│   ├── 所有 CREATE TABLE 语句
│   ├── init_database() 初始化入口
│   ├── 索引创建语句
│
├── migrations.py        # 数据库迁移（新增功能）
│   ├── schema_migrations 表
│   ├── 版本号管理
│   ├── 迁移执行框架
│   ├── v1 -> v2 示例迁移
│
├── history_repo.py      # 计算历史仓储
│   ├── calculation_history 表的所有CRUD
│   ├── 分页查询
│   ├── 按类型筛选
│   ├── 统计方法
│
├── material_repo.py     # 材料库仓储
│   ├── materials 表的所有CRUD
│   ├── 材料查询、搜索
│   ├── 批量导入导出
│
├── spring_repo.py       # 弹簧库仓储
│   ├── springs / nitrogen_springs 表
│   ├── 参数查询、选型匹配
│
├── chat_repo.py         # AI聊天记录仓储
│   ├── chat_history / chat_sessions 表
│   ├── 会话管理
│   ├── 消息CRUD
│
├── quotation_repo.py    # 报价数据仓储
│   ├── quotations / quotation_items 表
│   ├── 报价单CRUD
│
└── query_repo.py        # 通用查询仓储
    ├── 统计查询
    ├── 报表查询
    ├── 复杂SQL封装

【重构约束】
1. 【强制】backend/database/__init__.py 中必须导出 Database 类，
   确保现有代码 `from backend.database import Database` 不受影响
   
2. 【强制】所有现有公共方法签名保持不变：
   - add_calculation_history()
   - get_calculation_history()
   - query_calculations()
   - add_material()
   - get_materials()
   - ... 等等所有69个函数

3. 【强制】保留单例模式和线程安全特性
   - Database._instance 单例
   - threading.local 线程连接隔离
   - _retry_on_io_error 装饰器

4. 【推荐】Database 类采用组合模式，内部持有各仓储实例：
   self.history = HistoryRepository(self)
   self.material = MaterialRepository(self)
   外部既可以调用 db.add_calculation_history()（兼容），
   也可以调用 db.history.add()（新方式）

5. 【推荐】每个仓储类接收 Database 实例作为参数，共享连接

【输出要求】
1. 列出完整的文件清单和每个文件的职责
2. 给出 __init__.py 的完整代码（确保向后兼容）
3. 给出 base.py 的完整实现
4. 给出 schema.py 的表结构整理
5. 给出一个仓储类的完整示例（如 history_repo.py）
6. 说明迁移步骤和注意事项
7. 列出需要补充的数据库索引建议

【质量标准】
- 代码符合 PEP 8 规范
- 类型注解完整
- 文档字符串清晰
- 错误处理与原代码一致
- 日志记录完整
```

---

## 🔧 优化任务二：terminal_ 模块命名与架构重组

### 提示词
```
【角色】Python架构师，精通领域驱动设计和代码组织优化

【任务】重构 backend 目录下 15 个 terminal_ 前缀的模块，按业务领域重新组织命名

【问题背景】
项目从终端命令式架构迁移到Web架构，遗留了大量 terminal_ 开头的模块文件：
- terminal_cad_drawer.py (77KB) - CAD绘图相关
- terminal_calculation_engine.py (40KB) - 计算引擎
- terminal_cost_calculator.py (33KB) - 成本计算
- terminal_die_design.py (38KB) - 模具设计
- terminal_quality_control.py (45KB) - 质量控制
- terminal_strip_layout.py (30KB) - 料带排样
- terminal_material_knowledge.py (35KB) - 材料知识
- terminal_auxiliary_tools.py (28KB) - 辅助工具
- terminal_drawing_tools.py (23KB) - 绘图工具
- terminal_symbol_tools.py (27KB) - 符号工具
- terminal_text_block_tools.py (16KB) - 文字块工具
- terminal_layer_manager.py (15KB) - 图层管理
- terminal_style_manager.py (13KB) - 样式管理
- terminal_llm_adapter.py (17KB) - LLM适配
- terminal_toolbox_engine.py (16KB) - 工具箱引擎

这些模块命名不清晰，"terminal_"前缀已无意义，且模块边界模糊。

【重构目标】
1. 去除 terminal_ 前缀，按业务领域命名
2. 将功能相近的模块整合到子包中
3. 保持现有类和函数的可导入性（向后兼容）
4. 建立清晰的领域分层

【重组方案】
backend/
├── cad/                    # CAD绘图领域（原5个绘图相关模块整合）
│   ├── __init__.py
│   ├── drawer.py           # 核心绘图引擎（原 terminal_cad_drawer）
│   ├── drawing_tools.py    # 绘图工具集
│   ├── symbol_tools.py     # 符号库工具
│   ├── text_tools.py       # 文字标注工具
│   ├── layer_manager.py    # 图层管理
│   └── style_manager.py    # 样式管理
│
├── calculation/            # 计算领域
│   ├── __init__.py
│   ├── engine.py           # 主计算引擎
│   ├── unfold.py           # 展开计算
│   ├── stress.py           # 应力计算
│   └── springback.py       # 回弹计算
│
├── design/                 # 模具设计领域
│   ├── __init__.py
│   ├── die_design.py       # 模具设计核心
│   ├── strip_layout.py     # 料带排样
│   ├── mold_base.py        # 模架选型
│   └── progressive_die.py  # 级进模设计
│
├── quality/                # 质量控制领域
│   ├── __init__.py
│   └── control.py          # 质量控制与校验
│
├── cost/                   # 成本报价领域
│   ├── __init__.py
│   ├── calculator.py       # 成本计算
│   └── quotation.py        # 报价引擎
│
├── material/               # 材料领域
│   ├── __init__.py
│   └── knowledge.py        # 材料知识库
│
├── ai/                     # AI领域（与现有ai_*.py整合）
│   ├── __init__.py
│   ├── llm_adapter.py      # LLM适配器
│   ├── integration.py      # AI集成
│   ├── workbench.py        # AI工作台
│   └── cad_center.py       # AI CAD中心
│
└── tools/                  # 工具箱
    ├── __init__.py
    ├── auxiliary.py        # 辅助工具
    └── toolbox_engine.py   # 工具箱引擎

【重构约束】
1. 【强制】向后兼容：在每个新包的 __init__.py 中，
   必须重新导出原有类名，确保现有 import 不报错。
   示例：
   ```python
   # backend/cad/__init__.py
   from .drawer import TerminalCadDrawer as CadDrawer  # 新名称
   from .drawer import TerminalCadDrawer  # 旧名称兼容
   ```

2. 【强制】分阶段迁移：
   - 第一阶段：仅移动文件，调整import，不改逻辑
   - 第二阶段：重命名类（保留旧名别名）
   - 第三阶段：清理冗余和重复代码

3. 【推荐】每个子包不超过6个模块
4. 【推荐】模块间依赖单向，避免循环导入

【输出要求】
1. 完整的新目录结构
2. 每个包的 __init__.py 兼容层代码示例
3. 迁移步骤清单（按顺序，可逐步执行）
4. 识别可能的循环依赖并给出解决方案
5. 识别重复代码并给出合并建议
6. 更新后的 import 映射表（旧路径 -> 新路径）

【注意事项】
- 不修改任何业务逻辑代码
- 不改变任何函数签名
- 所有旧的 import 路径必须有兼容别名
- 提供迁移脚本或 sed 命令批量替换引用
```

---

## 🔧 优化任务三：性能优化 - 数据库与缓存

### 提示词
```
【角色】数据库性能优化专家，精通SQLite调优和Python缓存设计

【任务】对项目的数据库访问和计算缓存进行系统性性能优化

【现状分析】
1. 数据库：SQLite + WAL模式，已配置重试机制，但缺少索引优化
2. 缓存：core/calc_cache.py 有基础缓存，但覆盖范围有限
3. 计算：部分复杂计算（展开、应力分析）每次都重新计算
4. 查询：历史记录、材料查询等缺少分页和缓存

【优化目标】
1. 数据库查询性能提升 30%+
2. 常用计算结果缓存命中率 60%+
3. 大列表查询支持高效分页
4. 数据库文件定期自动维护

【具体优化点】

### 1. 数据库索引优化
为以下字段添加索引（需要先分析查询模式）：
- calculation_history: calc_type, created_at
- materials: name, category, material_type
- chat_history: session_id, created_at
- quotations: status, created_at, customer

### 2. 查询结果缓存
- 材料库查询结果缓存（内存LRU，TTL=5分钟）
- 常用计算参数组合缓存
- 字典表/枚举值全量缓存

### 3. 计算缓存增强
- 扩展 calc_cache.py，支持按计算类型分类缓存
- 增加缓存持久化（可选，跨会话复用）
- 缓存命中率统计

### 4. 分页查询优化
- 所有列表查询统一使用 LIMIT/OFFSET 分页
- 避免 SELECT * 只查需要的字段
- 总数查询使用 COUNT() 单独优化

### 5. 数据库定期维护
- 启动时检查数据库大小，超过阈值执行 VACUUM
- 定期清理过期历史数据（可配置保留天数）
- WAL 文件检查点自动执行

### 6. 批量操作优化
- 批量插入使用 executemany + 事务
- 批量更新优化
- 减少事务嵌套

【输出要求】
1. 完整的索引创建SQL语句（带 IF NOT EXISTS）
2. 增强版 calc_cache.py 设计与代码
3. 分页查询的通用封装类
4. 数据库维护任务的实现代码
5. 性能优化前后的对比测试方案
6. 缓存配置项设计（加入config_manager）

【约束条件】
- 不修改现有表结构（只加索引，不加字段）
- 缓存失效逻辑必须正确（数据变更时主动失效）
- 线程安全，不引入竞态条件
- 向后兼容，所有现有接口不变
```

---

## 🔧 优化任务四：前端资源与性能优化

### 提示词
```
【角色】前端性能优化专家，精通原生JS和CSS优化

【任务】优化 web/static 目录下的前端资源，提升加载速度和运行性能

【现状分析】
CSS资源（6个文件，~200KB）：
- tokens.css (7KB) - 设计令牌
- base.css (14KB) - 基础样式
- layout.css (23KB) - 布局
- components.css (56KB) - 组件
- pages.css (49KB) - 页面
- pages-extras.css (56KB) - 页面扩展

JS资源：
- 第三方库（5个文件，~720KB）：
  - alpine.min.js (44KB) - 框架
  - chart.min.js (205KB) - 图表
  - lucide.min.js (412KB) - ⚠️ 图标库最大
  - marked.min.js (35KB) - Markdown渲染
  - purify.min.js (21KB) - XSS防护
- 业务JS（25个页面 + 4个公共，~150KB）

【优化目标】
1. 首屏加载体积减少 40%+
2. 图标按需加载，lucide 从 412KB 降到 50KB 以内
3. CSS 合并压缩
4. JS 按需加载，非首屏页面延迟加载

【优化方案】

### 1. 图标库优化（收益最大）
- 扫描所有页面实际使用的 lucide 图标
- 生成自定义图标子集，只打包用到的 ~50 个图标
- 替换 lucide.min.js 为自定义子集

### 2. CSS 优化
- 合并为单个 production.css
- 使用 CSSNano 压缩去除空格、注释
- 提取关键CSS首屏内联
- 移除未使用的选择器（purgeCSS）

### 3. JS 优化
- 公共 JS 合并压缩
- 页面级 JS 改为动态导入（按需加载）
- Chart.js 改为仅图表页面加载
- Marked + DOMPurify 仅 AI 聊天页面加载

### 4. 构建流程
- 使用 esbuild 作为轻量构建工具
- 开发模式：源文件直接加载，便于调试
- 生产模式：自动打包压缩
- 添加 package.json 脚本命令

### 5. 缓存策略
- 静态资源添加版本号指纹
- PyWebView 本地加载可利用磁盘缓存

【输出要求】
1. 项目中实际使用的 lucide 图标清单（扫描所有HTML/JS）
2. 自定义图标子集的生成方案
3. esbuild 构建脚本（build.js）
4. package.json 配置（scripts 部分）
5. 修改后的 index.html 资源引用方式
6. JS 按需加载的实现代码示例
7. 优化前后体积对比预估

【约束条件】
- 不改变任何页面功能和样式
- 开发模式下保持源码可调试（不压缩）
- 生产构建自动化，不手动修改源文件
- 兼容 PyWebView 环境（无ES模块问题）
```

---

## 🔧 优化任务五：日志系统增强与轮转

### 提示词
```
【角色】Python运维专家，精通日志系统设计和故障排查

【任务】增强 core/logger.py，完善日志轮转、分级输出和问题追踪能力

【现状】
- 日志文件：core/logs/mold_studio.log
- 按天自动切分（.log.YYYY-MM-DD）
- 缺少自动清理，日志会无限累积
- 缺少日志大小限制
- 缺少结构化日志

【优化目标】
1. 日志自动轮转（按大小 + 按天双重触发）
2. 自动清理过期日志（默认保留30天）
3. 日志分级输出（ERROR单独文件）
4. 增加请求ID追踪（Web请求链路）
5. 性能日志埋点（慢查询、慢计算告警）

【优化方案】

### 1. 日志轮转配置
- 使用 TimedRotatingFileHandler + RotatingFileHandler 组合
- 单文件最大 10MB，超过自动切分
- 每天 0 点自动切分
- 保留最近 30 天 / 最多 100 个文件

### 2. 多文件输出
- mold_studio.log - 全量日志（INFO及以上）
- mold_studio.error.log - 仅ERROR及以上
- mold_studio.slow.log - 慢操作日志（超过1秒的操作）

### 3. 请求链路追踪
- 每个HTTP请求生成唯一 request_id
- 贯穿整个请求生命周期的日志都带上 request_id
- 便于排查单个请求的完整流程

### 4. 性能埋点装饰器
```python
def log_execution_time(threshold_ms=1000):
    """记录函数执行时间，超过阈值输出慢日志"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start = time.time()
            result = func(*args, **kwargs)
            elapsed = (time.time() - start) * 1000
            if elapsed > threshold_ms:
                slow_logger.warning(f"{func.__name__} 耗时 {elapsed:.0f}ms")
            return result
        return wrapper
    return decorator
```

### 5. 日志配置
- 通过 config.json 配置日志级别、保留天数、单文件大小
- 支持运行时动态调整日志级别

### 6. 日志格式增强
- 统一格式：时间 | 级别 | request_id | 模块 | 消息
- 异常自动记录完整堆栈
- 关键操作记录入参和结果摘要

【输出要求】
1. 完整的增强版 logger.py 代码
2. 日志配置项设计（加入 config_manager）
3. 请求 ID 中间件（Flask）实现
4. 性能埋点装饰器实现
5. 日志清理策略的实现
6. 日志查看和分析的常用命令/方法

【约束条件】
- 保持现有 logger 接口不变（info, warning, error, exception）
- 不影响性能（日志写入不能成为瓶颈）
- 线程安全
- 磁盘空间可控（不会无限增长）
```

---

## 🔧 优化任务六：安全加固

### 提示词
```
【角色】应用安全专家，精通Python Web安全和数据保护

【任务】对项目进行安全审计和加固，覆盖认证、数据、文件上传等方面

【安全检查清单】

### 1. 认证与授权（auth_manager.py + auth_decorator.py）
- 密码存储：是否使用 bcrypt/argon2 等安全哈希
- Token 管理：JWT 密钥强度、过期时间
- 权限校验：每个API端点是否都有权限检查
- 会话固定攻击防护
- 暴力破解防护（登录失败次数限制）

### 2. SQL注入防护
- 审查所有SQL语句，确保参数化查询
- sql_security.py 的覆盖范围
- 动态SQL拼接的地方是否安全
- LIKE 查询、IN 查询的参数化处理

### 3. 文件上传安全
- 文件类型校验（MIME + 文件头双重校验）
- 文件大小限制（已配置256MB，是否合理）
- 文件名随机化，防路径穿越
- 上传文件存储位置（是否在web可访问目录外）
- 病毒扫描（可选，企业级）

### 4. XSS防护
- 用户输入输出转义
- purify.min.js 前端防护是否覆盖所有渲染点
- 后端返回数据是否需要转义
- CSP 内容安全策略

### 5. CSRF防护
- API 是否需要 CSRF Token
- PyWebView 本地场景的特殊性

### 6. 敏感数据保护
- .secret_key 密钥管理
- 配置文件中是否有明文密码
- 数据库中敏感字段加密
- 日志中是否泄露敏感信息

### 7. CORS配置
- _fix_cors.py 补丁是否需要保留
- 是否限制了允许的Origin
- 凭证传递是否安全

### 8. 依赖安全
- requirements.txt 中依赖是否有已知漏洞
- 建议集成 pip-audit 定期检查

【输出要求】
1. 安全审计报告（按风险等级分类：高/中/低）
2. 每个风险点的修复方案和代码示例
3. 增强版文件上传校验函数
4. 密码哈希升级方案（如当前不是bcrypt）
5. 登录限流实现
6. CORS安全配置最佳实践
7. 依赖安全检查的集成方案

【约束条件】
- 不破坏现有认证流程
- 向后兼容已有用户数据（密码哈希升级要有过渡方案）
- 性能影响可忽略
```

---

## 🔧 优化任务七：测试体系建设

### 提示词
```
【角色】测试架构师，精通Python单元测试和测试策略设计

【任务】为项目设计完整的测试体系，补充测试用例，提升代码质量

【现状】
tests/ 目录只有4个测试文件：
- test_ai_integration.py - AI集成测试
- test_calculations.py - 计算功能测试
- test_llm_providers.py - LLM提供商测试
- test_terminal_cad_drawer.py - CAD绘图测试

测试覆盖率估计不足 20%，大量核心模块无测试。

【测试体系设计】

### 1. 测试分层
```
tests/
├── unit/                    # 单元测试（70%）
│   ├── core/               # 核心模块测试
│   │   ├── test_config_manager.py
│   │   ├── test_logger.py
│   │   ├── test_sql_security.py
│   │   └── test_calc_cache.py
│   ├── backend/            # 业务逻辑测试
│   │   ├── calculation/
│   │   ├── database/
│   │   ├── quotation/
│   │   └── ...
│   └── webapp/             # API层测试
│       └── test_response.py
│
├── integration/             # 集成测试（20%）
│   ├── test_calculation_flow.py
│   ├── test_quotation_workflow.py
│   └── test_drawing_export.py
│
├── e2e/                     # 端到端测试（10%，可选）
│   └── test_desktop_app.py
│
└── conftest.py             # pytest 配置和fixtures
```

### 2. 核心测试优先级（按重要性排序）
P0 - 必须有测试：
- 计算引擎：所有计算公式的正确性验证
- 数据库层：CRUD基本操作、事务、并发
- 报价系统：价格计算、公式解析
- CAD绘图：DXF生成正确性

P1 - 应该有测试：
- 配置管理
- 表达式解析器
- 导出功能（Excel/PDF/DXF）
- 材料库查询

P2 - 可选测试：
- AI集成（依赖外部API，用mock）
- UI交互
- 性能基准

### 3. 测试基础设施
- conftest.py：测试数据库fixture、临时目录fixture
- pytest 配置：覆盖率统计、测试报告
- Mock 外部依赖：AI API、文件系统、网络

### 4. 数据库测试策略
- 每个测试用例使用独立的内存数据库
- 测试数据fixture工厂
- 事务回滚保证测试隔离

### 5. 计算测试策略
- 边界值测试
- 典型值测试（已知正确结果）
- 异常输入测试
- 精度验证

【输出要求】
1. 完整的测试目录结构设计
2. conftest.py 基础配置代码
3. 3个核心模块的完整测试用例示例：
   - 计算引擎测试
   - 数据库CRUD测试
   - 表达式解析器测试
4. pytest 配置（pyproject.toml 更新）
5. 覆盖率目标和衡量方法
6. CI 集成测试命令
7. 测试数据设计原则

【约束条件】
- 测试必须可重复、确定性
- 不依赖外部网络和AI服务
- 测试执行时间：全量不超过5分钟
- 单元测试覆盖率目标：核心模块 80%，整体 60%
```

---

## 🔧 优化任务八：工程化与CI/CD

### 提示词
```
【角色】DevOps工程师，精通Python项目工程化和自动化

【任务】完善项目工程化配置，建立CI/CD流程

【具体任务】

### 1. 依赖管理统一
- 以 pyproject.toml 为唯一真相源
- 使用 pip-tools 管理依赖锁定
- 区分生产依赖和开发依赖
- requirements.txt 改为生成产物

### 2. 代码质量工具链
- ruff：代码规范检查
- black：代码格式化
- mypy：类型检查（可选，渐进式）
- bandit：安全扫描
- pip-audit：依赖漏洞扫描

### 3. pre-commit 钩子
- 提交前自动格式化
- 代码规范检查
- 大型文件检测
- 密钥泄露检测

### 4. CI/CD 工作流（GitHub Actions 示例）
```
.github/workflows/
├── ci.yml              # 代码检查 + 测试
├── build.yml           # 打包构建
└── release.yml         # 发布Release
```

CI 流程：
1. 代码检出
2. Python环境搭建
3. 依赖安装
4. 代码格式检查（black --check）
5. 代码规范检查（ruff）
6. 安全扫描（bandit）
7. 单元测试 + 覆盖率
8. 构建产物上传

### 5. 版本管理
- 语义化版本号（SemVer）
- version.json 自动更新
- Git Tag 与版本对应
- CHANGELOG.md 自动生成

### 6. 打包发布
- PyInstaller 打包配置
- Windows 单文件/目录模式
- 打包体积优化
- 数字签名（可选）

### 7. 开发环境标准化
- 一键启动脚本
- 开发环境检查脚本
- 常见问题排查文档

【输出要求】
1. 更新后的 pyproject.toml（完整工具配置）
2. .pre-commit-config.yaml 配置
3. GitHub Actions CI 工作流 yml 文件
4. pip-tools 使用说明和依赖锁定流程
5. PyInstaller 打包优化配置
6. 版本发布流程文档
7. Makefile / 脚本 常用命令封装

【约束条件】
- 不改变现有代码结构
- 本地开发体验不受影响
- CI 执行时间控制在 10 分钟内
- 兼容 Windows 开发环境
```

---

## 🔧 优化任务九：API文档自动生成

### 提示词
```
【角色】API设计专家，精通RESTful API设计和文档生成

【任务】为项目的 131 个 API 端点添加自动生成的 OpenAPI/Swagger 文档

【现状】
- 11个 Flask 蓝图，131个 API 端点
- 没有统一的 API 文档
- 前端开发者需要看代码才能知道接口格式

【技术选型】
推荐使用 flask-smorest + marshmallow
- 自动生成 OpenAPI 3.0 文档
- 请求参数校验
- 响应序列化
- Swagger UI 在线浏览

【实施方案】

### 1. 基础配置
- 安装 flask-smorest
- 配置 API 文档路由（/api/docs）
- 配置文档标题、版本、描述

### 2. Schema 定义
为每个模块定义请求和响应 Schema：
```python
from marshmallow import Schema, fields

class CalculationRequestSchema(Schema):
    calc_type = fields.String(required=True, description="计算类型")
    params = fields.Dict(required=True, description="计算参数")

class CalculationResponseSchema(Schema):
    success = fields.Boolean()
    result = fields.Dict()
    message = fields.String()
```

### 3. 蓝图改造
将普通 Flask 蓝图改为 MethodView + Blueprint：
- 每个资源用类视图
- 用 doc() 装饰器添加文档说明
- 用 arguments() 校验请求参数
- 用 response() 序列化响应

### 4. 分模块文档组织
- 按业务领域分组（计算、CAD、材料、报价...）
- 每个分组有概述和标签
- 通用错误响应统一描述

### 5. 渐进式迁移策略
第一阶段：
- 只加文档装饰器，不改逻辑
- 核心模块优先（计算、材料、报价）
- 文档从代码注释生成

第二阶段：
- 增加参数校验
- 增加响应序列化
- 错误码标准化

【输出要求】
1. flask-smorest 集成的完整配置代码
2. 3个典型API的文档化示例（计算、材料、报价）
3. 通用响应 Schema 定义（成功、失败、分页）
4. Swagger UI 的访问和使用说明
5. 渐进式迁移的步骤和优先级排序
6. API 设计规范文档（命名、错误码、分页等约定）

【约束条件】
- 所有现有 API 接口不变（URL、请求格式、响应格式）
- 渐进式添加，不一次性改完
- 不影响现有功能
- 文档只在开发模式显示，生产模式可关闭
```

---

## 🔧 优化任务十：数据库迁移机制

### 提示词
```
【角色】数据库架构师，精通数据库版本管理和迁移方案

【任务】为 SQLite 数据库设计轻量级迁移机制，支持 Schema 版本演进

【现状】
- SCHEMA_VERSION = 1（常量定义了但没实际用）
- 没有迁移表
- 表结构变更只能手动处理
- 升级时可能数据丢失

【设计目标】
1. 自动检测数据库版本并执行对应迁移
2. 迁移失败自动回滚
3. 迁移记录可追溯
4. 支持向前兼容（新版本代码可读取旧版本数据）

【迁移机制设计】

### 1. 迁移元数据表
```sql
CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    checksum TEXT
);
```

### 2. 迁移脚本组织
```
backend/database/migrations/
├── __init__.py
├── base.py              # 迁移基类
├── v001_initial.py      # 初始版本（当前Schema）
├── v002_add_indexes.py  # 版本2：添加索引
├── v003_add_user_table.py
└── ...
```

### 3. 每个迁移脚本结构
```python
class Migration:
    version = 2
    name = "add_calculation_indexes"
    
    def up(self, conn):
        """升级"""
        conn.execute("CREATE INDEX IF NOT EXISTS idx_history_type ON calculation_history(calc_type)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_history_time ON calculation_history(created_at)")
    
    def down(self, conn):
        """降级（可选）"""
        conn.execute("DROP INDEX IF EXISTS idx_history_type")
        conn.execute("DROP INDEX IF EXISTS idx_history_time")
```

### 4. 迁移执行器
- 启动时自动检查当前版本
- 顺序执行未应用的迁移
- 每个迁移在事务中执行
- 失败自动回滚并记录日志
- 支持 dry-run 模式

### 5. 迁移规则
- 只加不减（优先新增字段和表，不删除）
- 新增字段必须有默认值
- 数据迁移与 Schema 迁移分离
- 大表变更要有性能考虑

### 6. 首次迁移
- 新安装：直接创建最新版本 Schema
- 已存在：检测版本号，从当前版本开始迁移
- 无版本号的旧库：标记为 version 1

【输出要求】
1. 完整的迁移框架代码（base.py + 执行器）
2. schema_migrations 表设计
3. 2个示例迁移脚本（v001初始、v002加索引）
4. 与现有 Database 类的集成方式
5. 迁移命令行工具（如 python -m backend.database.migrate）
6. 迁移失败的回滚和恢复方案
7. 迁移测试方法

【约束条件】
- 不破坏现有数据
- 启动时自动迁移，用户无感知
- 迁移过程可中断、可重试
- 支持 SQLite 的特性（ALTER TABLE 限制）
```

---

## 📌 通用优化规范（所有任务通用）

### 代码规范
```
【Python代码规范】
1. 遵循 PEP 8，行宽 120 字符
2. 所有公共函数必须有类型注解
3. 所有公共类和函数必须有文档字符串（Google风格）
4. 异常处理：捕获具体异常类型，不裸 except
5. 日志：关键操作INFO，异常ERROR带堆栈，调试用DEBUG
6. 命名：
   - 类名：大驼峰 PascalCase
   - 函数/变量：蛇形 snake_case
   - 常量：全大写 UPPER_SNAKE_CASE
   - 私有：_ 前缀

【SQL规范】
1. 所有查询使用参数化，禁止字符串拼接
2. 关键字大写，表名字段名小写
3. 复杂查询必须加注释说明
4. 避免 SELECT *，明确字段列表

【安全规范】
1. 用户输入必须校验
2. 敏感信息不记入日志
3. 文件操作必须校验路径
4. 外部命令必须参数化，禁止拼接
```

### 重构原则
```
【重构三大纪律】
1. 接口不变：外部调用方式保持兼容
2. 分步实施：每一步都可独立运行和测试
3. 测试护航：改动前先补测试，改动后验证通过

【重构八注意】
1. 不边重构边改功能
2. 不一次性重构太多
3. 每次重构后跑测试
4. 保留旧接口作为别名过渡
5. 迁移脚本单独提交
6. 大重构前先备份数据
7. 复杂重构写设计文档
8. 性能敏感处先基准测试
```

---

## 🎯 优化实施路线图（推荐顺序）

### 第一阶段：基础夯实（1-2周）
1. ✅ 任务七：测试体系建设 - 补核心测试，为后续重构护航
2. ✅ 任务八：工程化配置 - pre-commit + 代码检查工具
3. ✅ 任务五：日志增强 - 完善日志便于排查问题

### 第二阶段：架构优化（2-3周）
4. ✅ 任务一：数据库模块拆分 - 最大的技术债务
5. ✅ 任务十：数据库迁移机制 - 为后续Schema演进铺路
6. ✅ 任务二：terminal模块重组 - 命名和目录优化

### 第三阶段：性能提升（1-2周）
7. ✅ 任务三：数据库性能优化 - 索引 + 缓存
8. ✅ 任务四：前端资源优化 - 加载速度提升

### 第四阶段：安全与质量（1周）
9. ✅ 任务六：安全加固 - 审计 + 修复
10. ✅ 任务九：API文档 - 提升开发体验

### 第五阶段：持续优化（持续）
- 测试覆盖率持续提升
- 性能监控与优化
- 用户反馈驱动的功能优化

---

## 📝 使用说明

### 如何使用本提示词体系
1. **选择对应任务**：根据当前优化目标，找到对应的提示词模块
2. **复制完整提示词**：将整个【】包裹的内容复制给AI
3. **补充项目代码**：将相关的源代码文件也提供给AI参考
4. **审查输出**：检查AI生成的代码是否符合约束条件
5. **测试验证**：修改后运行测试确保功能正常

### 注意事项
- 所有优化任务都假设你有完整的项目源代码
- 重构类任务建议先在 Git 新分支进行
- 数据库相关改动务必备份数据
- 大改动建议分多次小提交，便于回滚
- 每个优化完成后更新本文档记录

---

> 本文档随项目迭代持续更新，优化完成后请及时标记对应任务为已完成状态
