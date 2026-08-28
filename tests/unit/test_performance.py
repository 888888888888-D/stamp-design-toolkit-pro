#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""任务三：性能优化单元测试。

覆盖范围：
    - CalcCache 增强：线程安全 + 命中率统计 + 分类失效 + 向后兼容
    - MaterialRepoMixin 缓存：查询缓存命中 + 写操作主动失效
    - 批量导入优化：executemany vs 逐条插入
    - Paginator 通用分页：COUNT 优化 + 元数据正确性
    - DatabaseMaintenance：WAL checkpoint + 过期清理 + VACUUM 阈值
"""

from __future__ import annotations

import os
import sqlite3
import threading
import time
from pathlib import Path

import pytest

# 确保项目根目录在 sys.path
import sys
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from core.calc_cache import (
    CalcCache,
    make_cache_key,
    default_cache,
    DEFAULT_TTL_SEC,
    DEFAULT_MAX_SIZE,
)
from core.pagination import Paginator, Page, paginate


# ==================== CalcCache 增强测试 ====================

class TestCalcCacheEnhanced:
    """CalcCache 增强功能：线程安全 + 命中率统计 + 分类失效。"""

    def test_basic_get_put(self):
        """基本读写：put 后 get 应返回相同值。"""
        cache = CalcCache(max_size=10, ttl_sec=60)
        cache.put("k1", "v1")
        assert cache.get("k1") == "v1"

    def test_get_miss_returns_none(self):
        """未命中返回 None。"""
        cache = CalcCache()
        assert cache.get("nonexistent") is None

    def test_stats_hit_miss(self):
        """命中率统计：hits / misses 正确累计。"""
        cache = CalcCache(enable_stats=True)
        cache.put("k1", "v1")

        # 第一次 get：命中
        cache.get("k1")
        # 第二次 get：未命中
        cache.get("missing")

        stats = cache.stats()
        assert stats["hits"] == 1
        assert stats["misses"] == 1
        assert stats["puts"] == 1
        assert stats["hit_rate"] == 0.5

    def test_stats_disabled(self):
        """禁用统计时不计数。"""
        cache = CalcCache(enable_stats=False)
        cache.put("k1", "v1")
        cache.get("k1")
        stats = cache.stats()
        assert stats["hits"] == 0
        assert stats["misses"] == 0
        assert stats["hit_rate"] == 0.0

    def test_invalidate_by_category(self):
        """按分类失效：仅清该分类，保留其他分类。"""
        cache = CalcCache()
        cache.put("k1", "v1", category="material")
        cache.put("k2", "v2", category="calculation")
        cache.put("k3", "v3", category="material")

        # 仅清 material 分类
        removed = cache.invalidate(category="material")
        assert removed == 2

        # material 项被清
        assert cache.get("k1") is None
        assert cache.get("k3") is None
        # calculation 项保留
        assert cache.get("k2") == "v2"

    def test_invalidate_all(self):
        """清空全部缓存。"""
        cache = CalcCache()
        cache.put("k1", "v1", category="a")
        cache.put("k2", "v2", category="b")

        removed = cache.invalidate()
        assert removed == 2
        assert cache.get("k1") is None
        assert cache.get("k2") is None

    def test_fifo_eviction(self):
        """FIFO 淘汰：满容量时淘汰最早写入的。"""
        cache = CalcCache(max_size=2, ttl_sec=60)
        cache.put("k1", "v1")
        cache.put("k2", "v2")
        # 写入 k3 应淘汰 k1（最早写入）
        cache.put("k3", "v3")

        assert cache.get("k1") is None  # 被淘汰
        assert cache.get("k2") == "v2"
        assert cache.get("k3") == "v3"

        stats = cache.stats()
        assert stats["evictions"] == 1

    def test_overwrite_does_not_evict(self):
        """覆盖更新不触发淘汰。"""
        cache = CalcCache(max_size=2, ttl_sec=60)
        cache.put("k1", "v1")
        cache.put("k2", "v2")
        # 覆盖 k1（不淘汰）
        cache.put("k1", "v1_updated")
        assert cache.get("k1") == "v1_updated"
        assert cache.get("k2") == "v2"
        assert cache.stats()["evictions"] == 0

    def test_ttl_expiry(self):
        """TTL 过期：超时后 get 返回 None。"""
        cache = CalcCache(ttl_sec=0.05)  # 50ms TTL
        cache.put("k1", "v1")
        assert cache.get("k1") == "v1"
        time.sleep(0.06)
        assert cache.get("k1") is None

    def test_purge_expired(self):
        """主动清理过期项。"""
        cache = CalcCache(ttl_sec=0.05)
        cache.put("k1", "v1")
        cache.put("k2", "v2")
        time.sleep(0.06)
        # 主动清理
        removed = cache.purge_expired()
        assert removed == 2

    def test_thread_safety(self):
        """线程安全：多线程并发读写不崩溃。"""
        cache = CalcCache(max_size=1000, ttl_sec=60)
        errors = []

        def writer():
            try:
                for i in range(100):
                    cache.put(f"w_{threading.current_thread().name}_{i}", i)
            except Exception as e:
                errors.append(e)

        def reader():
            try:
                for i in range(100):
                    cache.get(f"r_{i}")
            except Exception as e:
                errors.append(e)

        threads = [
            threading.Thread(target=writer, name=f"w{i}")
            for i in range(3)
        ] + [
            threading.Thread(target=reader, name=f"r{i}")
            for i in range(3)
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert errors == []

    def test_reset_stats(self):
        """reset_stats 仅重置计数器，不影响缓存内容。"""
        cache = CalcCache()
        cache.put("k1", "v1")
        cache.get("k1")
        cache.get("missing")

        cache.reset_stats()
        stats = cache.stats()
        assert stats["hits"] == 0
        assert stats["misses"] == 0
        # 缓存内容仍存在
        assert cache.get("k1") == "v1"

    def test_backward_compatible_put(self):
        """向后兼容：旧调用方 put(key, value) 不传 category 也能工作。"""
        cache = CalcCache()
        cache.put("k1", "v1")  # 无 category
        assert cache.get("k1") == "v1"

    def test_make_cache_key_stable(self):
        """相同参数生成相同 key。"""
        k1 = make_cache_key("PUNCH_FORCE", {"thickness": 2.0, "perimeter": 100})
        k2 = make_cache_key("PUNCH_FORCE", {"perimeter": 100, "thickness": 2.0})
        # 字典顺序不影响 key
        assert k1 == k2
        # 不同参数生成不同 key
        k3 = make_cache_key("PUNCH_FORCE", {"thickness": 2.0, "perimeter": 200})
        assert k1 != k3

    def test_default_cache_is_calc_cache_instance(self):
        """default_cache 全局实例应为 CalcCache 实例。"""
        assert isinstance(default_cache, CalcCache)


# ==================== 材料库缓存集成测试 ====================

class TestMaterialCacheIntegration:
    """材料库查询缓存：get_all_materials 等。"""

    def test_cache_hit_on_second_call(self, fresh_db):
        """第二次查询应命中缓存（无 SQL 执行）。"""
        # 第一次查询：未命中，执行 SQL
        result1 = fresh_db.get_all_materials()
        # 第二次查询：命中缓存
        result2 = fresh_db.get_all_materials()
        assert result1 == result2

        # 验证命中率统计
        stats = default_cache.stats()
        # 至少有 1 次命中（第二次查询）
        assert stats["hits"] >= 1

    def test_invalidate_on_add(self, fresh_db):
        """新增材料后缓存应失效，下次查询返回新数据。"""
        # 首次查询，缓存
        result1 = fresh_db.get_all_materials()
        original_count = len(result1)

        # 新增材料
        new_id = fresh_db.add_material({
            "name": "TEST_CACHE_INVALIDATE",
            "density": 7.85, "shear_strength": 350,
            "elastic_modulus": 206000, "yield_strength": 245,
            "category": "测试",
        })
        assert new_id > 0

        # 缓存应已失效，查询返回包含新材料的列表
        result2 = fresh_db.get_all_materials()
        assert len(result2) == original_count + 1
        names = [m["name"] for m in result2]
        assert "TEST_CACHE_INVALIDATE" in names

    def test_invalidate_on_update(self, fresh_db):
        """更新材料后缓存应失效。"""
        # 首次查询缓存
        result1 = fresh_db.get_all_materials()
        target = result1[0]
        original_name = target["name"]

        # 修改材料
        fresh_db.update_material(target["id"], {"name": original_name + "_MODIFIED"})

        # 重新查询应反映修改
        result2 = fresh_db.get_all_materials()
        names = [m["name"] for m in result2]
        assert (original_name + "_MODIFIED") in names
        assert original_name not in names

    def test_invalidate_on_delete(self, fresh_db):
        """删除材料后缓存应失效。"""
        result1 = fresh_db.get_all_materials()
        target = result1[0]
        original_count = len(result1)

        fresh_db.delete_material(target["id"])

        result2 = fresh_db.get_all_materials()
        assert len(result2) == original_count - 1

    def test_search_cache(self, fresh_db):
        """搜索结果也缓存。"""
        r1 = fresh_db.search_materials("Q235")
        r2 = fresh_db.search_materials("Q235")
        assert r1 == r2
        assert len(r1) >= 1

    def test_category_filter_cache(self, fresh_db):
        """按分类查询缓存。"""
        r1 = fresh_db.get_all_materials(category="碳钢")
        r2 = fresh_db.get_all_materials(category="碳钢")
        assert r1 == r2
        # 不同分类的查询不应互相影响
        r3 = fresh_db.get_all_materials(category="铝合金")
        assert r3 != r1


# ==================== 批量导入优化测试 ====================

class TestBatchImport:
    """批量导入：executemany 性能优化。"""

    def test_import_normal_batch(self, fresh_db):
        """正常批量导入应全部成功。"""
        items = [
            {
                "name": f"BATCH_TEST_{i}",
                "density": 7.85, "shear_strength": 350,
                "elastic_modulus": 206000, "yield_strength": 245,
                "category": "测试批次",
            }
            for i in range(20)
        ]
        count = fresh_db.import_materials_from_json(items)
        assert count == 20

        # 验证实际写入
        all_materials = fresh_db.get_all_materials()
        names = {m["name"] for m in all_materials}
        for i in range(20):
            assert f"BATCH_TEST_{i}" in names

    def test_import_empty_list(self, fresh_db):
        """空列表导入应返回 0。"""
        assert fresh_db.import_materials_from_json([]) == 0

    def test_import_with_duplicates_fallback(self, fresh_db):
        """含重复项时退化为逐条插入，跳过重复。"""
        # 先插入一个 Q235A（默认材料库已有）
        items = [
            {"name": "Q235A", "density": 7.85, "category": "碳钢"},  # 已存在，会冲突
            {"name": "BATCH_DUP_NEW_1", "density": 7.85, "category": "测试"},
            {"name": "BATCH_DUP_NEW_2", "density": 7.85, "category": "测试"},
        ]
        count = fresh_db.import_materials_from_json(items)
        # 应跳过 Q235A，成功 2 条
        assert count == 2

    def test_import_performance_vs_naive(self, fresh_db):
        """性能对比：executemany 应比逐条 INSERT 快。

        本测试用 200 条数据，验证批量导入完成时间在合理范围内。
        （不直接对比逐条实现，避免测试不稳定）
        """
        items = [
            {
                "name": f"PERF_TEST_{i}",
                "density": 7.85, "shear_strength": 350,
                "elastic_modulus": 206000, "yield_strength": 245,
                "category": "性能测试",
            }
            for i in range(200)
        ]

        started = time.time()
        count = fresh_db.import_materials_from_json(items)
        duration = time.time() - started

        assert count == 200
        # 200 条批量导入应在 1 秒内完成（含事务提交）
        assert duration < 1.0, f"批量导入耗时 {duration:.2f}s 超过 1s 阈值"


# ==================== Paginator 通用分页测试 ====================

class TestPaginator:
    """Paginator 通用分页封装。"""

    @pytest.fixture
    def populated_conn(self, tmp_path):
        """返回填充了 25 条数据的临时数据库连接。"""
        db_path = tmp_path / "test_paginator.db"
        conn = sqlite3.connect(str(db_path))
        conn.execute("PRAGMA foreign_keys=ON")
        conn.row_factory = sqlite3.Row
        # 建表
        conn.execute("""
            CREATE TABLE test_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT
            )
        """)
        # 填充 25 条
        for i in range(25):
            conn.execute(
                "INSERT INTO test_items (name, category) VALUES (?, ?)",
                (f"item_{i}", "A" if i < 15 else "B"),
            )
        conn.commit()
        yield conn
        conn.close()

    def test_basic_pagination(self, populated_conn):
        """基本分页：返回正确数量与元数据。"""
        paginator = Paginator(
            conn=populated_conn,
            list_sql="SELECT id, name, category FROM test_items ORDER BY id",
            count_sql="SELECT COUNT(*) FROM test_items",
            page_size=10,
        )
        page = paginator.page(1)

        assert isinstance(page, Page)
        assert page.page == 1
        assert page.page_size == 10
        assert page.total == 25
        assert page.total_pages == 3
        assert len(page.items) == 10
        assert page.has_next is True
        assert page.has_prev is False

    def test_second_page(self, populated_conn):
        """第二页：正确偏移，has_prev 为 True。"""
        paginator = Paginator(
            conn=populated_conn,
            list_sql="SELECT id, name FROM test_items ORDER BY id",
            count_sql="SELECT COUNT(*) FROM test_items",
            page_size=10,
        )
        page = paginator.page(2)

        assert page.page == 2
        assert len(page.items) == 10
        assert page.items[0]["id"] == 11  # OFFSET 10
        assert page.has_prev is True
        assert page.has_next is True

    def test_last_page_partial(self, populated_conn):
        """最后一页：不足 page_size，has_next 为 False。"""
        paginator = Paginator(
            conn=populated_conn,
            list_sql="SELECT id FROM test_items ORDER BY id",
            count_sql="SELECT COUNT(*) FROM test_items",
            page_size=10,
        )
        page = paginator.page(3)

        assert page.page == 3
        assert len(page.items) == 5  # 25 - 20 = 5
        assert page.has_next is False
        assert page.has_prev is True

    def test_out_of_range_page_returns_empty(self, populated_conn):
        """超出范围的页码返回空 items（不抛错）。"""
        paginator = Paginator(
            conn=populated_conn,
            list_sql="SELECT id FROM test_items ORDER BY id",
            count_sql="SELECT COUNT(*) FROM test_items",
            page_size=10,
        )
        page = paginator.page(99)
        assert page.items == []
        assert page.has_next is False
        assert page.has_prev is True

    def test_filtered_pagination(self, populated_conn):
        """带 WHERE 条件的分页查询。"""
        paginator = Paginator(
            conn=populated_conn,
            list_sql="SELECT id, name FROM test_items WHERE category = ? ORDER BY id",
            count_sql="SELECT COUNT(*) FROM test_items WHERE category = ?",
            params=("A",),
            page_size=5,
        )
        page = paginator.page(1)

        assert page.total == 15  # category='A' 有 15 条
        assert page.total_pages == 3
        assert all(item["name"].startswith("item_") for item in page.items)

    def test_invalid_page_size_raises(self, populated_conn):
        """page_size <= 0 应抛错。"""
        with pytest.raises(ValueError, match="page_size 必须大于 0"):
            Paginator(
                conn=populated_conn,
                list_sql="SELECT 1",
                count_sql="SELECT 1",
                page_size=0,
            )

    def test_negative_page_treated_as_one(self, populated_conn):
        """页码 < 1 视为 1。"""
        paginator = Paginator(
            conn=populated_conn,
            list_sql="SELECT id FROM test_items ORDER BY id",
            count_sql="SELECT COUNT(*) FROM test_items",
            page_size=10,
        )
        page = paginator.page(-5)
        assert page.page == 1

    def test_iter_all_batches(self, populated_conn):
        """iter_all 迭代所有页，每页 page_size 条。"""
        paginator = Paginator(
            conn=populated_conn,
            list_sql="SELECT id FROM test_items ORDER BY id",
            count_sql="SELECT COUNT(*) FROM test_items",
            page_size=10,
        )
        all_items = []
        for batch in paginator.iter_all():
            all_items.extend(batch)

        assert len(all_items) == 25

    def test_paginate_convenience_function(self, populated_conn):
        """paginate 便捷函数：无需显式创建 Paginator。"""
        page = paginate(
            conn=populated_conn,
            list_sql="SELECT id FROM test_items ORDER BY id",
            count_sql="SELECT COUNT(*) FROM test_items",
            page=1,
            page_size=10,
        )
        assert page.total == 25
        assert len(page.items) == 10

    def test_page_to_dict(self, populated_conn):
        """Page.to_dict() 返回完整字段。"""
        paginator = Paginator(
            conn=populated_conn,
            list_sql="SELECT id FROM test_items ORDER BY id",
            count_sql="SELECT COUNT(*) FROM test_items",
            page_size=10,
        )
        d = paginator.page(1).to_dict()
        assert set(d.keys()) == {
            "items", "total", "page", "page_size",
            "total_pages", "has_next", "has_prev",
        }


# ==================== HistoryRepoMixin 分页增强测试 ====================

class TestHistoryPagination:
    """计算历史分页查询增强。"""

    def test_paged_returns_page_object(self, fresh_db):
        """get_calculation_history_paged 返回 Page 对象。"""
        # 填充 15 条记录
        for i in range(15):
            fresh_db.save_calculation(
                "PUNCH_FORCE",
                {"thickness": float(i), "perimeter": 100},
                {"force": 91.0 + i},
            )

        page = fresh_db.get_calculation_history_paged(
            calc_type=None, page=1, page_size=10
        )

        from core.pagination import Page
        assert isinstance(page, Page)
        assert page.total == 15
        assert page.total_pages == 2
        assert len(page.items) == 10
        assert page.has_next is True

        # JSON 字段应已解析
        for item in page.items:
            assert isinstance(item["input_params"], dict)
            assert isinstance(item["results"], dict)

    def test_paged_filtered_by_calc_type(self, fresh_db):
        """按 calc_type 过滤的分页查询。"""
        fresh_db.save_calculation("PUNCH_FORCE", {"t": 1}, {"f": 1})
        fresh_db.save_calculation("UNFOLD", {"t": 2}, {"f": 2})
        fresh_db.save_calculation("PUNCH_FORCE", {"t": 3}, {"f": 3})

        page = fresh_db.get_calculation_history_paged(
            calc_type="PUNCH_FORCE", page=1, page_size=10
        )
        assert page.total == 2
        assert all(item["calc_type"] == "PUNCH_FORCE" for item in page.items)

    def test_iter_all_history(self, fresh_db):
        """迭代器批量处理历史数据。"""
        for i in range(25):
            fresh_db.save_calculation("PUNCH_FORCE", {"i": i}, {"r": i})

        all_records = []
        for batch in fresh_db.get_calculation_history_iter(batch_size=10):
            all_records.extend(batch)

        assert len(all_records) == 25
        # 按 ASC 排序，第一条应为最早的
        assert all_records[0]["input_params"] == {"i": 0}


# ==================== DatabaseMaintenance 测试 ====================

class TestDatabaseMaintenance:
    """数据库维护任务测试。"""

    @pytest.fixture
    def maintained_conn(self, tmp_path):
        """返回带业务表的临时数据库连接。"""
        db_path = tmp_path / "test_maintenance.db"
        conn = sqlite3.connect(str(db_path))
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.row_factory = sqlite3.Row
        # 建立测试表
        conn.execute("""
            CREATE TABLE calculation_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                calc_type TEXT NOT NULL,
                input_params TEXT NOT NULL,
                results TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE schema_migrations (
                version INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                checksum TEXT NOT NULL,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        yield conn
        conn.close()

    def test_startup_maintenance_does_not_throw(self, maintained_conn):
        """启动维护不应抛错。"""
        from core.db_maintenance import run_startup_maintenance
        result = run_startup_maintenance(maintained_conn)
        assert result.duration_sec >= 0
        # WAL checkpoint 应已执行
        assert result.wal_checkpointed is True

    def test_full_maintenance_vacuum_threshold(self, maintained_conn):
        """阈值触发 VACUUM。"""
        from core.db_maintenance import DatabaseMaintenance

        # 阈值设为 0 强制 VACUUM
        m = DatabaseMaintenance(maintained_conn)
        result = m.run_full_maintenance(vacuum_threshold_mb=0, retention_days=0)

        assert result.vacuum_executed is True
        assert result.wal_checkpointed is True
        assert result.errors == []

    def test_full_maintenance_skip_vacuum_when_below_threshold(
        self, maintained_conn
    ):
        """低于阈值时跳过 VACUUM。"""
        from core.db_maintenance import DatabaseMaintenance

        m = DatabaseMaintenance(maintained_conn)
        # 阈值 1000MB，必然跳过
        result = m.run_full_maintenance(
            vacuum_threshold_mb=1000, retention_days=0
        )
        assert result.vacuum_executed is False

    def test_cleanup_expired_history(self, maintained_conn):
        """过期历史清理：删除超过保留期的记录。"""
        from core.db_maintenance import DatabaseMaintenance

        # 插入一条 100 天前的记录
        maintained_conn.execute(
            "INSERT INTO calculation_history (calc_type, input_params, results, created_at) "
            "VALUES (?, ?, ?, datetime('now', '-100 days'))",
            ("OLD", "{}", "{}"),
        )
        # 插入一条今天的新记录
        maintained_conn.execute(
            "INSERT INTO calculation_history (calc_type, input_params, results) "
            "VALUES (?, ?, ?)",
            ("NEW", "{}", "{}"),
        )
        maintained_conn.commit()

        m = DatabaseMaintenance(maintained_conn)
        # 保留 30 天
        result = m.run_full_maintenance(
            vacuum_threshold_mb=0, retention_days=30
        )

        assert "calculation_history" in result.rows_deleted
        assert result.rows_deleted["calculation_history"] == 1

        # 验证新记录仍在
        cnt = maintained_conn.execute(
            "SELECT COUNT(*) FROM calculation_history WHERE calc_type = 'NEW'"
        ).fetchone()[0]
        assert cnt == 1

    def test_get_db_stats(self, maintained_conn):
        """数据库统计信息。"""
        from core.db_maintenance import DatabaseMaintenance

        # 插入几条记录
        for i in range(5):
            maintained_conn.execute(
                "INSERT INTO calculation_history (calc_type, input_params, results) "
                "VALUES (?, ?, ?)",
                (f"TYPE_{i}", "{}", "{}"),
            )
        maintained_conn.commit()

        m = DatabaseMaintenance(maintained_conn)
        stats = m.get_db_stats()

        assert "db_size_mb" in stats
        assert stats["db_size_mb"] >= 0
        assert "calculation_history" in stats["tables"]
        assert stats["tables"]["calculation_history"] == 5
        assert "applied_migrations" in stats


# ==================== 配置项集成测试 ====================

class TestPerformanceConfig:
    """任务三配置项加入 config_manager。"""

    def test_cache_config_defaults(self):
        """缓存配置默认值正确。"""
        from core.config_manager import ConfigManager
        cm = ConfigManager()
        assert cm.get("cache.ttl_sec") == 300
        assert cm.get("cache.max_size") == 512
        assert cm.get("cache.enable_stats") is True

    def test_maintenance_config_defaults(self):
        """维护配置默认值正确。"""
        from core.config_manager import ConfigManager
        cm = ConfigManager()
        assert cm.get("maintenance.vacuum_threshold_mb") == 50
        assert cm.get("maintenance.history_retention_days") == 90
        assert cm.get("maintenance.auto_cleanup_enabled") is False

    def test_config_values_can_be_overridden(self):
        """配置项可被用户覆盖。"""
        from core.config_manager import ConfigManager
        cm = ConfigManager()
        cm.set("cache.ttl_sec", 600)
        cm.set("maintenance.vacuum_threshold_mb", 100)
        assert cm.get("cache.ttl_sec") == 600
        assert cm.get("maintenance.vacuum_threshold_mb") == 100
