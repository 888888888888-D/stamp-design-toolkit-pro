"""数据库迁移框架（轻量、零依赖、向后兼容）

设计原则：
- **向后兼容**：保留原 `PRAGMA user_version` 作为底层版本号；
  新增 `schema_migrations` 表记录详细迁移历史（名称/校验和/应用时间）。
- **事务原子性**：每个迁移在独立事务中执行，失败自动回滚。
- **可中断/可重试**：迁移过程中断后，下次启动自动从断点继续。
- **SQLite 友好**：避免使用 ALTER TABLE DROP COLUMN 等 SQLite 不支持的特性；
  必须变更结构时采用"建新表→导数据→重命名→删旧表"模式。

迁移脚本组织：
    backend/database/migrations/
    ├── __init__.py          本文件，导出 Migration 基类与注册表
    ├── base.py              迁移基类与工具函数
    ├── runner.py            迁移执行器
    ├── __main__.py          命令行入口
    └── versions/
        ├── v001_initial.py      初始 Schema（当前所有 CREATE TABLE）
        └── v002_add_indexes.py 索引优化（任务一已完成的 24 个索引）

每个迁移脚本结构：
    from backend.database.migrations import Migration

    class Migration(Migration):
        version = 2
        name = "add_calculation_indexes"

        def up(self, conn):
            conn.execute("CREATE INDEX IF NOT EXISTS idx_xxx ON ...")

        def down(self, conn):  # 可选
            conn.execute("DROP INDEX IF EXISTS idx_xxx")

命令行使用：
    python -m backend.database.migrate status         # 查看迁移状态
    python -m backend.database.migrate up              # 升级到最新
    python -m backend.database.migrate up --dry-run    # 干跑（不实际执行）
    python -m backend.database.migrate down --to 1     # 回滚到指定版本
    python -m backend.database.migrate create add_foo  # 创建新迁移骨架
"""

from .base import Migration, MigrationResult, get_registered_migrations
from .runner import MigrationRunner

__all__ = [
    "Migration",
    "MigrationResult",
    "MigrationRunner",
    "get_registered_migrations",
]
