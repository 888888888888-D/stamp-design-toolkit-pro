"""迁移命令行工具入口。

使用方式::

    python -m backend.database.migrations status
    python -m backend.database.migrations up
    python -m backend.database.migrations up --dry-run
    python -m backend.database.migrations down --to 1
    python -m backend.database.migrations create add_foo

子命令说明：
    status                查看 schema_migrations 表状态与待应用迁移
    up                    应用所有待执行的迁移（升级到最新）
    down --to N           回滚到指定版本（保留 N 及更低）
    create NAME           生成新迁移脚本骨架（不写入内容）

选项：
    --dry-run             仅打印将要执行的操作，不实际执行
    --db PATH             指定数据库文件路径（默认使用 app_paths.get_db_path）
    --to VERSION          down 子命令的目标版本号

退出码：
    0   成功
    1   参数错误 / 迁移执行失败 / 迁移未实现 down 方法
    2   数据库连接失败
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys
import logging
from typing import Optional

# 支持直接以模块方式运行（python -m backend.database.migrations）
# 需要确保项目根目录在 sys.path 中
_PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from backend.database.migrations.runner import MigrationRunner  # noqa: E402
from backend.database.migrations.base import (  # noqa: E402
    get_registered_migrations,
    discover_migrations,
)
from core.app_paths import get_db_path  # noqa: E402
from backend.database.base import DB_FILENAME  # noqa: E402


logger = logging.getLogger("migrations")


def _setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def _open_connection(db_path: str) -> sqlite3.Connection:
    """打开数据库连接并应用基础 PRAGMA。"""
    if not os.path.exists(os.path.dirname(db_path)):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)

    conn = sqlite3.connect(db_path, timeout=30.0)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA busy_timeout=30000")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.row_factory = sqlite3.Row
    return conn


def _resolve_db_path(args) -> str:
    if getattr(args, "db", None):
        return os.path.abspath(args.db)
    return get_db_path(DB_FILENAME)


def _print_status(status: dict) -> None:
    """格式化打印 status() 返回的状态字典。"""
    print("=" * 60)
    print(f"当前版本 : v{status['current_version']}")
    print(f"最新版本 : v{status['latest_version']}")
    print(f"是否最新 : {'是' if status['is_latest'] else '否'}")
    print(f"待应用   : {[f'v{v}' for v in status['pending']] or '无'}")
    print("-" * 60)
    print("已应用迁移：")
    if not status["applied"]:
        print("  (无)")
    else:
        for row in status["applied"]:
            print(
                f"  v{row['version']:>3}  {row['name']:<30}  "
                f"{row['checksum']:<20}  {row['applied_at']}"
            )
    print("=" * 60)


def _print_results(results, action: str) -> int:
    """格式化打印迁移结果列表，返回退出码（0=全部成功，1=有失败）。"""
    if not results:
        print(f"{action}: 无需执行任何迁移")
        return 0

    success_count = sum(1 for r in results if r.success)
    fail_count = len(results) - success_count
    print(f"\n{action} 完成: {success_count} 成功, {fail_count} 失败")
    print("-" * 60)
    for r in results:
        flag = "[DRY-RUN] " if r.dry_run else ""
        status_str = "✓" if r.success else "✗"
        err = f"  ERR: {r.error}" if r.error else ""
        print(
            f"  {status_str} {flag}v{r.version} {r.name:<30}  "
            f"{r.duration_sec:.3f}s{err}"
        )
    return 0 if fail_count == 0 else 1


# ----------------------------------------------------------------------
# 子命令实现
# ----------------------------------------------------------------------

def cmd_status(args) -> int:
    db_path = _resolve_db_path(args)
    print(f"数据库: {db_path}")

    try:
        conn = _open_connection(db_path)
    except sqlite3.Error as e:
        print(f"无法打开数据库: {e}", file=sys.stderr)
        return 2

    try:
        runner = MigrationRunner(conn)
        runner.ensure_schema_migrations_table()
        runner.bootstrap_legacy_schema()
        status = runner.status()
        _print_status(status)
        return 0
    finally:
        conn.close()


def cmd_up(args) -> int:
    db_path = _resolve_db_path(args)
    print(f"数据库: {db_path}")
    if args.dry_run:
        print("** DRY-RUN 模式：不实际执行 SQL **")

    try:
        conn = _open_connection(db_path)
    except sqlite3.Error as e:
        print(f"无法打开数据库: {e}", file=sys.stderr)
        return 2

    try:
        runner = MigrationRunner(conn)
        runner.ensure_schema_migrations_table()
        runner.bootstrap_legacy_schema()

        # 升级前打印待应用迁移
        before = runner.status()
        if before["pending"]:
            print("待应用迁移:")
            for v in before["pending"]:
                print(f"  v{v}")
        else:
            print("已是最新版本，无待应用迁移")
            return 0

        results = runner.upgrade(dry_run=args.dry_run)
        return _print_results(results, "升级")
    finally:
        conn.close()


def cmd_down(args) -> int:
    if args.to is None:
        print("错误: down 子命令需要 --to VERSION 参数", file=sys.stderr)
        return 1

    db_path = _resolve_db_path(args)
    print(f"数据库: {db_path}")
    print(f"目标版本: v{args.to}")
    if args.dry_run:
        print("** DRY-RUN 模式：不实际执行 SQL **")

    try:
        conn = _open_connection(db_path)
    except sqlite3.Error as e:
        print(f"无法打开数据库: {e}", file=sys.stderr)
        return 2

    try:
        runner = MigrationRunner(conn)
        runner.ensure_schema_migrations_table()
        runner.bootstrap_legacy_schema()

        results = runner.downgrade(to_version=args.to, dry_run=args.dry_run)
        return _print_results(results, "回滚")
    finally:
        conn.close()


def cmd_create(args) -> int:
    """生成新迁移脚本骨架（仅打印文件路径，不实际写入）。

    命令行用法约定：让用户自行根据模板创建文件，避免生成代码与项目风格不一致。
    """
    # 触发迁移脚本加载，得到下一个版本号
    discover_migrations()
    registered = get_registered_migrations()

    next_version = max(registered.keys()) + 1 if registered else 1
    safe_name = "".join(
        c if (c.isalnum() or c == "_") else "_" for c in args.name
    ).strip("_").lower()

    if not safe_name:
        print(f"错误: 迁移名称无效: {args.name!r}", file=sys.stderr)
        return 1

    filename = f"v{next_version:03d}_{safe_name}.py"
    versions_dir = os.path.join(
        os.path.dirname(__file__), "versions"
    )
    filepath = os.path.join(versions_dir, filename)

    print(f"下一个版本号: v{next_version}")
    print(f"建议文件名  : {filename}")
    print(f"完整路径    : {filepath}")
    print()
    print("迁移脚本骨架（请复制到上述文件中）：")
    print("-" * 60)
    template = '''"""v{n:03d} 迁移：{name}

