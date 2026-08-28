"""v003 迁移：扩展端子库 v2 字段 + 新增端子工艺路线表。

设计背景：
    根据小家电全场景端子清单（5 大类 30 子类 60+ 细分型号）扩展端子类型库，
    新增国标代号、工艺路线、二级分组、应用场景、防护等级、耐温上限、
    俗称别名、子类型等 8 个业务字段，并新增 terminal_process_route 表
    记录"自动化量产/手工/焊板/对插"四类工艺路线。

字段说明（terminal_type_lib 新增 9 列）：
    - terminal_id     TEXT  业务ID（如 faston_locked），与 core/terminal_data.py 的 child["id"] 对齐
    - national_code   TEXT  国标正式名（DJ621/DJ611/OT/UT/RV/SV/EN 系列）
    - process_route   TEXT  工艺路线 code（automatic/manual/solder/inline）
    - sub_group       TEXT  二级分组（母端/公端/圆形/叉形/管型/板对线插接座 等）
    - app_scene       TEXT  应用场景（JSON 数组，如 ["电机","震动类家电"]）
    - ip_rating       TEXT  防护等级（如 IP67，仅防水连接器使用）
    - max_temp        REAL  耐温上限（℃）
    - alias           TEXT  常用俗称列表（JSON 数组）
    - sub_types       TEXT  子类型列表（JSON 数组，如 ["直脚","弯脚"]）

新增表 terminal_process_route：
    - 记录 4 种工艺路线的设备/模具/节拍/适用端子ID 列表
    - 与 terminal_type_lib 通过 terminal_id 软关联（不使用外键，避免破坏现有数据）
"""

from __future__ import annotations

import logging
import sqlite3

from backend.database.migrations.base import Migration

log = logging.getLogger(__name__)


# terminal_type_lib 新增字段（顺序敏感：terminal_id 必须先加，便于后续 upsert）
_NEW_COLUMNS = [
    ("terminal_id", "TEXT"),
    ("national_code", "TEXT"),
    ("process_route", "TEXT"),
    ("sub_group", "TEXT"),
    ("app_scene", "TEXT"),
    ("ip_rating", "TEXT"),
    ("max_temp", "REAL"),
    ("alias", "TEXT"),
    ("sub_types", "TEXT"),
]


# terminal_process_route 表 DDL
_PROCESS_ROUTE_DDL = """
CREATE TABLE IF NOT EXISTS terminal_process_route (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    route_code TEXT NOT NULL UNIQUE,
    route_name TEXT NOT NULL,
    full_name TEXT,
    applicable_sub_groups TEXT,
    required_equipment TEXT,
    die_type TEXT,
    typical_takt TEXT,
    feature TEXT,
    applicable_terminal_ids TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""


# terminal_process_route 索引
_PROCESS_ROUTE_INDEX = (
    "CREATE INDEX IF NOT EXISTS idx_terminal_process_route_code "
    "ON terminal_process_route(route_code)"
)


# terminal_type_lib 业务ID 唯一索引（便于 upsert）
_TERMINAL_ID_INDEX = (
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_terminal_type_lib_terminal_id "
    "ON terminal_type_lib(terminal_id) WHERE terminal_id IS NOT NULL"
)


class AddTerminalV2Fields(Migration):
    """v003：扩展端子库 v2 字段 + 新增工艺路线表"""

    version = 3
    name = "add_terminal_v2_fields"
    description = (
        "terminal_type_lib 新增 9 列（terminal_id/national_code/process_route/"
        "sub_group/app_scene/ip_rating/max_temp/alias/sub_types），"
        "新增 terminal_process_route 表（4 种工艺路线）"
    )

    def up(self, conn: sqlite3.Connection) -> None:
        """升级：增量加列 + 建表 + 建索引。

        幂等性：
            - ALTER TABLE ADD COLUMN 不支持 IF NOT EXISTS，通过 PRAGMA table_info 检测
            - CREATE TABLE / CREATE INDEX 均使用 IF NOT EXISTS
        """
        # 1. terminal_type_lib 增量加列
        existing_cols = self._get_existing_columns(conn, "terminal_type_lib")
        for col_name, col_type in _NEW_COLUMNS:
            if col_name in existing_cols:
                log.debug(f"terminal_type_lib.{col_name} 已存在，跳过")
                continue
            try:
                conn.execute(
                    f"ALTER TABLE terminal_type_lib ADD COLUMN {col_name} {col_type}"
                )
                log.info(f"terminal_type_lib 新增列: {col_name} {col_type}")
            except sqlite3.OperationalError as e:
                log.warning(f"添加列 terminal_type_lib.{col_name} 失败(可忽略): {e}")

        # 2. 创建 terminal_process_route 表
        conn.execute(_PROCESS_ROUTE_DDL)
        log.info("创建表 terminal_process_route")

        # 3. 创建索引
        try:
            conn.execute(_PROCESS_ROUTE_INDEX)
        except sqlite3.OperationalError as e:
            # terminal_id 可能存在重复（旧数据未设置），唯一索引创建失败时降级为普通索引
            log.warning(
                f"创建 terminal_id 唯一索引失败（可能存在重复 NULL/空值），降级为普通索引: {e}"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_terminal_type_lib_terminal_id "
                "ON terminal_type_lib(terminal_id) WHERE terminal_id IS NOT NULL"
            )
        conn.execute(_PROCESS_ROUTE_INDEX)

    def down(self, conn: sqlite3.Connection) -> None:
        """降级 v003：删除新增列与表。

        注意：
            - SQLite 支持 DROP COLUMN（3.35+），但旧版本可能不支持
            - 降级仅删除 v003 引入的结构，不恢复数据
            - 若 DROP COLUMN 失败，则提示需重建表
        """
        # 1. 删除 terminal_process_route 表
        conn.execute("DROP TABLE IF EXISTS terminal_process_route")
        log.info("删除表 terminal_process_route")

        # 2. 尝试删除 terminal_type_lib 的新增列
        existing_cols = self._get_existing_columns(conn, "terminal_type_lib")
        for col_name, _ in _NEW_COLUMNS:
            if col_name not in existing_cols:
                continue
            try:
                conn.execute(
                    f"ALTER TABLE terminal_type_lib DROP COLUMN {col_name}"
                )
                log.info(f"terminal_type_lib 删除列: {col_name}")
            except sqlite3.OperationalError as e:
                log.warning(
                    f"删除列 terminal_type_lib.{col_name} 失败 "
                    f"(SQLite 版本可能 <3.35，需手动重建表): {e}"
                )

    @staticmethod
    def _get_existing_columns(conn: sqlite3.Connection, table: str) -> list[str]:
        """获取指定表的现有列名列表。"""
        cursor = conn.execute(f"PRAGMA table_info({table})")
        return [row[1] for row in cursor.fetchall()]
