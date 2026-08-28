"""迁移基类与注册表。

每个迁移继承 ``Migration``，实现 ``up``（升级）与可选的 ``down``（降级）。
通过 ``__init_subclass__`` 自动注册子类，无需手动登记。
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass, field
from typing import Callable, Optional

logger = logging.getLogger(__name__)


@dataclass
class MigrationResult:
    """单次迁移执行结果"""
    version: int
    name: str
    success: bool
    duration_sec: float = 0.0
    error: Optional[str] = None
    dry_run: bool = False

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "name": self.name,
            "success": self.success,
            "duration_sec": round(self.duration_sec, 3),
            "error": self.error,
            "dry_run": self.dry_run,
        }


class Migration:
    """迁移基类。

    子类必须设置：
        - ``version`` (int)：版本号，必须唯一且单调递增
        - ``name`` (str)：迁移名称（短横线分隔，如 ``add_user_email``）
        - ``up(conn)``：升级逻辑（接收 sqlite3.Connection）

    可选：
        - ``down(conn)``：降级逻辑（不实现则不可回滚）
        - ``description`` (str)：详细说明
        - ``checksum`` (str)：迁移内容校验和（不提供则自动从源码生成）
    """

    version: int = 0
    name: str = ""
    description: str = ""
    checksum: str = ""

    # 注册表：version -> Migration 类
    _registry: dict[int, type["Migration"]] = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if cls.version <= 0:
            raise ValueError(f"迁移类 {cls.__name__} 必须设置 version > 0")
        if not cls.name:
            raise ValueError(f"迁移类 {cls.__name__} 必须设置 name")
        if cls.version in cls._registry:
            existing = cls._registry[cls.version]
            raise ValueError(
                f"迁移版本号冲突: v{cls.version} 已被 "
                f"{existing.__name__}（{existing.name}）占用，"
                f"无法再注册 {cls.__name__}（{cls.name}）"
            )
        # 自动计算 checksum（基于 up/down 方法的源码）
        if not cls.checksum:
            cls.checksum = _compute_checksum(cls)
        cls._registry[cls.version] = cls
        logger.debug(f"已注册迁移 v{cls.version}: {cls.name}")

    def up(self, conn) -> None:
        """升级逻辑（必须实现）"""
        raise NotImplementedError

    def down(self, conn) -> None:
        """降级逻辑（可选）"""
        raise NotImplementedError(
            f"迁移 v{self.version}（{self.name}）不支持降级"
        )

    def __repr__(self) -> str:
        return f"<Migration v{self.version} {self.name}>"


def _compute_checksum(migration_cls: type[Migration]) -> str:
    """根据迁移类的 up/down 方法源码计算 SHA256 校验和。

    用于检测迁移脚本是否被后期修改（已应用的迁移不应再变更）。
    """
    import inspect
    parts = []
    for method_name in ("up", "down"):
        method = getattr(migration_cls, method_name, None)
        if method is None:
            continue
        try:
            src = inspect.getsource(method)
            parts.append(f"{method_name}:\n{src}")
        except (OSError, TypeError):
            # 某些环境（如 PyInstaller）无法读取源码，退化为类名+版本号
            parts.append(f"{method_name}: {migration_cls.__name__}.v{migration_cls.version}")
    content = "\n---\n".join(parts)
    return hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]


def get_registered_migrations() -> dict[int, type[Migration]]:
    """返回已注册的迁移类字典（按 version 升序）。

    返回的是 ``dict`` 而非 ``list``，调用方需自行排序：
        for version in sorted(migrations):
            migrations[version]()
    """
    return dict(Migration._registry)


def discover_migrations() -> list[type[Migration]]:
    """发现并加载所有迁移脚本。

    扫描 ``versions/`` 子包下所有 ``v*`` 开头的模块并 import，
    触发 ``__init_subclass__`` 完成注册。重复 import 已注册的迁移是安全的
    （``__init_subclass__`` 会检测到版本号冲突而抛错，但 Python import 缓存
    会保证同一进程内仅 import 一次）。
    """
    import importlib
    import pkgutil
    from . import versions  # noqa: F401  触发 versions/__init__.py

    # 显式 import versions 下所有 v* 模块
    for _, modname, _ in pkgutil.iter_modules(versions.__path__):
        if modname.startswith("v"):
            full_name = f"{versions.__name__}.{modname}"
            try:
                importlib.import_module(full_name)
            except Exception:
                logger.exception(f"加载迁移 {full_name} 失败")
                raise
    return [Migration._registry[v] for v in sorted(Migration._registry)]


__all__ = [
    "Migration",
    "MigrationResult",
    "get_registered_migrations",
    "discover_migrations",
]