变更说明：
    - (在此描述本次迁移的目的与影响)
    - (遵循"只加不减"原则：新增字段必须有默认值)
"""

from __future__ import annotations

import sqlite3

from backend.database.migrations.base import Migration


class {class_name}(Migration):
    """v{n:03d}: {name}"""

    version = {n}
    name = "{name}"
    description = ""

    def up(self, conn: sqlite3.Connection) -> None:
        # SQLite ALTER TABLE 限制：
        #   - 不能 DROP COLUMN（除非 SQLite >= 3.35.0）
        #   - 不能修改列类型
        #   - 变更结构采用"建新表→导数据→重命名→删旧表"模式
        conn.executescript("""
            -- 在此编写升级 SQL
        """)

    def down(self, conn: sqlite3.Connection) -> None:
        # 可选：实现降级逻辑
        conn.executescript("""
            -- 在此编写降级 SQL
        """)
'''
    class_name = "".join(
        word.capitalize() for word in safe_name.split("_")
    ) or "Migration"
    print(template.format(n=next_version, name=safe_name, class_name=class_name))
    print("-" * 60)
    print(f"\n创建文件后，编辑并实现 up() 方法即可。")
    return 0


# ----------------------------------------------------------------------
# argparse 入口
# ----------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m backend.database.migrations",
        description="数据库迁移命令行工具",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="启用调试日志"
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # status
    p_status = subparsers.add_parser("status", help="查看迁移状态")
    p_status.add_argument("--db", help="数据库文件路径（默认使用应用数据目录）")
    p_status.set_defaults(func=cmd_status)

    # up
    p_up = subparsers.add_parser("up", help="应用所有待执行迁移")
    p_up.add_argument("--db", help="数据库文件路径")
    p_up.add_argument(
        "--dry-run", action="store_true",
        help="仅打印将要执行的操作，不实际执行",
    )
    p_up.set_defaults(func=cmd_up)

    # down
    p_down = subparsers.add_parser("down", help="回滚到指定版本")
    p_down.add_argument("--db", help="数据库文件路径")
    p_down.add_argument(
        "--dry-run", action="store_true",
        help="仅打印，不实际执行",
    )
    p_down.add_argument(
        "--to", type=int, required=True,
        help="目标版本号（保留此版本及更低）",
    )
    p_down.set_defaults(func=cmd_down)

    # create
    p_create = subparsers.add_parser("create", help="生成新迁移脚本骨架")
    p_create.add_argument("name", help="迁移名称（短横线或下划线分隔）")
    p_create.set_defaults(func=cmd_create)

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    _setup_logging(verbose=getattr(args, "verbose", False))

    try:
        return args.func(args)
    except KeyboardInterrupt:
        print("\n已中断", file=sys.stderr)
        return 1
    except Exception as e:
        logger.exception("命令执行失败")
        print(f"错误: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
