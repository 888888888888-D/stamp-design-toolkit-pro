"""v002 迁移：添加数据库索引（24 个，与 SchemaMixin._create_indexes 一致）。

设计说明：
    - 将原 SchemaMixin._create_indexes 中的索引定义迁移至此
    - 索引单独成迁移便于回滚（``DROP INDEX`` 比 ``DROP TABLE`` 安全得多）
    - 全部使用 ``IF NOT EXISTS``，兼容旧库已存在的索引
"""

from __future__ import annotations

import sqlite3

from backend.database.migrations.base import Migration


_INDEXES = [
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
    "CREATE INDEX IF NOT EXISTS idx_calc_history_time ON calculation_history(created_at)",
    "CREATE INDEX IF NOT EXISTS idx_materials_category ON materials(category)",
    "CREATE INDEX IF NOT EXISTS idx_terminal_material_category ON terminal_material(category)",
    "CREATE INDEX IF NOT EXISTS idx_terminal_defect_category ON terminal_defect_lib(category)",
    "CREATE INDEX IF NOT EXISTS idx_terminal_type_category ON terminal_type_lib(category_id)",
    "CREATE INDEX IF NOT EXISTS idx_cad_block_category ON cad_block_lib(category)",
    "CREATE INDEX IF NOT EXISTS idx_cad_symbol_category ON cad_symbol_lib(category)",
    "CREATE INDEX IF NOT EXISTS idx_skill_library_category ON skill_library(category)",
    "CREATE INDEX IF NOT EXISTS idx_quotations_project ON quotations(project_name, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_quotations_created ON quotations(created_at)",
    "CREATE INDEX IF NOT EXISTS idx_operation_logs_action ON operation_logs(action, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_operation_logs_time ON operation_logs(created_at)",
    "CREATE INDEX IF NOT EXISTS idx_material_prices_current ON material_prices(material_name, is_current)",
    "CREATE INDEX IF NOT EXISTS idx_backups_created ON backups(created_at)",
]


class AddIndexes(Migration):
    """v002：添加 25 个业务索引

    索引设计原则：
      - 仅针对 WHERE/ORDER BY 高频字段
      - 复合索引前缀优先（最左前缀原则）
      - UNIQUE 字段自动有索引，不重复创建
      - 外键字段单独索引
    """

    version = 2
    name = "add_indexes"
    description = "添加 25 个业务索引，消除全表扫描"

    def up(self, conn: sqlite3.Connection) -> None:
        import logging
        log = logging.getLogger(__name__)
        for sql in _INDEXES:
            try:
                conn.execute(sql)
            except sqlite3.OperationalError as e:
                # 单个索引创建失败不阻塞其他索引
                log.warning(f"创建索引失败(可忽略): {e} | SQL: {sql}")

    def down(self, conn: sqlite3.Connection) -> None:
        """降级 v002：删除所有索引

        警告：会显著降低查询性能，仅在测试环境执行。
        """
        import re

        # 提取索引名：CREATE [UNIQUE] INDEX [IF NOT EXISTS] <name> ON ...
        # 使用正则避免 split 时 "IF NOT EXISTS" 词数不固定
        pattern = re.compile(
            r"CREATE\s+(?:UNIQUE\s+)?INDEX\s+"
            r"(?:IF\s+NOT\s+EXISTS\s+)?"
            r"(\w+)",
            re.IGNORECASE,
        )
        for sql in _INDEXES:
            match = pattern.search(sql)
            if match:
                idx_name = match.group(1)
                conn.execute(f"DROP INDEX IF EXISTS {idx_name}")
