#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bug 修复回归测试。

锁定 2026-08-29 一轮修复的关键行为，防止回退：
    P0-1  validate_drawing_file 不再因函数内 import os 抛 UnboundLocalError
    P0-3  智能端点对非法数值参数返回 400（而非 500）
    P0-4  clear_chat_history 空会话 ID 不触发全表删除
    新增  _tool_get_standard 接入手册知识库，返回真实查询结果
    新增  安规接地端子计算结果包含导电率

锁定 2026-08-30 修复：
    新增  SystemService 备份/恢复与 BackupManager 方法契约对齐
    新增  3D 模型下载端点拒绝路径穿越（含反斜杠变体）
"""

from __future__ import annotations

import pytest

# ==================== P0-1：validate_drawing_file ====================

class TestValidateDrawingFile:
    """修复前：函数体内 `import os` 使 os 成为局部名，首次调用必抛
    UnboundLocalError，文件校验功能完全不可用。"""

    @pytest.fixture
    def manager(self):
        from backend.drawing_manager import DrawingManager
        return DrawingManager()

    def test_nonexistent_path_returns_false_not_raises(self, manager):
        """不存在的路径应返回 (False, 提示) 而不是抛异常。"""
        ok, msg = manager.validate_drawing_file("Z:/不存在/ bogus_file.dxf")
        assert ok is False
        assert "不存在" in msg

    def test_valid_file_passes(self, manager, tmp_path):
        """存在的有效文件应校验通过（修复前此调用必崩）。"""
        f = tmp_path / "part.dxf"
        f.write_text("0\nSECTION\n", encoding="ascii")
        ok, msg = manager.validate_drawing_file(str(f))
        assert ok is True

    def test_unsupported_ext_rejected(self, manager, tmp_path):
        f = tmp_path / "part.exe"
        f.write_text("x", encoding="ascii")
        ok, msg = manager.validate_drawing_file(str(f))
        assert ok is False
        assert "不支持" in msg


# ==================== P0-3：智能端点参数校验 ====================

class TestSmartParamValidation:
    """修复前：裸 int()/float() 转换，非法输入直接 500。"""

    @pytest.fixture
    def client(self, fresh_db):
        from webapp import create_app
        app = create_app()
        return app.test_client()

    @pytest.mark.parametrize("path", [
        "/api/smart/similar-history?limit=abc",
        "/api/smart/statistics-insights?days=xyz",
        "/api/smart/recommend-die-steel?quantity=bad",
    ])
    def test_invalid_numeric_params_return_400(self, client, path):
        resp = client.get(path)
        assert resp.status_code == 400, f"{path} 应返回 400，实际 {resp.status_code}"
        body = resp.get_json(silent=True) or {}
        assert body.get("success") is False

    def test_valid_params_still_work(self, client):
        resp = client.get("/api/smart/similar-history?limit=5")
        assert resp.status_code == 200


# ==================== P0-4：聊天记录删除安全 ====================

class TestChatHistoryDeleteSafety:
    """修复前：clear_chat_history(None) 会 DELETE FROM chat_messages 全表清空。"""

    def _seed(self, db):
        db.save_chat_message("s1", "user", "你好")
        db.save_chat_message("s1", "assistant", "你好，有什么可以帮你？")
        db.save_chat_message("s2", "user", "另一个会话")

    def test_empty_session_id_is_noop(self, fresh_db):
        """空会话 ID 必须是空操作，绝不能清空全表。"""
        self._seed(fresh_db)
        assert fresh_db.clear_chat_history("") == 0
        assert fresh_db.clear_chat_history(None) == 0
        assert len(fresh_db.get_chat_history("s1")) == 2
        assert len(fresh_db.get_chat_history("s2")) == 1

    def test_clear_specific_session_only(self, fresh_db):
        """删除指定会话不影响其他会话。"""
        self._seed(fresh_db)
        assert fresh_db.clear_chat_history("s1") == 2
        assert fresh_db.get_chat_history("s1") == []
        assert len(fresh_db.get_chat_history("s2")) == 1

    def test_clear_all_requires_explicit_call(self, fresh_db):
        """全表清空必须走显式命名的 clear_all_chat_history。"""
        self._seed(fresh_db)
        assert fresh_db.clear_all_chat_history() == 3
        assert fresh_db.get_chat_history("s2") == []


# ==================== 新增：get_standard 工具接入手册知识库 ====================

class TestGetStandardTool:
    """修复前：_tool_get_standard 建了 HandbookKnowledge 实例却返回占位文案。"""

    @pytest.fixture
    def dispatcher(self):
        from backend.ai_workbench import ToolDispatcher
        return ToolDispatcher()

    def _call(self, dispatcher, standard_type, query):
        # 通过注册表拿到处理器直接调用（不依赖 LLM 循环）
        handler = dispatcher._tools["get_standard"]["handler"] \
            if isinstance(dispatcher._tools.get("get_standard"), dict) \
            else dispatcher._tools["get_standard"]
        return handler(standard_type=standard_type, query=query)

    def test_die_steel_query_returns_real_data(self, dispatcher):
        result = self._call(dispatcher, "die_steel", "SKD11")
        data = result["data"]
        assert isinstance(data, dict), f"应返回真实模具钢数据，实际: {data}"

    def test_press_params_query_returns_data(self, dispatcher):
        result = self._call(dispatcher, "press", "")
        assert isinstance(result["data"], dict)

    def test_unknown_type_falls_back_gracefully(self, dispatcher):
        result = self._call(dispatcher, "完全未知的类型", "")
        assert isinstance(result["data"], str)  # 占位文案兜底


# ==================== 新增：安规接地端子返回导电率 ====================

class TestGroundTerminalConductivity:
    """calc_safety_ground_terminal 此前计算了 conductivity 却未返回。"""

    def test_result_contains_conductivity(self):
        from backend.calculation.engine import TerminalCalculationEngine
        engine = TerminalCalculationEngine()
        result = engine.calc_safety_ground_terminal("C5191", 1.0, contact_area=50)
        assert "conductivity" in result
        assert result["conductivity"] > 0


# ==================== 新增：备份/恢复服务层契约对齐 ====================

class TestBackupServiceContract:
    """修复前：SystemService 用 hasattr(manager, "backup"/"restore") 守卫，
    而 BackupManager 实际方法名是 create_backup/restore_backup，
    /api/system/backup 与 /restore 因此永久静默失败。"""

    def test_real_manager_exposes_guarded_methods(self):
        """服务层守卫的每个方法必须在真实 BackupManager 上存在。"""
        from backend.backup_manager import BackupManager
        for name in ("create_backup", "restore_backup", "list_backups", "delete_backup"):
            assert hasattr(BackupManager, name), \
                f"BackupManager 缺少 {name}，服务层守卫将退化为静默失败"

    @pytest.fixture
    def service_with_fake(self):
        from app.services.system_service import SystemService

        class _FakeBackupManager:
            def __init__(self):
                self.calls = []

            def create_backup(self, description=""):
                self.calls.append("create_backup")
                return {"id": 1, "backup_path": "/backups/backup_x.db"}

            def restore_backup(self, backup_path):
                self.calls.append(("restore_backup", backup_path))
                return {"backup_path": backup_path, "restored_to": "db"}

        svc = SystemService()
        fake = _FakeBackupManager()
        svc._backup_mgr = fake
        return svc, fake

    def test_backup_returns_path(self, service_with_fake):
        svc, fake = service_with_fake
        assert svc.backup() == "/backups/backup_x.db"
        assert fake.calls == ["create_backup"]

    def test_restore_returns_true(self, service_with_fake):
        svc, _ = service_with_fake
        assert svc.restore("/backups/backup_x.db") is True

    def test_error_dict_maps_to_failure(self):
        from app.services.system_service import SystemService

        class _FailingManager:
            def create_backup(self, description=""):
                return {"error": "数据库文件不存在"}

            def restore_backup(self, backup_path):
                return {"error": "备份文件不存在"}

        svc = SystemService()
        svc._backup_mgr = _FailingManager()
        assert svc.backup() is None
        assert svc.restore("/backups/x.db") is False


# ==================== 新增：3D 下载路径穿越防护 ====================

class TestStamping3DDownloadTraversal:
    """修复前：/api/stamping-3d/download/<filename> 直接 os.path.join，
    Windows 下 ..%5C 形式的反斜杠遍历可逃出导出目录读取任意文件。"""

    @pytest.fixture
    def client(self, fresh_db):
        from webapp import create_app
        return create_app().test_client()

    @pytest.mark.parametrize("payload", [
        "..%5C..%5C..%5Cconfig.json",   # 反斜杠：由 ensure_within_dir 拒绝 → 400
        "..%2F..%2F..%2Fconfig.json",   # 正斜杠：%2F 解码为路径分隔符，路由层直接 404
    ])
    def test_traversal_rejected(self, client, payload):
        resp = client.get(f"/api/stamping-3d/download/{payload}")
        assert resp.status_code in (400, 404), \
            f"路径穿越应被拒绝，实际 {resp.status_code}"

    def test_missing_file_returns_404(self, client):
        resp = client.get("/api/stamping-3d/download/no_such_model.stl")
        assert resp.status_code == 404
