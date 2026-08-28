#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pytest 全局配置与共享 fixtures。

核心 fixtures:
    isolated_appdata   autouse，将 %APPDATA% 重定向到临时目录，隔离用户真实数据
    fresh_db           重置 Database 单例，返回全新初始化的 Database 实例
    sample_material    返回标准测试材料数据（Q235A）
    sample_material_factory  调用即生成可定制测试材料的工厂函数

测试分层（与 pyproject.toml [tool.pytest.ini_options] 配合）:
    tests/unit/          - 单元测试：纯函数/单类，零外部依赖
    tests/integration/   - 集成测试：多模块协作，仍使用隔离数据库
    tests/e2e/           - 端到端：Web 路由/CLI 入口
"""

from __future__ import annotations

import os
import sys
import importlib
import threading
from pathlib import Path

import pytest

# 确保项目根目录在 sys.path 中（便于直接 pytest 运行）
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))


# ==================== autouse：隔离 APPDATA ====================

@pytest.fixture(scope="session", autouse=True)
def isolated_appdata(tmp_path_factory):
    """将 %APPDATA% 重定向到 session 级临时目录，避免污染真实用户数据。

    core.app_paths.get_user_data_dir() 每次调用都会读取 os.environ['APPDATA']，
    因此只需 patch 环境变量即可达成隔离。
    """
    tmp_appdata = tmp_path_factory.mktemp("appdata", numbered=False)
    stamp_dir = tmp_appdata / "StampDesignToolkit"
    stamp_dir.mkdir(parents=True, exist_ok=True)

    original_appdata = os.environ.get("APPDATA")
    os.environ["APPDATA"] = str(tmp_appdata)

    # 强制重新加载 app_paths，使其缓存（如有）基于新 APPDATA
    import core.app_paths as _ap
    importlib.reload(_ap)
    # 同样重新加载 config_manager：CONFIG_PATH / SECRET_KEY_PATH 是模块级常量，
    # 在首次导入时就已基于旧 APPDATA 求值，必须 reload 才能指向新的临时目录
    import core.config_manager as _cm
    importlib.reload(_cm)

    yield stamp_dir

    # 还原环境
    if original_appdata is None:
        os.environ.pop("APPDATA", None)
    else:
        os.environ["APPDATA"] = original_appdata


@pytest.fixture(autouse=True)
def _reset_singletons():
    """每个测试用例前重置 Database / ConfigManager 单例，并清理磁盘文件。

    避免前一个测试创建的单例带着旧状态（旧路径、旧连接、旧配置）泄漏到下一个测试。
    同时删除隔离目录下的 config.json / .secret_key，确保每个测试从默认配置开始，
    防止某个测试 save 的配置污染下一个测试的 load()。

    注意：必须先 close() 旧实例的 SQLite 连接再重置 _instance，
    否则 Windows 上文件锁会阻止 fresh_db 删除 .db 文件，导致旧数据残留。
    """
    # Database 单例：先关闭连接再重置（Windows 文件锁）
    try:
        from backend.database import Database
        if Database._instance is not None:
            try:
                Database._instance.close()
            except Exception:
                pass
            Database._instance = None
    except ImportError:
        pass

    # ConfigManager 单例
    try:
        from core.config_manager import ConfigManager, CONFIG_PATH, SECRET_KEY_PATH
        ConfigManager._instance = None
        # 清理上一轮 save 残留的 config.json / .secret_key
        for p in (CONFIG_PATH, SECRET_KEY_PATH):
            try:
                if p.exists():
                    p.unlink()
            except OSError:
                pass
    except ImportError:
        pass

    yield

    # teardown：再次清空，防止测试中创建的单例影响后续
    try:
        from backend.database import Database
        if Database._instance is not None:
            try:
                Database._instance.close()
            except Exception:
                pass
            Database._instance = None
    except ImportError:
        pass
    try:
        from core.config_manager import ConfigManager
        ConfigManager._instance = None
    except ImportError:
        pass


# ==================== 数据库 fixture ====================

@pytest.fixture
def fresh_db(isolated_appdata):
    """每个测试用例独享的全新 Database 实例与空数据库文件。

    Database 是单例，必须显式重置 _instance 才能在新临时目录重新初始化。
    同时删除已存在的 .db/.db-wal/.db-shm 文件，确保每个测试从空表开始，
    避免前一个测试写入的数据残留到下一个测试。
    """
    from backend.database import Database
    from core.app_paths import get_db_path

    # 清理单例：先关闭连接再重置（Windows 文件锁会阻止删除）
    if Database._instance is not None:
        try:
            Database._instance.close()
        except Exception:
            pass
        Database._instance = None

    # 删除已存在数据库文件（包括 WAL/SHM 旁路文件）
    db_path = get_db_path("calculation_history.db")
    for suffix in ("", "-wal", "-shm"):
        p = db_path + suffix
        if os.path.exists(p):
            try:
                os.remove(p)
            except OSError:
                pass

    db = Database()
    # 清理可能从上一轮继承的 _local（避免拿到旧连接）
    if hasattr(db, "_local"):
        db._local = threading.local()
    db.init_database()
    yield db
    # teardown：关闭连接，再次清空单例
    try:
        db.close()
    except Exception:
        pass
    Database._instance = None


# ==================== 数据工厂 fixtures ====================

@pytest.fixture
def sample_material():
    """返回标准测试材料数据字典（Q235A 碳钢）。"""
    return {
        "name": "TEST_Q235A",
        "density": 7.85,
        "shear_strength": 310,
        "elastic_modulus": 206000,
        "yield_strength": 235,
        "k_factor": 0.33,
        "hardening_n": 0.18,
        "strength_coeff_k": 530,
        "category": "碳钢",
    }


@pytest.fixture
def sample_material_factory():
    """返回工厂函数：调用 (name_suffix, **overrides) 生成材料数据。"""
    def _make(name_suffix: str = "X", **overrides):
        base = {
            "name": f"TEST_MAT_{name_suffix}",
            "density": 7.85,
            "shear_strength": 350,
            "elastic_modulus": 206000,
            "yield_strength": 245,
            "k_factor": 0.33,
            "hardening_n": 0.18,
            "strength_coeff_k": 530,
            "category": "测试钢",
        }
        base.update(overrides)
        return base
    return _make


@pytest.fixture
def parser():
    """返回独立的 ExpressionParser 实例。"""
    from backend.expression_parser import ExpressionParser
    return ExpressionParser()
