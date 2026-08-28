#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Database CRUD 单元测试。

覆盖范围（P0）:
    - calculation_history: save / get / count / delete / clear / statistics
    - materials: add / get / update / delete / search / import / export
    - springs: get / search / add / delete
    - chat_messages: save / get_history / sessions / delete_session
    - 错误处理: 重复唯一键、不存在 ID 删除、空表查询
"""

from __future__ import annotations

import json

import pytest


# ==================== calculation_history ====================

class TestCalculationHistory:
    """计算历史记录 CRUD。"""

    def test_save_and_get_returns_record(self, fresh_db):
        """保存后查询应返回包含输入参数和结果的记录。"""
        rec_id = fresh_db.save_calculation(
            "PUNCH_FORCE",
            {"thickness": 2.0, "perimeter": 100},
            {"force": 91.0},
        )
        assert isinstance(rec_id, int)
        assert rec_id > 0

        history = fresh_db.get_calculation_history(limit=10)
        assert len(history) >= 1
        latest = history[0]
        assert latest["id"] == rec_id
        assert latest["calc_type"] == "PUNCH_FORCE"
        assert latest["input_params"]["thickness"] == 2.0
        assert latest["results"]["force"] == 91.0

    def test_get_history_filtered_by_calc_type(self, fresh_db):
        """按 calc_type 过滤应只返回匹配类型。"""
        fresh_db.save_calculation("A", {}, {"v": 1})
        fresh_db.save_calculation("B", {}, {"v": 2})
        fresh_db.save_calculation("A", {}, {"v": 3})

        a_records = fresh_db.get_calculation_history(calc_type="A", limit=50)
        assert all(r["calc_type"] == "A" for r in a_records)
        assert len(a_records) == 2

    def test_get_history_respects_limit_and_offset(self, fresh_db):
        """limit/offset 分页应正确生效。"""
        for i in range(5):
            fresh_db.save_calculation("PAGE", {"i": i}, {})

        page1 = fresh_db.get_calculation_history(calc_type="PAGE", limit=2, offset=0)
        page2 = fresh_db.get_calculation_history(calc_type="PAGE", limit=2, offset=2)

        assert len(page1) == 2
        assert len(page2) == 2
        # 不重叠
        ids_p1 = {r["id"] for r in page1}
        ids_p2 = {r["id"] for r in page2}
        assert ids_p1.isdisjoint(ids_p2)

    def test_count_total_and_by_type(self, fresh_db):
        """count 应统计全部及按类型。"""
        fresh_db.save_calculation("X", {}, {})
        fresh_db.save_calculation("X", {}, {})
        fresh_db.save_calculation("Y", {}, {})

        assert fresh_db.get_calculation_count() == 3
        assert fresh_db.get_calculation_count(calc_type="X") == 2
        assert fresh_db.get_calculation_count(calc_type="Y") == 1
        assert fresh_db.get_calculation_count(calc_type="Z") == 0

    def test_delete_existing_record(self, fresh_db):
        """删除已存在记录返回 True。"""
        rec_id = fresh_db.save_calculation("DEL", {}, {})
        assert fresh_db.delete_calculation(rec_id) is True
        # 二次删除应返回 False
        assert fresh_db.delete_calculation(rec_id) is False

    def test_delete_nonexistent_returns_false(self, fresh_db):
        """删除不存在的 ID 返回 False，不抛异常。"""
        assert fresh_db.delete_calculation(999999) is False

    def test_clear_history_by_type(self, fresh_db):
        """clear_history(calc_type) 仅清除指定类型。"""
        fresh_db.save_calculation("KEEP", {}, {})
        fresh_db.save_calculation("DEL", {}, {})
        fresh_db.save_calculation("DEL", {}, {})

        deleted = fresh_db.clear_history("DEL")
        assert deleted == 2
        assert fresh_db.get_calculation_count() == 1
        assert fresh_db.get_calculation_count("KEEP") == 1

    def test_clear_history_all(self, fresh_db):
        """不带参数 clear_history 清空全部。"""
        fresh_db.save_calculation("A", {}, {})
        fresh_db.save_calculation("B", {}, {})
        deleted = fresh_db.clear_history()
        assert deleted == 2
        assert fresh_db.get_calculation_count() == 0

    def test_statistics_contains_by_type_and_active_days(self, fresh_db):
        """statistics 返回 total_count / by_type / active_days 三个键。"""
        fresh_db.save_calculation("STAT", {}, {})
        stats = fresh_db.get_calc_statistics()
        assert stats["total_count"] >= 1
        assert "STAT" in stats["by_type"]
        assert stats["by_type"]["STAT"] >= 1
        assert stats["active_days"] >= 1


# ==================== materials ====================

class TestMaterialsCRUD:
    """材料库 CRUD。"""

    def test_add_and_get_all_materials(self, fresh_db, sample_material):
        """新增后查询应能找到该材料。"""
        mid = fresh_db.add_material(sample_material)
        assert mid > 0

        materials = fresh_db.get_all_materials()
        names = [m["name"] for m in materials]
        assert "TEST_Q235A" in names

    def test_add_duplicate_returns_negative_one(self, fresh_db, sample_material):
        """重复 name 因 UNIQUE 约束返回 -1。"""
        assert fresh_db.add_material(sample_material) > 0
        # 同名再插入
        assert fresh_db.add_material(sample_material) == -1

    def test_get_all_materials_filtered_by_category(self, fresh_db, sample_material_factory):
        """category 过滤应只返回匹配项。

        注：init_database 默认注入 Q235A/Q345B/08F 等均为 '碳钢' 分类，
        为避免与默认数据冲突，本测试使用非默认分类 'special_test_xxx'。
        """
        fresh_db.add_material(sample_material_factory("A", category="special_test_steel"))
        fresh_db.add_material(sample_material_factory("B", category="special_test_alu"))

        steel = fresh_db.get_all_materials(category="special_test_steel")
        alu = fresh_db.get_all_materials(category="special_test_alu")
        assert all(m["category"] == "special_test_steel" for m in steel)
        assert all(m["category"] == "special_test_alu" for m in alu)
        assert len(steel) == 1 and len(alu) == 1

    def test_update_material_success(self, fresh_db, sample_material):
        """update_material 应修改字段并返回 True。"""
        mid = fresh_db.add_material(sample_material)
        ok = fresh_db.update_material(mid, {"shear_strength": 999, "yield_strength": 888})
        assert ok is True

        materials = fresh_db.get_all_materials()
        updated = next(m for m in materials if m["id"] == mid)
        assert updated["shear_strength"] == 999
        assert updated["yield_strength"] == 888

    def test_update_nonexistent_returns_false(self, fresh_db):
        """更新不存在的 ID 返回 False。"""
        assert fresh_db.update_material(999999, {"shear_strength": 999}) is False

    def test_delete_material(self, fresh_db, sample_material):
        """删除已存在材料返回 True，二次删除返回 False。"""
        mid = fresh_db.add_material(sample_material)
        assert fresh_db.delete_material(mid) is True
        assert fresh_db.delete_material(mid) is False

    def test_search_materials_by_name_keyword(self, fresh_db, sample_material_factory):
        """按 name 关键字模糊搜索应命中。"""
        fresh_db.add_material(sample_material_factory("STEEL_01"))
        fresh_db.add_material(sample_material_factory("ALU_02"))

        results = fresh_db.search_materials("STEEL")
        assert len(results) == 1
        assert "STEEL" in results[0]["name"]

    def test_search_materials_by_category_keyword(self, fresh_db, sample_material_factory):
        """按 category 关键字搜索应命中。"""
        fresh_db.add_material(sample_material_factory("X", category="特殊合金"))
        results = fresh_db.search_materials("特殊")
        assert len(results) == 1
        assert results[0]["category"] == "特殊合金"

    def test_import_materials_from_json(self, fresh_db, sample_material_factory):
        """批量导入应返回成功条数，跳过重复项。"""
        batch = [
            sample_material_factory("IMP1"),
            sample_material_factory("IMP2"),
            sample_material_factory("IMP1"),  # 重复，跳过
        ]
        count = fresh_db.import_materials_from_json(batch)
        assert count == 2

    def test_export_materials_to_json(self, fresh_db, sample_material_factory):
        """导出应返回 list 且每项可序列化为 dict。"""
        fresh_db.add_material(sample_material_factory("EXP"))
        exported = fresh_db.export_materials_to_json()
        assert isinstance(exported, list)
        assert any(m["name"] == "TEST_MAT_EXP" for m in exported)
        # 验证可 JSON 序列化
        json.dumps(exported, ensure_ascii=False)


# ==================== springs ====================

class TestSpringsCRUD:
    """弹簧库 CRUD。"""

    def test_get_springs_returns_list(self, fresh_db):
        """init_database 已注入默认弹簧，应返回非空 list。"""
        springs = fresh_db.get_springs()
        assert isinstance(springs, list)
        assert len(springs) > 0

    def test_add_and_search_spring(self, fresh_db):
        """新增弹簧后按关键字应能搜到。"""
        sid = fresh_db.add_spring({
            "wire_dia": 4.0, "outer_dia": 20.0, "free_len": 50.0,
            "stiffness": 25.0, "max_load": 800.0, "description": "测试弹簧 SPEC_X",
        })
        assert sid > 0

        results = fresh_db.search_springs("SPEC_X")
        assert len(results) == 1
        assert results[0]["description"] == "测试弹簧 SPEC_X"

    def test_delete_spring(self, fresh_db):
        """删除已存在弹簧返回 True。"""
        sid = fresh_db.add_spring({
            "wire_dia": 3.0, "outer_dia": 15.0, "free_len": 40.0,
            "stiffness": 30.0, "max_load": 500.0, "description": "tmp",
        })
        assert fresh_db.delete_spring(sid) is True
        assert fresh_db.delete_spring(sid) is False


# ==================== chat_messages ====================

class TestChatCRUD:
    """聊天会话与消息 CRUD。"""

    def test_save_and_get_chat_history(self, fresh_db):
        """保存消息后按 session_id 查询应返回对应记录。"""
        sid = "test_session_001"
        fresh_db.save_chat_message(sid, "user", "你好")
        fresh_db.save_chat_message(sid, "assistant", "你好，有什么可以帮你？")

        history = fresh_db.get_chat_history(sid)
        assert len(history) == 2
        assert history[0]["role"] == "user"
        assert history[1]["role"] == "assistant"

    def test_get_chat_sessions_lists_all(self, fresh_db):
        """get_chat_sessions 应返回所有会话。

        注：save_chat_message 只插入消息，不创建 session 行。
        需要先调用 create_chat_session 才能在 chat_sessions 表中登记。
        """
        fresh_db.create_chat_session("s1", "First")
        fresh_db.create_chat_session("s2", "Second")
        sessions = fresh_db.get_chat_sessions()
        session_ids = {s["id"] for s in sessions}
        assert "s1" in session_ids and "s2" in session_ids

    def test_delete_chat_session_cascades_messages(self, fresh_db):
        """删除会话后，对应消息也应被清除。"""
        sid = "test_session_del"
        fresh_db.create_chat_session(sid, "To delete")
        fresh_db.save_chat_message(sid, "user", "to be deleted")
        assert fresh_db.delete_chat_session(sid) is True

        # 消息应已被级联删除
        history = fresh_db.get_chat_history(sid)
        assert len(history) == 0


# ==================== 错误处理与边界值 ====================

class TestDatabaseEdgeCases:
    """数据库边界与异常场景。"""

    def test_save_calculation_with_empty_dicts(self, fresh_db):
        """空 dict 作为 input_params/results 也能正确保存与序列化。"""
        rec_id = fresh_db.save_calculation("EMPTY", {}, {})
        assert rec_id > 0
        history = fresh_db.get_calculation_history(calc_type="EMPTY", limit=1)
        assert history[0]["input_params"] == {}
        assert history[0]["results"] == {}

    def test_save_calculation_with_unicode(self, fresh_db):
        """中文/特殊字符应正确保存（UTF-8）。"""
        rec_id = fresh_db.save_calculation(
            "中文测试",
            {"材料": "304不锈钢", "备注": "特殊字符 \"引号\""},
            {"结果": "成功 ✅"},
        )
        history = fresh_db.get_calculation_history(calc_type="中文测试", limit=1)
        assert history[0]["input_params"]["材料"] == "304不锈钢"
        assert history[0]["results"]["结果"] == "成功 ✅"

    def test_get_history_empty_returns_empty_list(self, fresh_db):
        """空表查询应返回 []，而非 None。"""
        assert fresh_db.get_calculation_history() == []
        assert fresh_db.get_calculation_history(calc_type="NOT_EXISTS") == []

    def test_get_calc_statistics_empty(self, fresh_db):
        """空表 statistics 应返回零计数且不抛异常。"""
        stats = fresh_db.get_calc_statistics()
        assert stats["total_count"] == 0
        assert stats["by_type"] == {}
        assert stats["active_days"] == 0
