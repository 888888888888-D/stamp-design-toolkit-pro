"""
数据库包：组合各 mixin，提供 Database 单例、get_db、init_database 等公开 API。

向后兼容：
    from backend.database import Database          # 单例类
    from backend.database import get_db            # 工厂函数
    from backend.database import init_database     # 初始化入口
    from backend.database import _get_db_path      # backup_manager 等模块引用
    from backend.database import DB_FILENAME, SCHEMA_VERSION

拆分结构：
    base.py              连接管理 + 单例 + 装饰器
    schema.py            表结构定义 + 初始化与迁移
    history_repo.py      计算历史 CRUD
    material_repo.py     材料库 CRUD
    spring_repo.py       弹簧库 CRUD
    chat_repo.py         AI 聊天记录 CRUD
    terminal_repo.py     端子模块 CRUD
    cad_repo.py          CAD 工具箱 CRUD
"""

from __future__ import annotations

import atexit

# ===== 基础设施导出（保持向后兼容）=====
from .base import (
    DB_FILENAME,
    SCHEMA_VERSION,
    DatabaseBase,
    _get_db_path,
    _is_retryable_io_error,
    _retry_on_io_error,
    logger,
)
from .cad_repo import CadRepoMixin
from .chat_repo import ChatRepoMixin
from .history_repo import HistoryRepoMixin
from .material_repo import MaterialRepoMixin

# ===== Mixin 导入 =====
from .schema import SchemaMixin
from .spring_repo import SpringRepoMixin
from .terminal_repo import TerminalRepoMixin


# ===== 组合 Database 类 =====
# 多继承顺序：DatabaseBase 必须在最前（提供 __new__/__init__/连接），
# SchemaMixin 在前（提供 init_database），随后为各业务 mixin。
# 所有 mixin 仅定义方法，不定义 __init__，因此不会与 DatabaseBase 冲突。
class Database(
    DatabaseBase,
    SchemaMixin,
    HistoryRepoMixin,
    MaterialRepoMixin,
    SpringRepoMixin,
    ChatRepoMixin,
    TerminalRepoMixin,
    CadRepoMixin,
):
    """冲压设计辅助工具数据库单例。

    通过 mixin 组合获得：
        - 连接管理 / 单例 / 重试     （DatabaseBase）
        - 表结构初始化与迁移           （SchemaMixin）
        - 计算历史 CRUD                （HistoryRepoMixin）
        - 材料库 CRUD                  （MaterialRepoMixin）
        - 弹簧库 CRUD                  （SpringRepoMixin）
        - 聊天记录 CRUD                （ChatRepoMixin）
        - 端子模块 CRUD                （TerminalRepoMixin）
        - CAD 工具箱 CRUD              （CadRepoMixin）

    外部调用方式保持不变：
        db = Database()
        db.save_calculation(...)
        db.add_material(...)
    """
    pass


# ===== 为运行期 CRUD / 查询方法统一启用自动重试 =====
# 仅覆盖业务读写方法；连接创建/初始化已有各自的重试逻辑，init_*_library
# 等幂等初始化由 init_database 重试探覆盖，故不在此重复装饰。
_CRUD_METHODS = [
    # 计算历史
    "save_calculation", "get_calculation_history", "get_calculation_count",
    "delete_calculation", "clear_history", "get_calc_statistics",
    # 材料库
    "get_all_materials", "get_unified_materials", "add_material",
    "update_material", "delete_material", "search_materials",
    "import_materials_from_json", "export_materials_to_json",
    # 弹簧库
    "get_springs", "search_springs", "add_spring", "delete_spring",
    # 聊天记录
    "save_chat_message", "get_chat_history", "clear_chat_history",
    "clear_all_chat_history",
    "get_chat_sessions", "create_chat_session", "delete_chat_session",
    "rename_chat_session",
    # 端子模块
    "save_terminal_calc", "get_terminal_calc_history", "get_terminal_materials",
    "get_terminal_defects", "search_terminal_defects", "get_terminal_categories",
    "get_terminal_types_by_category", "get_plating_processes",
    # 端子工具箱 / CAD
    "get_line_styles", "update_line_style", "save_line_styles_batch",
    "get_cad_blocks", "add_cad_block", "get_cad_symbols",
    "save_cad_tool_history", "get_cad_tool_history", "get_skills",
    "toggle_skill", "get_mcp_services", "save_design_session",
    "get_design_sessions",
]
for _name in _CRUD_METHODS:
    _fn = getattr(Database, _name)
    setattr(Database, _name, _retry_on_io_error()(_fn))


def get_db() -> Database:
    """获取数据库单例。"""
    return Database()


def init_database():
    """初始化数据库（建表 / 索引 / 默认数据）。"""
    db = get_db()
    db.init_database()
    # 注册退出钩子：进程退出前执行 WAL checkpoint，
    # 避免异常终止后残留脏 WAL 导致下次启动 disk I/O error（幂等，仅注册一次）
    global _shutdown_hook_registered
    if not _shutdown_hook_registered:
        atexit.register(_shutdown_checkpoint)
        _shutdown_hook_registered = True
    return db


# 退出钩子注册状态（init_database 可能被多个入口重复调用）
_shutdown_hook_registered = False


def _shutdown_checkpoint():
    """atexit 钩子：退出前合并 WAL 日志到主库。"""
    try:
        get_db().checkpoint()
    except Exception:
        # 退出路径上不再抛错，尽力而为
        pass


__all__ = [
    "Database",
    "get_db",
    "init_database",
    "_get_db_path",
    "DB_FILENAME",
    "SCHEMA_VERSION",
]
