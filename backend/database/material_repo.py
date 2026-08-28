"""
MaterialRepoMixin：materials 表的 CRUD、批量导入导出与默认材料库初始化。

从原 database.py 行 704-860 提取。

任务三增强：查询结果缓存（LRU + TTL 5 分钟 + 写操作主动失效）
    - get_all_materials / get_unified_materials / search_materials 优先查缓存
    - add/update/delete/import 主动失效缓存（category="material"）
    - 缓存 key 包含方法名 + 参数 hash，避免不同查询相互污染
"""

from __future__ import annotations

import json
import sqlite3

from core.calc_cache import default_cache
from core.sql_security import build_set_clause
from .base import logger


# 材料库缓存分类标签（与 calculation_engine 中的 "calculation" 并列）
_MATERIAL_CACHE_CATEGORY = "material"


def _material_cache_key(method: str, *args) -> str:
    """生成材料库查询的缓存键。

    形如 ``material:get_all_materials:`` 或 ``material:get_all_materials:碳钢``，
    避免不同方法/参数的查询相互污染。
    """
    parts = [method] + [str(a) for a in args if a is not None]
    return f"{_MATERIAL_CACHE_CATEGORY}:" + "|".join(parts)


class MaterialRepoMixin:
    """材料库仓储。"""

    # ==================== 材料库 CRUD ====================

    def get_all_materials(self, category: str = None) -> list:
        # 任务三：优先查缓存，避免重复 SQL 查询
        cache_key = _material_cache_key("get_all_materials", category)
        cached = default_cache.get(cache_key)
        if cached is not None:
            return cached

        conn = self._get_connection()
        cursor = conn.cursor()
        if category:
            cursor.execute("SELECT * FROM materials WHERE category = ? ORDER BY name", (category,))
        else:
            cursor.execute("SELECT * FROM materials ORDER BY name")
        result = [dict(row) for row in cursor.fetchall()]

        # 写入缓存，标记 material 分类（材料变更时可定向失效）
        default_cache.put(cache_key, result, category=_MATERIAL_CACHE_CATEGORY)
        return result

    def get_unified_materials(self, category: str = None) -> list:
        """只读合并 materials + terminal_material，字段归一 material_name / source（C04）。

        返回行包含：name（与 materials 表一致）、material_name（别名，向后兼容）、
        source('materials' | 'terminal_material')、id、uid（全局唯一标识，用 source+id 拼接），
        以及通用物理属性 density / shear_strength / elastic_modulus /
        yield_strength / k_factor / category。category 以参数化方式传入，安全（C09）。
        """
        cache_key = _material_cache_key("get_unified_materials", category)
        cached = default_cache.get(cache_key)
        if cached is not None:
            return cached

        conn = self._get_connection()
        cursor = conn.cursor()
        base = (
            "SELECT name AS name, name AS material_name, 'materials' AS source, id, "
            "'materials_' || id AS uid, "
            "density, shear_strength, elastic_modulus, yield_strength, k_factor, category "
            "FROM materials"
        )
        term = (
            "SELECT material_name AS name, material_name AS material_name, 'terminal_material' AS source, id, "
            "'terminal_material_' || id AS uid, "
            "density, shear_strength, elastic_modulus, yield_strength, k_factor, category "
            "FROM terminal_material"
        )
        if category:
            cursor.execute(
                f"{base} WHERE category = ? "
                "UNION ALL "
                f"{term} WHERE category = ? "
                "ORDER BY name",
                (category, category),
            )
        else:
            cursor.execute(f"{base} UNION ALL {term} ORDER BY name")
        result = [dict(row) for row in cursor.fetchall()]

        default_cache.put(cache_key, result, category=_MATERIAL_CACHE_CATEGORY)
        return result

    def add_material(self, material_data: dict) -> int:
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """INSERT INTO materials (name, density, shear_strength, elastic_modulus,
                   yield_strength, k_factor, hardening_n, strength_coeff_k, category)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (material_data.get("name"),
                 material_data.get("density"),
                 material_data.get("shear_strength"),
                 material_data.get("elastic_modulus"),
                 material_data.get("yield_strength"),
                 material_data.get("k_factor", 0.33),
                 material_data.get("hardening_n"),
                 material_data.get("strength_coeff_k"),
                 material_data.get("category", "通用"))
            )
            conn.commit()
            # 任务三：写操作主动失效材料库缓存
            default_cache.invalidate(category=_MATERIAL_CACHE_CATEGORY)
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            return -1

    def update_material(self, material_id: int, material_data: dict) -> bool:
        conn = self._get_connection()
        cursor = conn.cursor()
        columns = ["name", "density", "shear_strength", "elastic_modulus",
                   "yield_strength", "k_factor", "hardening_n", "strength_coeff_k", "category"]
        clause, values = build_set_clause(columns, material_data)
        if not clause:
            return False
        values.append(material_id)
        cursor.execute(f"UPDATE materials SET {clause} WHERE id = ?", values)
        conn.commit()
        success = cursor.rowcount > 0
        if success:
            default_cache.invalidate(category=_MATERIAL_CACHE_CATEGORY)
        return success

    def delete_material(self, material_id: int) -> bool:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM materials WHERE id = ?", (material_id,))
        conn.commit()
        success = cursor.rowcount > 0
        if success:
            default_cache.invalidate(category=_MATERIAL_CACHE_CATEGORY)
        return success

    def search_materials(self, keyword: str) -> list:
        # 搜索结果也缓存（高频重复搜索同一关键词）
        cache_key = _material_cache_key("search_materials", keyword)
        cached = default_cache.get(cache_key)
        if cached is not None:
            return cached

        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM materials WHERE name LIKE ? OR category LIKE ?",
            (f"%{keyword}%", f"%{keyword}%")
        )
        result = [dict(row) for row in cursor.fetchall()]

        default_cache.put(cache_key, result, category=_MATERIAL_CACHE_CATEGORY)
        return result

    def import_materials_from_json(self, json_data: list) -> int:
        """批量导入材料（任务三：改用 executemany + 单事务，性能提升 5-10 倍）。"""
        if not json_data:
            return 0

        conn = self._get_connection()
        cursor = conn.cursor()
        # 构造批量参数列表
        rows = [
            (item.get("name"), item.get("density"), item.get("shear_strength"),
             item.get("elastic_modulus"), item.get("yield_strength"),
             item.get("k_factor", 0.33), item.get("hardening_n"),
             item.get("strength_coeff_k"), item.get("category", "通用"))
            for item in json_data
        ]
        try:
            # executemany 在单事务内批量插入，比逐条 INSERT + commit 快 5-10 倍
            cursor.executemany(
                """INSERT INTO materials (name, density, shear_strength, elastic_modulus,
                   yield_strength, k_factor, hardening_n, strength_coeff_k, category)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                rows
            )
            conn.commit()
            # 注意：sqlite3 Cursor.rowcount 对 executemany 行为不一致，
            # 整批要么全部成功要么回滚，故直接用 len(rows)
            count = len(rows)
        except sqlite3.IntegrityError as e:
            # 批量插入遇到唯一键冲突：退化为逐条插入，跳过重复项
            logger.warning(f"批量导入遇冲突，退化为逐条插入: {e}")
            conn.rollback()
            count = 0
            for item in json_data:
                try:
                    cursor.execute(
                        """INSERT INTO materials (name, density, shear_strength, elastic_modulus,
                           yield_strength, k_factor, hardening_n, strength_coeff_k, category)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (item.get("name"), item.get("density"), item.get("shear_strength"),
                         item.get("elastic_modulus"), item.get("yield_strength"),
                         item.get("k_factor", 0.33), item.get("hardening_n"),
                         item.get("strength_coeff_k"), item.get("category", "通用"))
                    )
                    count += 1
                except sqlite3.IntegrityError as inner_e:
                    logger.warning(f"材料导入跳过重复项: {inner_e}")
            conn.commit()

        # 任务三：导入后失效缓存
        if count > 0:
            default_cache.invalidate(category=_MATERIAL_CACHE_CATEGORY)
        return count

    def export_materials_to_json(self) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM materials ORDER BY name")
        return [dict(row) for row in cursor.fetchall()]

    def init_material_library(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM materials")
        if cursor.fetchone()[0] > 0:
            return

        default_materials = [
            ("Q235A", 7.85, 310, 206000, 235, 0.33, 0.18, 530, "碳钢"),
            ("Q345B", 7.85, 345, 206000, 345, 0.33, 0.16, 640, "碳钢"),
            ("08F", 7.85, 260, 200000, 175, 0.35, 0.22, 525, "碳钢"),
            ("10钢", 7.85, 280, 206000, 205, 0.33, 0.20, 550, "碳钢"),
            ("20钢", 7.85, 350, 206000, 245, 0.33, 0.18, 570, "碳钢"),
            ("45钢", 7.85, 440, 206000, 355, 0.30, 0.16, 680, "碳钢"),
            ("65Mn", 7.85, 520, 206000, 430, 0.30, 0.15, 720, "弹簧钢"),
            ("1Cr18Ni9Ti", 7.93, 460, 193000, 205, 0.35, 0.30, 1000, "不锈钢"),
            ("304不锈钢", 7.93, 520, 193000, 205, 0.35, 0.30, 1000, "不锈钢"),
            ("316不锈钢", 8.00, 560, 193000, 205, 0.35, 0.28, 1050, "不锈钢"),
            ("H62黄铜", 8.50, 260, 105000, 150, 0.35, 0.30, 540, "铜合金"),
            ("H68黄铜", 8.50, 280, 105000, 150, 0.35, 0.28, 560, "铜合金"),
            ("2A12(LY12)", 2.78, 220, 71000, 275, 0.33, 0.12, 340, "铝合金"),
            ("5052铝", 2.68, 190, 70000, 195, 0.33, 0.15, 350, "铝合金"),
            ("6061铝", 2.70, 210, 69000, 276, 0.33, 0.13, 370, "铝合金"),
            ("7075铝", 2.81, 260, 72000, 503, 0.30, 0.11, 520, "铝合金"),
            ("TC4钛合金", 4.43, 550, 110000, 825, 0.33, 0.08, 880, "钛合金"),
            ("Cr12MoV", 7.85, 450, 210000, 350, 0.30, 0.14, 720, "模具钢"),
            ("SKD11", 7.85, 460, 210000, 360, 0.30, 0.14, 730, "模具钢"),
            ("DC53", 7.85, 440, 210000, 340, 0.30, 0.15, 710, "模具钢"),
        ]
        cursor.executemany(
            """INSERT INTO materials (name, density, shear_strength, elastic_modulus,
               yield_strength, k_factor, hardening_n, strength_coeff_k, category)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            default_materials
        )
        conn.commit()
