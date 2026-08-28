"""
SchemaMixin：表结构定义、索引、迁移、数据库初始化入口。

将原 database.py 的 init_database / _init_database_once / _create_indexes /
_migrate_schema / _migrate_v1 集中到此 mixin，避免与 CRUD 混杂。
"""

from __future__ import annotations

import sqlite3
import time
import logging

from .base import (
    SCHEMA_VERSION,
    _MAX_INIT_RETRIES,
    _INIT_RETRY_DELAY,
    logger,
)


class SchemaMixin:
    """数据库表结构与初始化（不持有任何实例状态）。"""

    def init_database(self):
        """初始化数据库（带整体重试，缓解偶发 disk I/O error）。"""
        last_err = None
        for attempt in range(1, _MAX_INIT_RETRIES + 1):
            try:
                self._init_database_once()
                return
            except sqlite3.OperationalError as e:
                last_err = e
                logger.warning(
                    f"数据库初始化失败（第 {attempt}/{_MAX_INIT_RETRIES} 次，将重试）: {e}"
                )
                # 丢弃可能处于损坏状态的连接，下次重试时重建
                self.close()
                if attempt < _MAX_INIT_RETRIES:
                    time.sleep(_INIT_RETRY_DELAY * attempt)
        logger.error(f"数据库初始化最终失败: {last_err}")

    def _init_database_once(self):
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.executescript(_SCHEMA_SQL)
        conn.commit()
        # 新增(P0-1): 创建数据库索引，消除全表扫描
        self._create_indexes(cursor)
        conn.commit()
        # 新增(P1-29): schema版本迁移机制（基于 PRAGMA user_version 的轻量迁移）
        self._migrate_schema(cursor)
        conn.commit()
        # 新增(任务十): 接入新版迁移框架（schema_migrations 表 + 版本化脚本）
        # - 对全新数据库：v1 已通过 _SCHEMA_SQL 创建，bootstrap 标记 v1 占位，
        #   后续 v2/v3... 由 runner 应用
        # - 对旧库（user_version>=1）：bootstrap 自动补登 v1 占位，runner 应用后续迁移
        # - 失败不抛错（不影响应用启动），仅记录日志；可后续通过命令行手动修复
        self._run_schema_migrations(conn)
        # 新增(任务三): 启动时数据库维护（WAL checkpoint + 大小检查）
        # 轻量操作（< 100ms），不阻塞应用启动；失败不抛错
        self._run_startup_maintenance(conn)
        self.init_material_library()
        self.init_spring_library()
        self.init_terminal_library()
        # v2 升级：补全端子库新字段 + 新增端子类型 + 工艺路线表
        # 依赖 v003 迁移已应用；幂等安全，多次启动只更新不重复插入
        try:
            self.enrich_terminal_library_v2()
        except Exception as e:
            logger.warning(f"端子库 v2 升级调用失败(可忽略，下次启动会重试): {e}")
        self.init_cad_toolbox_data()

    def _run_schema_migrations(self, conn):
        """运行 schema 迁移框架（启动自动迁移，用户无感知）。

        设计要点：
            - 失败不抛错：迁移失败不应阻止应用启动，仅记录错误日志
            - 幂等安全：所有迁移使用 ``IF NOT EXISTS``，重复执行无副作用
            - 旧库兼容：自动检测 ``PRAGMA user_version`` 并 bootstrap 元数据表
            - 可恢复：迁移中断后下次启动自动从断点继续
        """
        try:
            from .migrations.runner import MigrationRunner
            runner = MigrationRunner(conn)
            runner.ensure_schema_migrations_table()
            runner.bootstrap_legacy_schema()
            results = runner.upgrade()
            if results:
                failed = [r for r in results if not r.success]
                if failed:
                    logger.error(
                        f"数据库迁移存在失败项: {len(failed)} 个失败, "
                        f"请通过 `python -m backend.database.migrations status` 查看"
                    )
                else:
                    applied_versions = ", ".join(
                        f"v{r.version}" for r in results
                    )
                    logger.info(f"数据库迁移完成: {applied_versions}")
        except Exception as e:
            logger.exception(f"数据库迁移执行失败（应用仍可启动）: {e}")

    def _run_startup_maintenance(self, conn):
        """启动时数据库维护（任务三）。

        仅执行轻量操作：
            - WAL checkpoint（PASSIVE 模式，不阻塞读写）
            - 数据库大小检查（超过阈值仅记录日志，不自动 VACUUM）

        完整维护（VACUUM + 过期清理）需通过系统管理后台或命令行手动触发。
        失败不抛错，不影响应用启动。
        """
        try:
            from core.db_maintenance import run_startup_maintenance
            result = run_startup_maintenance(conn)
            if result.errors:
                logger.warning(
                    f"数据库启动维护完成（含 {len(result.errors)} 个非致命错误）"
                )
            elif result.vacuum_before_mb >= 50:
                logger.info(
                    f"数据库 {result.vacuum_before_mb:.1f}MB，"
                    f"建议执行 VACUUM 优化空间"
                )
        except Exception as e:
            logger.warning(f"数据库启动维护失败（可忽略）: {e}")

    def _create_indexes(self, cursor):
        """创建数据库索引（向后兼容：IF NOT EXISTS）

        索引设计原则：
          - 仅针对 WHERE/ORDER BY 高频字段
          - 复合索引前缀优先（最左前缀原则）
          - UNIQUE 字段自动有索引，不重复创建
          - 外键字段单独索引
          - 每个索引都基于实际查询模式分析得出
        """
        indexes = [
            # ===== 原有索引（保留）=====
            "CREATE INDEX IF NOT EXISTS idx_calc_history_type_time ON calculation_history(calc_type, created_at)",
            "CREATE INDEX IF NOT EXISTS idx_chat_messages_session ON chat_messages(session_id, created_at)",
            "CREATE INDEX IF NOT EXISTS idx_chat_sessions_updated ON chat_sessions(updated_at)",
            "CREATE INDEX IF NOT EXISTS idx_notifications_user_read ON notifications(user_id, is_read, created_at)",
            "CREATE INDEX IF NOT EXISTS idx_quotations_status ON quotations(status, updated_at)",
            "CREATE INDEX IF NOT EXISTS idx_material_prices_name ON material_prices(material_name, price_date)",
            "CREATE INDEX IF NOT EXISTS idx_terminal_calc_type ON terminal_calc_history(terminal_type, created_at)",
            "CREATE INDEX IF NOT EXISTS idx_cad_tool_history_time ON cad_tool_history(created_at)",
            "CREATE INDEX IF NOT EXISTS idx_design_session_updated ON design_session(updated_at)",
            "CREATE INDEX IF NOT EXISTS idx_projects_status ON projects(status, updated_at)",
            "CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)",
            # ===== 新增索引：覆盖高频缺失查询 =====
            # calculation_history: 单独按 created_at 范围查（如 history_analyzer 的 COUNT WHERE created_at >= ?）
            # 复合索引 idx_calc_history_type_time 的前导列是 calc_type，无法优化此查询
            "CREATE INDEX IF NOT EXISTS idx_calc_history_time ON calculation_history(created_at)",
            # materials: WHERE category = ? ORDER BY name（database.py 的高频分类筛选）
            "CREATE INDEX IF NOT EXISTS idx_materials_category ON materials(category)",
            # terminal_material: WHERE category = ? ORDER BY material_code
            "CREATE INDEX IF NOT EXISTS idx_terminal_material_category ON terminal_material(category)",
            # terminal_defect_lib: WHERE category = ? ORDER BY defect_name
            "CREATE INDEX IF NOT EXISTS idx_terminal_defect_category ON terminal_defect_lib(category)",
            # terminal_type_lib: WHERE category_id = ? ORDER BY id（外键关联）
            "CREATE INDEX IF NOT EXISTS idx_terminal_type_category ON terminal_type_lib(category_id)",
            # cad_block_lib: WHERE category = ? ORDER BY block_name
            "CREATE INDEX IF NOT EXISTS idx_cad_block_category ON cad_block_lib(category)",
            # cad_symbol_lib: WHERE category = ? ORDER BY symbol_name
            "CREATE INDEX IF NOT EXISTS idx_cad_symbol_category ON cad_symbol_lib(category)",
            # skill_library: WHERE category = ? ORDER BY skill_name
            "CREATE INDEX IF NOT EXISTS idx_skill_library_category ON skill_library(category)",
            # quotations: WHERE project_name = ? ORDER BY created_at DESC（query_repository）
            "CREATE INDEX IF NOT EXISTS idx_quotations_project ON quotations(project_name, created_at)",
            # quotations: ORDER BY created_at DESC（review_manager 待审核列表，复合索引 status+updated_at 不能优化）
            "CREATE INDEX IF NOT EXISTS idx_quotations_created ON quotations(created_at)",
            # operation_logs: WHERE action = ? ORDER BY created_at DESC（system_manager 操作查询）
            "CREATE INDEX IF NOT EXISTS idx_operation_logs_action ON operation_logs(action, created_at)",
            # operation_logs: WHERE created_at < ?（system_manager 清理过期日志）
            "CREATE INDEX IF NOT EXISTS idx_operation_logs_time ON operation_logs(created_at)",
            # material_prices: WHERE material_name = ? AND is_current = 1（取最新价格，复合索引 name+price_date 未覆盖）
            "CREATE INDEX IF NOT EXISTS idx_material_prices_current ON material_prices(material_name, is_current)",
            # backups: 按时间排序备份历史
            "CREATE INDEX IF NOT EXISTS idx_backups_created ON backups(created_at)",
        ]
        for sql in indexes:
            try:
                cursor.execute(sql)
            except sqlite3.OperationalError as e:
                logger.warning(f"创建索引失败(可忽略): {e}")

    def _migrate_schema(self, cursor):
        """数据库schema版本迁移（向后兼容）"""
        cursor.execute("PRAGMA user_version")
        current_version = cursor.fetchone()[0]
        if current_version >= SCHEMA_VERSION:
            return
        migrations = {
            1: self._migrate_v1,
        }
        for version in range(current_version + 1, SCHEMA_VERSION + 1):
            if version in migrations:
                migrations[version](cursor)
                logger.info(f"数据库已迁移至版本 {version}")
        cursor.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    def _migrate_v1(self, cursor):
        """v1迁移：创建索引"""
        self._create_indexes(cursor)


# ===== CREATE TABLE 语句（与原文件完全一致，提取为常量便于维护） =====
_SCHEMA_SQL = """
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

    -- 新增(P2-1): 备份记录表，backup_manager依赖
    CREATE TABLE IF NOT EXISTS backups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        backup_path TEXT NOT NULL,
        file_size INTEGER DEFAULT 0,
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    -- 新增(P2-2): 操作日志表，system_manager/健康检查依赖
    CREATE TABLE IF NOT EXISTS operation_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        action TEXT NOT NULL,
        detail TEXT,
        operator TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    -- 新增(P2-2): 系统参数表，system_manager依赖
    CREATE TABLE IF NOT EXISTS system_params (
        key TEXT PRIMARY KEY,
        value TEXT,
        description TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
"""
