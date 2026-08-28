"""v001 初始迁移：创建全部业务表（与原 SchemaMixin._SCHEMA_SQL 完全一致）。

设计说明：
    - 这是项目的"零点迁移"，对应原 ``PRAGMA user_version = 1``
    - 对于新安装的应用：执行此迁移即可获得完整 Schema
    - 对于已存在的旧库：通过 ``schema_migrations`` 表的 "version=1 已应用"
      状态跳过此迁移，保留原有数据

迁移规则（红线）：
    - 只使用 ``CREATE TABLE IF NOT EXISTS``，避免覆盖已有表
    - 不修改字段定义（如需变更字段，新建 v00x 迁移）
    - 不创建索引（索引单独由 v002 迁移管理，便于回滚）
"""

from __future__ import annotations

import sqlite3

from backend.database.migrations.base import Migration


# 初始 Schema SQL（与 schema.py 的 _SCHEMA_SQL 保持一致）
_INITIAL_SCHEMA_SQL = """
    CREATE TABLE IF NOT EXISTS calculation_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        calc_type TEXT NOT NULL,
        input_params TEXT NOT NULL,
        results TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS materials (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        density REAL,
        shear_strength REAL,
        elastic_modulus REAL,
        yield_strength REAL,
        k_factor REAL DEFAULT 0.33,
        hardening_n REAL,
        strength_coeff_k REAL,
        category TEXT DEFAULT '通用'
    );

    CREATE TABLE IF NOT EXISTS springs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        wire_dia REAL,
        outer_dia REAL,
        free_len REAL,
        stiffness REAL,
        max_load REAL,
        description TEXT
    );

    CREATE TABLE IF NOT EXISTS chat_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS chat_sessions (
        id TEXT PRIMARY KEY,
        title TEXT DEFAULT '新对话',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER DEFAULT 1,
        title TEXT NOT NULL,
        message TEXT NOT NULL,
        level TEXT DEFAULT 'info',
        is_read INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT DEFAULT 'user',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT,
        customer TEXT,
        status TEXT DEFAULT 'active',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS quotations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        quotation_no TEXT UNIQUE NOT NULL,
        customer_name TEXT,
        project_name TEXT,
        status TEXT DEFAULT 'DRAFT',
        data TEXT NOT NULL,
        reviewer TEXT,
        review_comment TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS quotation_customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        contact TEXT,
        phone TEXT,
        email TEXT,
        address TEXT,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS quotation_suppliers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        contact TEXT,
        phone TEXT,
        email TEXT,
        address TEXT,
        material_types TEXT,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS material_prices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        material_name TEXT NOT NULL,
        supplier_id INTEGER,
        unit_price REAL NOT NULL,
        unit TEXT DEFAULT 'kg',
        price_date TEXT,
        is_current INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (supplier_id) REFERENCES quotation_suppliers(id)
    );

    CREATE TABLE IF NOT EXISTS processing_fees (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        process_type TEXT NOT NULL,
        complexity TEXT DEFAULT 'medium',
        unit_price REAL NOT NULL,
        unit TEXT DEFAULT 'hour',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS quotation_templates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        description TEXT,
        columns_config TEXT,
        formulas TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    -- ==================== 端子模块专属表 ====================
    CREATE TABLE IF NOT EXISTS terminal_category (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category_name TEXT NOT NULL,
        category_code TEXT NOT NULL,
        parent_id INTEGER DEFAULT 0,
        description TEXT,
        applications TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS terminal_type_lib (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category_id INTEGER NOT NULL,
        terminal_name TEXT NOT NULL,
        model_spec TEXT,
        structure_desc TEXT,
        core_params TEXT,
        typical_app TEXT,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (category_id) REFERENCES terminal_category(id)
    );

    CREATE TABLE IF NOT EXISTS terminal_material (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        material_code TEXT UNIQUE NOT NULL,
        material_name TEXT NOT NULL,
        density REAL,
        shear_strength REAL,
        elastic_modulus REAL,
        yield_strength REAL,
        tensile_strength REAL,
        k_factor REAL DEFAULT 0.35,
        springback_coefficient REAL DEFAULT 1.0,
        hardness TEXT,
        conductivity REAL,
        elongation REAL,
        category TEXT DEFAULT '铜合金',
        price_per_kg REAL,
        applications TEXT,
        feature TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS electroplating_process (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        process_name TEXT NOT NULL,
        plating_material TEXT,
        typical_thickness TEXT,
        contact_resistance TEXT,
        temperature_range TEXT,
        corrosion_resistance TEXT,
        solderability TEXT,
        cost_per_sqm_um REAL,
        applications TEXT,
        standard TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS terminal_defect_lib (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        defect_name TEXT NOT NULL,
        category TEXT NOT NULL,
        phenomenon TEXT,
        causes TEXT,
        die_solution TEXT,
        process_solution TEXT,
        drawing_solution TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS terminal_calc_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        terminal_type TEXT NOT NULL,
        calc_type TEXT NOT NULL,
        input_params TEXT NOT NULL,
        results TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    -- ==================== 端子工具箱 v2.0 新增表 ====================
    CREATE TABLE IF NOT EXISTS terminal_line_style (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,
        type_name TEXT NOT NULL,
        line_width REAL DEFAULT 0.25,
        color_index INTEGER DEFAULT 7,
        linetype TEXT DEFAULT 'CONTINUOUS',
        target_layer TEXT NOT NULL,
        terminal_type TEXT DEFAULT '通用',
        description TEXT,
        is_default INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS cad_block_lib (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,
        block_name TEXT NOT NULL,
        description TEXT,
        preview_image TEXT,
        param_def TEXT,
        attributes TEXT,
        file_path TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS cad_tool_config (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        config_key TEXT UNIQUE NOT NULL,
        config_value TEXT NOT NULL,
        config_type TEXT DEFAULT 'json',
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS cad_symbol_lib (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        symbol_name TEXT NOT NULL,
        category TEXT NOT NULL,
        params TEXT,
        standard_code TEXT,
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS cad_tool_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        operation_type TEXT NOT NULL,
        params TEXT,
        result TEXT,
        user_name TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS skill_library (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        skill_name TEXT NOT NULL,
        category TEXT NOT NULL,
        description TEXT,
        file_path TEXT,
        version TEXT DEFAULT '1.0',
        is_enabled INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS mcp_service_config (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        service_name TEXT NOT NULL,
        service_type TEXT NOT NULL,
        launch_params TEXT,
        status TEXT DEFAULT 'stopped',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS design_session (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_name TEXT,
        context_data TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS backups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        backup_path TEXT NOT NULL,
        file_size INTEGER DEFAULT 0,
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS operation_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        action TEXT NOT NULL,
        detail TEXT,
        operator TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS system_params (
        key TEXT PRIMARY KEY,
        value TEXT,
        description TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
"""


