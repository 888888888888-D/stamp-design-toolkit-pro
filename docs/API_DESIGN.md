# 模具冲压设计辅助工具 API 设计规范

> 本文档规定本项目所有 RESTful API 接口的设计约定，涵盖命名、请求/响应格式、错误码、分页、认证等。
> 新增接口必须遵循本规范；已有接口按"渐进式迁移"原则逐步对齐。

---

## 1. 总则

### 1.1 设计原则

1. **RESTful 优先**：资源用名词、动作用 HTTP 方法。
2. **统一响应格式**：所有接口返回 `{success, data, error, meta?}`。
3. **错误不暴露内部细节**：异常堆栈、SQL、文件路径仅写日志，不返回客户端。
4. **零信任认证**：所有非公开接口必须校验 `Authorization: Bearer <token>`。
5. **路径用 kebab-case，字段用 snake_case**：与 Flask 蓝图惯例一致。
6. **API 文档自动生成**：通过 `@api_doc` 装饰器在代码中声明元数据，访问 `/api/docs` 查看 Swagger UI。

### 1.2 版本策略

- 当前版本：**v1**（不加 URL 前缀，所有 API 路径以 `/api/<module>/...` 开头）
- 引入不兼容变更时，新增 `/api/v2/<module>/...` 路径，旧路径保留至少 1 个版本周期
- Schema 演进使用 [数据库迁移机制](#)（任务十）管理

---

## 2. URL 命名规范

### 2.1 基本规则

| 规则 | 示例 |
|------|------|
| 资源用复数名词 | `/api/materials`、`/api/drawings` |
| 路径用 kebab-case | `/api/calc/validate-value`、`/api/material/spring-table` |
| ID 用路径参数 | `/api/material/<int:material_id>` |
| 子资源嵌套表达 | `/api/quotation/<int:qid>/submit` |
| 动作用动词子路径 | `POST /api/quotation/<int:qid>/approve` |

> **历史兼容说明**：本项目早期部分模块使用单数名词（`/api/material`、`/api/quotation`），保持不变以避免破坏前端。新增模块应使用复数。

### 2.2 HTTP 方法语义

| 方法 | 语义 | 幂等 | 示例 |
|------|------|------|------|
| `GET` | 查询资源，无副作用 | 是 | `GET /api/material?type=steel` |
| `POST` | 创建资源或执行动作 | 否 | `POST /api/quotation`（创建）、`POST /api/calc/calculate`（动作） |
| `PUT` | 全量更新资源 | 是 | `PUT /api/material/<id>` |
| `DELETE` | 删除资源 | 是 | `DELETE /api/material/<id>` |

### 2.3 路径参数类型

Flask 路由变量类型注解：

| 类型 | 用途 | 示例 |
|------|------|------|
| `<int:material_id>` | 整数 ID | `/api/material/<int:material_id>` |
| `<int:qid>` | 整数 ID（短名） | `/api/quotation/<int:qid>/submit` |
| `<name>` | 字符串（默认） | `/pages/<name>` |

---

## 3. 请求格式

### 3.1 Content-Type

- **JSON 请求**：`Content-Type: application/json`
- **文件上传**：`Content-Type: multipart/form-data`，文件字段名固定为 `file`
- **查询参数**：`GET` 请求通过 URL query string 传递，如 `?limit=50&status=draft`

### 3.2 分页参数

通用分页查询参数：

| 参数 | 类型 | 默认 | 说明 |
|------|------|------|------|
| `limit` | integer | 50 | 返回数量上限（最大 200） |
| `offset` | integer | 0 | 跳过前 N 条（可选） |
| `status` | string | "" | 状态筛选（可选，视模块而定） |
| `category` | string | "" | 分类筛选（可选，视模块而定） |

**示例**：`GET /api/quotation?limit=20&offset=40&status=draft`

### 3.3 时间格式

- 输入：ISO 8601 字符串 `2026-07-21T10:30:00` 或 `2026-07-21`
- 输出：ISO 8601 字符串带时区 `2026-07-21T10:30:00+08:00`

---

## 4. 响应格式

### 4.1 统一响应结构

所有接口必须返回如下结构的 JSON：

```json
{
  "success": true,
  "data": <业务数据>,
  "error": null,
  "meta": {}
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `success` | boolean | 是 | 操作是否成功 |
| `data` | any | 是 | 业务数据（成功时）或 `null`（失败时） |
| `error` | string \| null | 是 | 错误描述（失败时）或 `null`（成功时） |
| `meta` | object | 否 | 元数据（分页信息、总数等） |

### 4.2 成功响应

```json
{
  "success": true,
  "data": {"id": 42, "name": "SPCC"},
  "error": null
}
```

列表响应（带分页）：

```json
{
  "success": true,
  "data": [{"id": 1}, {"id": 2}],
  "error": null,
  "meta": {
    "total": 156,
    "limit": 50,
    "offset": 0
  }
}
```

> **当前实现**：列表接口暂未返回 `meta`，前端按 `data.length` 处理。后续可按需添加。

### 4.3 失败响应

```json
{
  "success": false,
  "data": null,
  "error": "材料不存在"
}
```

---

## 5. 错误码规范

### 5.1 HTTP 状态码使用

| 状态码 | 含义 | 使用场景 |
|--------|------|---------|
| `200 OK` | 成功 | 所有成功响应（含创建/更新/删除） |
| `400 Bad Request` | 客户端请求错误 | 参数缺失、格式错误、校验失败 |
| `401 Unauthorized` | 未认证 | token 缺失或失效 |
| `403 Forbidden` | 无权限 | 角色权限不足 |
| `404 Not Found` | 资源不存在 | 查询的 ID 不存在 |
| `405 Method Not Allowed` | 方法不允许 | 用错 HTTP 方法 |
| `413 Payload Too Large` | 请求体过大 | 上传文件超过 100 MB |
| `500 Internal Server Error` | 服务器错误 | 异常堆栈、数据库错误、第三方服务故障 |

### 5.2 业务错误码

当前实现使用字符串错误描述（如 `"材料不存在"`），不使用数字业务错误码。

**未来扩展**：如需机器可读的错误分类，可在 `error` 字段扩展为对象：

```json
{
  "success": false,
  "data": null,
  "error": {"code": "MATERIAL_NOT_FOUND", "message": "材料不存在"}
}
```

> 该扩展不向后兼容，需在 v2 引入。

### 5.3 全局错误处理器

`webapp/__init__.py` 的 `_register_error_handlers` 统一捕获：

- `400` → 透传 BadRequest 的 description（参数错误描述）
- `404` → `"资源不存在"`
- `405` → `"方法不允许"`
- `413` → `"上传文件过大"`
- `500` / 未捕获异常 → 仅写日志，返回通用 `"服务器内部错误，请联系管理员"`（不暴露内部细节）

---

## 6. 认证与授权

### 6.1 认证机制

- **登录**：`POST /api/auth/login` 返回 `token`（`secrets.token_urlsafe(32)`，有效期 8 小时）
- **携带方式**：请求头 `Authorization: Bearer <token>`
- **登出**：`POST /api/auth/logout`，服务端删除 token session
- **失败锁定**：连续 5 次失败后锁定 5 分钟

### 6.2 角色与权限（RBAC）

| 角色 | 权限 |
|------|------|
| `admin` | view / edit / delete / review / manage_users / manage_system |
| `manager` | view / edit / review / manage_projects |
| `engineer` | view / edit / calculate |
| `user` | view / calculate |

### 6.3 安全约束

- 密码哈希：PBKDF2-HMAC-SHA256，100000 次迭代 + 随机 salt
- 密码强度：至少 8 位，含大小写字母与数字
- CORS：仅允许本机来源（127.0.0.1 / localhost / PyWebView null origin）
- Token 不存 Cookie，所有状态变更请求需主动携带 Authorization 头（防 CSRF）

---

## 7. 文件上传与下载

### 7.1 上传

- **请求**：`POST /api/<module>/upload`，`multipart/form-data`，字段名 `file`
- **校验链**：
  1. 扩展名白名单（`dwg/dxf/step/iges/pdf/png/jpg/jpeg/bmp/tif/tiff/zip`）
  2. 文件名清洗（去除路径分隔符、控制字符、Windows 保留字符）
  3. 大小限制（100 MB，保存前后双重校验）
  4. UUID 前缀防文件名冲突
- **存储路径**：`%APPDATA%/StampDesignToolkit/uploads/`（仅临时保存，处理后删除）

### 7.2 下载

- **请求**：`GET /api/<module>/<id>/download`
- **响应**：`send_file(as_attachment=True)`，浏览器触发下载
- **路径穿越防护**：`file_path` 必须位于 `drawings_dir` 内（`ensure_within_dir`）

### 7.3 导出

- 服务端在 `%APPDATA%/StampDesignToolkit/exports/` 下生成安全路径
- 忽略客户端传入的 `file_path`，返回实际保存路径供前端下载

---

## 8. API 文档自动生成

### 8.1 启用条件

API 文档默认在以下场景启用：

| 场景 | 启用 |
|------|------|
| 开发环境（`sys.frozen` 不存在） | ✅ 默认启用 |
| PyInstaller 打包环境 | ❌ 默认关闭 |
| `API_DOC_ENABLED=1` 环境变量 | ✅ 强制启用 |
| `API_DOC_ENABLED=0` 环境变量 | ❌ 强制关闭 |
| Flask config `API_DOC_ENABLED=True` | ✅ 覆盖默认 |

### 8.2 访问入口

| 路径 | 说明 |
|------|------|
| `/api/docs` | Swagger UI 交互式文档（CDN 引入） |
| `/api/openapi.json` | 原始 OpenAPI 3.0 规范 JSON |

### 8.3 装饰器使用

```python
from webapp.api_doc import api_doc

@bp.route("/<int:material_id>", methods=["GET"])
@api_doc(
    summary="获取材料详情",
    description="按 ID 获取单个材料的完整信息。",
    tags=["材料"],
    params={
        "material_id": {
            "in": "path", "type": "integer", "required": True,
            "description": "材料 ID",
        },
    },
    responses={
        "200": {"description": "材料详情"},
        "404": {"description": "材料不存在"},
    },
)
def get_one(material_id: int):
    ...
```

### 8.4 装饰器优先级

1. `@api_doc` 显式声明的 `summary` / `description` / `tags` / `params` / `responses` 优先
2. 未装饰的函数自动从 `func.__doc__` 提取首行作为 `summary`
3. 未装饰且无 docstring 的函数仅展示路径与方法（无 summary）

### 8.5 Tags 分组约定

按业务领域分组，使用中文 tag（提升 Swagger UI 可读性）：

| 蓝图 | Tag |
|------|-----|
| `calc` | 计算 |
| `material` | 材料 |
| `quotation` | 报价 |
| `project` | 项目 |
| `drawing` | 图纸 |
| `ai` | AI |
| `cad` | CAD |
| `system` | 系统 |
| `statistics` | 统计 |
| `history` | 历史 |

---

## 9. 日志与可观测性

### 9.1 日志规范

- **正常请求**：不记录（避免日志噪音）
- **异常请求**：`logger.exception("<操作>失败")` 自动包含堆栈
- **安全事件**：登录失败、CORS 拒绝、路径穿越尝试等记录 `logger.warning`
- **敏感数据脱敏**：日志中禁止输出 password / token / api_key

### 9.2 安全响应头

由 `webapp/cors.py` 的 `install_cors` 统一注入：

| Header | 值 |
|--------|-----|
| `X-Content-Type-Options` | `nosniff` |
| `X-Frame-Options` | `DENY` |
| `Referrer-Policy` | `no-referrer` |
| `Access-Control-Allow-Origin` | 仅本机 origin |

---

## 10. 渐进式迁移策略

### 10.1 阶段划分

| 阶段 | 内容 | 状态 |
|------|------|------|
| 阶段 1 | 装饰器框架 + 核心 3 模块装饰 | ✅ 完成 |
| 阶段 2 | 剩余 8 模块装饰（基础 summary + tags） | ⏳ 进行中（已自动 fallback） |
| 阶段 3 | 补充 params / responses 详细声明 | 🔜 待启动 |
| 阶段 4 | 引入 marshmallow 严格 Schema 校验 | ⏸️ 暂不引入（保持轻量） |

### 10.2 装饰优先级

按使用频率排序：

1. **高优先级**（核心业务）：calc / material / quotation（已完成）
2. **中优先级**（高频辅助）：drawing / ai / project
3. **低优先级**（管理类）：system / statistics / history / cad / nav / pages

### 10.3 兼容性约束

- 现有 API 的 URL、请求格式、响应格式**不变**
- 装饰器仅附加元数据，不改变路由行为
- 未装饰的端点继续正常工作，仅在 Swagger UI 中显示空白 summary

---

## 附录 A：通用响应 Schema

### A.1 SuccessResponse

```json
{
  "type": "object",
  "properties": {
    "success": {"type": "boolean", "example": true},
    "data": {"description": "业务数据（结构因接口而异）"},
    "error": {"type": "string", "nullable": true, "example": null}
  },
  "required": ["success", "data", "error"]
}
```

### A.2 ErrorResponse

```json
{
  "type": "object",
  "properties": {
    "success": {"type": "boolean", "example": false},
    "data": {"nullable": true, "example": null},
    "error": {"type": "string", "example": "请求参数错误"}
  },
  "required": ["success", "data", "error"]
}
```

## 附录 B：模块与蓝图映射

| 蓝图 | URL 前缀 | 业务域 | 主要资源 |
|------|---------|--------|---------|
| `calc` | `/api/calc` | 冲压计算 | 计算类型/历史/展开/回弹 |
| `material` | `/api/material` | 材料库 | 材料 CRUD/导入导出/弹簧表 |
| `quotation` | `/api/quotation` | 报价管理 | 报价单 CRUD/审核/模板 |
| `project` | `/api/project` | 项目管理 | 项目 CRUD/进度/成员 |
| `drawing` | `/api/drawing` | 图纸管理 | 图纸 CRUD/版本/分类 |
| `ai` | `/api/ai` | AI 助手 | 对话/会话/提示词 |
| `system` | `/api/system` | 系统管理 | 备份/导出/通知 |
| `statistics` | `/api/statistics` | 数据统计 | KPI/报表 |
| `history` | `/api/history` | 历史记录 | 计算历史 |
| `cad` | `/api/cad` | CAD 工具 | 自动绘图/3D 验证 |
| `nav` | `/api` | 导航 | 菜单结构 |

## 附录 C：参考文档

- [OpenAPI 3.0 规范](https://spec.openapis.org/oas/v3.0.3)
- [Swagger UI 文档](https://swagger.io/tools/swagger-ui/)
- [RESTful API 设计指南](https://restfulapi.net/)
- 项目内：[项目优化AI提示词完整体系.md](prompts/项目优化AI提示词完整体系.md) 任务九
