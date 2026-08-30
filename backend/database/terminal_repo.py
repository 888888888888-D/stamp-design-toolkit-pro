"""
TerminalRepoMixin：端子模块相关表的 CRUD 与默认库初始化。

涉及表：
    terminal_calc_history / terminal_material / terminal_defect_lib
    terminal_category / terminal_type_lib / electroplating_process

从原 database.py 行 996-1180 提取，方法签名与实现保持一致。
"""

from __future__ import annotations

import json
import sqlite3

from .base import logger


class TerminalRepoMixin:
    """端子模块仓储。"""

    # ==================== 端子模块 CRUD ====================

    def save_terminal_calc(self, terminal_type: str, calc_type: str,
                           input_params: dict, results: dict) -> int:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO terminal_calc_history (terminal_type, calc_type, input_params, results) VALUES (?, ?, ?, ?)",
            (terminal_type, calc_type,
             json.dumps(input_params, ensure_ascii=False),
             json.dumps(results, ensure_ascii=False))
        )
        conn.commit()
        return cursor.lastrowid

    def get_terminal_calc_history(self, terminal_type: str = None, limit: int = 50) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        if terminal_type:
            cursor.execute(
                "SELECT * FROM terminal_calc_history WHERE terminal_type = ? ORDER BY created_at DESC LIMIT ?",
                (terminal_type, limit)
            )
        else:
            cursor.execute(
                "SELECT * FROM terminal_calc_history ORDER BY created_at DESC LIMIT ?",
                (limit,)
            )
        rows = cursor.fetchall()
        result = []
        for row in rows:
            d = dict(row)
            d["input_params"] = self._safe_json_loads(d["input_params"], default={})  # 修正(P1-24)
            d["results"] = self._safe_json_loads(d["results"], default={})  # 修正(P1-24)
            result.append(d)
        return result

    def get_terminal_materials(self, category: str = None) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        if category:
            cursor.execute(
                "SELECT * FROM terminal_material WHERE category = ? ORDER BY material_code",
                (category,)
            )
        else:
            cursor.execute("SELECT * FROM terminal_material ORDER BY material_code")
        return [dict(row) for row in cursor.fetchall()]

    def get_terminal_defects(self, category: str = None) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        if category:
            cursor.execute(
                "SELECT * FROM terminal_defect_lib WHERE category = ? ORDER BY defect_name",
                (category,)
            )
        else:
            cursor.execute("SELECT * FROM terminal_defect_lib ORDER BY category, defect_name")
        rows = cursor.fetchall()
        result = []
        for row in rows:
            d = dict(row)
            d["causes"] = self._safe_json_loads(d["causes"], default={})  # 修正(P1-25)
            d["die_solution"] = self._safe_json_loads(d["die_solution"], default=[])  # 修正(P1-25)
            d["process_solution"] = self._safe_json_loads(d["process_solution"], default=[])  # 修正(P1-25)
            d["drawing_solution"] = self._safe_json_loads(d["drawing_solution"], default=[])  # 修正(P1-25)
            result.append(d)
        return result

    def search_terminal_defects(self, keyword: str) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM terminal_defect_lib WHERE defect_name LIKE ? OR phenomenon LIKE ? OR category LIKE ?",
            (f"%{keyword}%", f"%{keyword}%", f"%{keyword}%")
        )
        rows = cursor.fetchall()
        result = []
        for row in rows:
            d = dict(row)
            d["causes"] = self._safe_json_loads(d["causes"], default={})  # 修正(P1-25)
            d["die_solution"] = self._safe_json_loads(d["die_solution"], default=[])  # 修正(P1-25)
            d["process_solution"] = self._safe_json_loads(d["process_solution"], default=[])  # 修正(P1-25)
            d["drawing_solution"] = self._safe_json_loads(d["drawing_solution"], default=[])  # 修正(P1-25)
            result.append(d)
        return result

    def get_terminal_categories(self) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM terminal_category ORDER BY id")
        return [dict(row) for row in cursor.fetchall()]

    def get_terminal_types_by_category(self, category_id: int) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM terminal_type_lib WHERE category_id = ? ORDER BY id",
            (category_id,)
        )
        return [dict(row) for row in cursor.fetchall()]

    def get_plating_processes(self) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM electroplating_process ORDER BY id")
        return [dict(row) for row in cursor.fetchall()]

    def init_terminal_library(self):
        """初始化端子库数据（分类/材料/电镀工艺/缺陷知识）。"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM terminal_category")
        if cursor.fetchone()[0] > 0:
            return

        try:
            from core.terminal_data import (
                ELECTROPLATING_PROCESSES,
                TERMINAL_CATEGORIES,
                TERMINAL_DEFECT_KNOWLEDGE,
                TERMINAL_MATERIAL_LIBRARY,
            )

            for cat in TERMINAL_CATEGORIES:
                cursor.execute(
                    "INSERT INTO terminal_category (category_name, category_code, description, applications) VALUES (?, ?, ?, ?)",
                    (cat["name"], cat["code"], cat.get("description", ""),
                     json.dumps(cat.get("applications", []), ensure_ascii=False))
                )
                cat_id = cursor.lastrowid
                for child in cat.get("children", []):
                    cursor.execute(
                        "INSERT INTO terminal_type_lib (category_id, terminal_name, model_spec, structure_desc, core_params, typical_app, notes) VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (cat_id, child["name"], child.get("spec", ""),
                         child.get("structure", ""),
                         json.dumps(child.get("performance", {}), ensure_ascii=False),
                         child.get("material", ""),
                         json.dumps(child.get("die_key_points", []), ensure_ascii=False))
                    )

            for code, mat in TERMINAL_MATERIAL_LIBRARY.items():
                cursor.execute(
                    """INSERT INTO terminal_material
                       (material_code, material_name, density, shear_strength, elastic_modulus,
                        yield_strength, tensile_strength, k_factor, springback_coefficient,
                        hardness, conductivity, elongation, category, price_per_kg, applications, feature)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (code, mat["name"], mat["density"], mat["shear_strength"],
                     mat["elastic_modulus"], mat["yield_strength"], mat.get("tensile_strength", 0),
                     mat["k_factor"], mat["springback_coefficient"],
                     mat["hardness"], mat["conductivity"], mat["elongation"],
                     mat["category"], mat["price_per_kg"],
                     json.dumps(mat.get("applications", []), ensure_ascii=False),
                     mat.get("feature", ""))
                )

            for key, proc in ELECTROPLATING_PROCESSES.items():
                cursor.execute(
                    """INSERT INTO electroplating_process
                       (process_name, plating_material, typical_thickness, contact_resistance,
                        temperature_range, corrosion_resistance, solderability, cost_per_sqm_um, applications, standard)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (proc["name"], proc["material"], proc["typical_thickness"],
                     proc["contact_resistance"], proc["temperature_range"],
                     proc["corrosion_resistance"], proc["solderability"],
                     proc["cost_per_sqm_um"],
                     json.dumps(proc.get("applications", []), ensure_ascii=False),
                     proc.get("standard", ""))
                )

            for key, defect in TERMINAL_DEFECT_KNOWLEDGE.items():
                cursor.execute(
                    """INSERT INTO terminal_defect_lib
                       (defect_name, category, phenomenon, causes, die_solution, process_solution, drawing_solution)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (defect["name"], defect["category"], defect["phenomenon"],
                     json.dumps(defect.get("causes", {}), ensure_ascii=False),
                     json.dumps(defect.get("die_solution", []), ensure_ascii=False),
                     json.dumps(defect.get("process_solution", []), ensure_ascii=False),
                     json.dumps(defect.get("drawing_solution", []), ensure_ascii=False))
                )

            conn.commit()
        except Exception as e:
            logger.warning(f"端子库初始化失败: {e}")

    def enrich_terminal_library_v2(self) -> dict:
        """v2 升级：补全端子库新字段（terminal_id/national_code/process_route 等）+ 新增端子类型。

        在 v003 迁移应用后调用。幂等：多次调用安全。

        升级内容：
            1. 确保新增大类 harness_connector 写入 terminal_category
            2. 按 child["id"] upsert terminal_type_lib（已存在则 UPDATE 新字段，不存在则 INSERT）
            3. 同步写入 terminal_process_route 表（4 种工艺路线）

        Returns:
            升级统计字典 {
                "categories_added": int,      # 新增大类数
                "terminals_inserted": int,    # 新增端子数
                "terminals_updated": int,     # 更新端子数
                "process_routes_upserted": int,  # 工艺路线写入数
                "skipped": str,               # 跳过原因（如 v003 未应用）
            }
        """
        stats = {
            "categories_added": 0,
            "terminals_inserted": 0,
            "terminals_updated": 0,
            "process_routes_upserted": 0,
            "skipped": "",
        }

        # 前置检查：terminal_type_lib 必须已含 terminal_id 列（v003 已应用）
        existing_cols = self._get_table_columns("terminal_type_lib")
        if "terminal_id" not in existing_cols:
            stats["skipped"] = "v003 迁移未应用，terminal_type_lib 缺少 terminal_id 列"
            logger.warning(stats["skipped"])
            return stats

        try:
            from core.terminal_data import (
                TERMINAL_CATEGORIES,
                TERMINAL_PROCESS_ROUTES,
            )
        except ImportError as e:
            stats["skipped"] = f"无法导入 core.terminal_data: {e}"
            logger.error(stats["skipped"])
            return stats

        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # 1. 确保所有大类存在（按 category_code upsert）
            for cat in TERMINAL_CATEGORIES:
                cursor.execute(
                    "SELECT id FROM terminal_category WHERE category_code = ?",
                    (cat["code"],),
                )
                row = cursor.fetchone()
                if row is None:
                    cursor.execute(
                        "INSERT INTO terminal_category "
                        "(category_name, category_code, description, applications) "
                        "VALUES (?, ?, ?, ?)",
                        (cat["name"], cat["code"], cat.get("description", ""),
                         json.dumps(cat.get("applications", []), ensure_ascii=False)),
                    )
                    stats["categories_added"] += 1

            # 2. 按 terminal_id upsert 端子类型
            for cat in TERMINAL_CATEGORIES:
                cursor.execute(
                    "SELECT id FROM terminal_category WHERE category_code = ?",
                    (cat["code"],),
                )
                row = cursor.fetchone()
                if row is None:
                    continue
                cat_id = row[0]

                for child in cat.get("children", []):
                    terminal_id = child.get("id", "")
                    if not terminal_id:
                        continue

                    # 写入新字段（JSON 序列化数组/字典字段）
                    app_scene = child.get("app_scene", [])
                    alias = child.get("alias", [])
                    sub_types = child.get("sub_types", [])
                    max_temp = child.get("performance", {}).get("max_temp") or child.get("max_temp")

                    cursor.execute(
                        "SELECT id FROM terminal_type_lib WHERE terminal_id = ?",
                        (terminal_id,),
                    )
                    existing = cursor.fetchone()

                    if existing is None:
                        # 兼容旧库：可能存在 terminal_name 匹配但 terminal_id 为 NULL 的记录
                        cursor.execute(
                            "SELECT id FROM terminal_type_lib WHERE terminal_name = ? AND (terminal_id IS NULL OR terminal_id = '')",
                            (child["name"],),
                        )
                        legacy = cursor.fetchone()
                        if legacy is not None:
                            # 升级旧记录：补 terminal_id 和新字段
                            cursor.execute(
                                "UPDATE terminal_type_lib SET "
                                "terminal_id=?, category_id=?, national_code=?, process_route=?, "
                                "sub_group=?, app_scene=?, ip_rating=?, max_temp=?, alias=?, sub_types=? "
                                "WHERE id=?",
                                (terminal_id, cat_id, child.get("national_code", ""),
                                 child.get("process_route", ""), child.get("sub_group", ""),
                                 json.dumps(app_scene, ensure_ascii=False),
                                 child.get("ip_rating", ""), max_temp,
                                 json.dumps(alias, ensure_ascii=False),
                                 json.dumps(sub_types, ensure_ascii=False),
                                 legacy[0]),
                            )
                            stats["terminals_updated"] += 1
                        else:
                            # 新增端子类型
                            cursor.execute(
                                "INSERT INTO terminal_type_lib "
                                "(category_id, terminal_name, model_spec, structure_desc, core_params, "
                                "typical_app, notes, terminal_id, national_code, process_route, "
                                "sub_group, app_scene, ip_rating, max_temp, alias, sub_types) "
                                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                                (cat_id, child["name"], child.get("spec", ""),
                                 child.get("structure", ""),
                                 json.dumps(child.get("performance", {}), ensure_ascii=False),
                                 child.get("material", ""),
                                 json.dumps(child.get("die_key_points", []), ensure_ascii=False),
                                 terminal_id, child.get("national_code", ""),
                                 child.get("process_route", ""), child.get("sub_group", ""),
                                 json.dumps(app_scene, ensure_ascii=False),
                                 child.get("ip_rating", ""), max_temp,
                                 json.dumps(alias, ensure_ascii=False),
                                 json.dumps(sub_types, ensure_ascii=False)),
                            )
                            stats["terminals_inserted"] += 1
                    else:
                        # 已存在 terminal_id：UPDATE 新字段
                        cursor.execute(
                            "UPDATE terminal_type_lib SET "
                            "category_id=?, national_code=?, process_route=?, sub_group=?, "
                            "app_scene=?, ip_rating=?, max_temp=?, alias=?, sub_types=? "
                            "WHERE terminal_id=?",
                            (cat_id, child.get("national_code", ""),
                             child.get("process_route", ""), child.get("sub_group", ""),
                             json.dumps(app_scene, ensure_ascii=False),
                             child.get("ip_rating", ""), max_temp,
                             json.dumps(alias, ensure_ascii=False),
                             json.dumps(sub_types, ensure_ascii=False),
                             terminal_id),
                        )
                        stats["terminals_updated"] += 1

            # 3. 写入工艺路线表（幂等 upsert）
            process_route_cols = self._get_table_columns("terminal_process_route")
            if process_route_cols:
                for route_code, route in TERMINAL_PROCESS_ROUTES.items():
                    applicable_ids = route.get("applicable_terminal_ids", [])
                    applicable_sgs = route.get("applicable_sub_groups", [])
                    required_eq = route.get("required_equipment", [])
                    cursor.execute(
                        "SELECT id FROM terminal_process_route WHERE route_code = ?",
                        (route_code,),
                    )
                    if cursor.fetchone() is None:
                        cursor.execute(
                            "INSERT INTO terminal_process_route "
                            "(route_code, route_name, full_name, applicable_sub_groups, "
                            "required_equipment, die_type, typical_takt, feature, applicable_terminal_ids) "
                            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                            (route_code, route.get("name", ""), route.get("full_name", ""),
                             json.dumps(applicable_sgs, ensure_ascii=False),
                             json.dumps(required_eq, ensure_ascii=False),
                             route.get("die_type", ""), route.get("typical_takt", ""),
                             route.get("feature", ""),
                             json.dumps(applicable_ids, ensure_ascii=False)),
                        )
                    else:
                        cursor.execute(
                            "UPDATE terminal_process_route SET "
                            "route_name=?, full_name=?, applicable_sub_groups=?, "
                            "required_equipment=?, die_type=?, typical_takt=?, feature=?, "
                            "applicable_terminal_ids=? WHERE route_code=?",
                            (route.get("name", ""), route.get("full_name", ""),
                             json.dumps(applicable_sgs, ensure_ascii=False),
                             json.dumps(required_eq, ensure_ascii=False),
                             route.get("die_type", ""), route.get("typical_takt", ""),
                             route.get("feature", ""),
                             json.dumps(applicable_ids, ensure_ascii=False),
                             route_code),
                        )
                    stats["process_routes_upserted"] += 1

            conn.commit()
            logger.info(
                f"端子库 v2 升级完成: 新增大类 {stats['categories_added']}，"
                f"新增端子 {stats['terminals_inserted']}，"
                f"更新端子 {stats['terminals_updated']}，"
                f"工艺路线 {stats['process_routes_upserted']}"
            )
        except Exception as e:
            conn.rollback()
            stats["skipped"] = f"v2 升级失败: {e}"
            logger.exception(f"端子库 v2 升级失败: {e}")

        return stats

    def _get_table_columns(self, table_name: str) -> list[str]:
        """获取指定表的列名列表（安全包装）。"""
        try:
            conn = self._get_connection()
            cursor = conn.execute(f"PRAGMA table_info({table_name})")
            return [row[1] for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logger.debug(f"获取表 {table_name} 列信息失败: {e}")
            return []