class InitialSchema(Migration):
    """v001：创建全部业务表（33 张表）

    包含：计算历史、材料、弹簧、聊天、用户、项目、报价、端子模块、
    CAD 工具箱、备份、操作日志等。

    这是项目的"零点迁移"——所有后续迁移都基于此 Schema。
    """

    version = 1
    name = "initial_schema"
    description = "创建全部业务表（33 张）"

    def up(self, conn: sqlite3.Connection) -> None:
        conn.executescript(_INITIAL_SCHEMA_SQL)

    def down(self, conn: sqlite3.Connection) -> None:
        """降级 v001：删除所有业务表（仅用于全新环境回滚）

        警告：会删除所有数据。生产环境不应执行此降级。
        """
        # 按外键依赖反序删除
        tables = [
            "system_params", "operation_logs", "backups",
            "design_session", "mcp_service_config", "skill_library",
            "cad_tool_history", "cad_symbol_lib", "cad_tool_config",
            "cad_block_lib", "terminal_line_style",
            "terminal_calc_history", "terminal_defect_lib",
            "electroplating_process", "terminal_material",
            "terminal_type_lib", "terminal_category",
            "quotation_templates", "processing_fees", "material_prices",
            "quotation_suppliers", "quotation_customers",
            "quotations", "projects", "users", "notifications",
            "chat_sessions", "chat_messages",
            "springs", "materials", "calculation_history",
        ]
        for table in tables:
            conn.execute(f"DROP TABLE IF EXISTS {table}")
