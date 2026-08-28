#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""任务五：日志系统增强单元测试。

覆盖范围：
    - contextvars 请求 ID 上下文：set/get/clear
    - RequestIdFormatter：日志格式注入 request_id
    - 默认值 "-"：非请求上下文的日志标识
    - Flask 中间件：before_request 注入 + after_request 响应头返回
    - 客户端透传：X-Request-ID 请求头被透传到响应
    - 自动生成：未传 X-Request-ID 时自动生成 12 位 UUID
    - 向后兼容：现有 log_info / log_error API 不变
"""
from __future__ import annotations

import io
import logging
import re
import threading
from pathlib import Path

import pytest

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in __import__('sys').path:
    __import__('sys').path.insert(0, str(_PROJECT_ROOT))

from core.logger import (
    logger,
    slow_logger,
    console_handler,
    log_info,
    log_warning,
    log_error,
    log_debug,
    log_calculation,
    log_swallow,
    log_execution_time,
    get_logger,
    cleanup_old_logs,
    set_request_id,
    get_request_id,
    clear_request_id,
    RequestIdFormatter,
    LOG_FORMAT,
    SLOW_THRESHOLD_MS,
    set_log_level,
    set_console_level,
    apply_log_config,
)


# ==================== 请求 ID 上下文测试 ====================

class TestRequestIdContext:
    """contextvars 请求 ID 上下文测试"""

    def teardown_method(self):
        """每个测试后清理上下文，避免污染后续测试"""
        clear_request_id()

    def test_default_value_is_dash(self):
        """无请求上下文时返回 '-'"""
        clear_request_id()
        assert get_request_id() == "-"

    def test_set_request_id_auto_generates(self):
        """set_request_id() 不传参时自动生成 12 位 hex"""
        rid = set_request_id()
        assert len(rid) == 12
        assert re.match(r'^[0-9a-f]{12}$', rid), f"格式不符：{rid}"
        assert get_request_id() == rid

    def test_set_request_id_with_explicit_value(self):
        """set_request_id('custom') 使用指定值"""
        rid = set_request_id("test-req-123")
        assert rid == "test-req-123"
        assert get_request_id() == "test-req-123"

    def test_clear_request_id(self):
        """clear_request_id 重置为 '-'"""
        set_request_id("abc123")
        assert get_request_id() == "abc123"
        clear_request_id()
        assert get_request_id() == "-"

    def test_thread_isolation(self):
        """不同线程的 request_id 互不影响（线程安全）"""
        set_request_id("main-thread-id")
        results = {}

        def worker():
            # 子线程初始应为 "-"
            results['initial'] = get_request_id()
            set_request_id("child-thread-id")
            results['after_set'] = get_request_id()

        t = threading.Thread(target=worker)
        t.start()
        t.join()

        assert results['initial'] == "-", "子线程不应继承父线程的 request_id"
        assert results['after_set'] == "child-thread-id"
        # 父线程的值未被影响
        assert get_request_id() == "main-thread-id"


# ==================== 日志格式测试 ====================

class TestRequestIdFormatter:
    """RequestIdFormatter 日志格式化器测试"""

    def teardown_method(self):
        clear_request_id()

    def _capture_log(self, logger_instance: logging.Logger, level: int, msg: str) -> str:
        """捕获 logger 输出到字符串"""
        buf = io.StringIO()
        handler = logging.StreamHandler(buf)
        handler.setFormatter(LOG_FORMAT)
        handler.setLevel(logging.DEBUG)

        # 临时挂载 handler
        logger_instance.addHandler(handler)
        try:
            logger_instance.log(level, msg)
        finally:
            logger_instance.removeHandler(handler)
        return buf.getvalue()

    def test_format_includes_request_id_when_set(self):
        """设置 request_id 后日志中包含该 ID"""
        set_request_id("abc123def456")
        output = self._capture_log(logger, logging.INFO, "测试消息")
        assert "abc123def456" in output, f"日志未包含 request_id：{output}"

    def test_format_uses_dash_when_no_request_id(self):
        """无 request_id 上下文时日志显示 '-'"""
        clear_request_id()
        output = self._capture_log(logger, logging.INFO, "测试消息")
        assert "[-]" in output, f"日志未显示默认 '-'：{output}"

    def test_format_structure(self):
        """日志格式结构：[时间] [级别] [request_id] 模块 - 消息"""
        set_request_id("format-test-1")
        output = self._capture_log(logger, logging.WARNING, "结构测试")
        # 验证关键字段都存在
        assert "[WARNING]" in output
        assert "[format-test-1]" in output
        assert "结构测试" in output

    def test_format_changes_with_request_id(self):
        """不同请求的日志带不同 request_id"""
        set_request_id("req-001")
        out1 = self._capture_log(logger, logging.INFO, "请求1")
        set_request_id("req-002")
        out2 = self._capture_log(logger, logging.INFO, "请求2")
        assert "req-001" in out1
        assert "req-002" in out2
        assert "req-001" not in out2
        assert "req-002" not in out1


# ==================== 向后兼容测试 ====================

class TestBackwardCompatibility:
    """任务五约束：保持现有 API 兼容"""

    def teardown_method(self):
        clear_request_id()

    def test_log_info_works(self):
        """log_info 不抛异常"""
        log_info("测试信息")

    def test_log_warning_works(self):
        """log_warning 不抛异常"""
        log_warning("测试警告")

    def test_log_error_works(self):
        """log_error 不抛异常"""
        log_error("测试错误")

    def test_log_debug_works(self):
        """log_debug 不抛异常"""
        log_debug("测试调试")

    def test_log_calculation_works(self):
        """log_calculation 不抛异常"""
        log_calculation("测试计算日志")

    def test_log_swallow_works(self):
        """log_swallow 不抛异常"""
        try:
            raise ValueError("测试异常")
        except Exception as e:
            log_swallow("TestScope", e)

    def test_log_execution_time_decorator_works(self):
        """log_execution_time 装饰器正常工作"""
        @log_execution_time(threshold_ms=0)  # 阈值 0 必触发
        def fast_func():
            return 42

        result = fast_func()
        assert result == 42

    def test_get_logger_works(self):
        """get_logger 返回子 logger"""
        child = get_logger("TestModule")
        assert isinstance(child, logging.Logger)
        assert "TestModule" in child.name

    def test_cleanup_old_logs_works(self):
        """cleanup_old_logs 不抛异常"""
        # 仅验证函数可调用，不验证清理效果（依赖文件系统状态）
        result = cleanup_old_logs()
        assert isinstance(result, int)


# ==================== Flask 中间件测试 ====================

class TestFlaskRequestIdMiddleware:
    """验证 Flask 应用正确注入 request_id 中间件"""

    @pytest.fixture
    def app(self):
        from webapp import create_app
        return create_app()

    @pytest.fixture
    def client(self, app):
        return app.test_client()

    def teardown_method(self):
        clear_request_id()

    def test_response_has_request_id_header(self, client):
        """响应头应包含 X-Request-ID"""
        resp = client.get("/")
        assert "X-Request-ID" in resp.headers

    def test_auto_generates_request_id(self, client):
        """未传 X-Request-ID 时自动生成 12 位 hex"""
        resp = client.get("/")
        rid = resp.headers.get("X-Request-ID", "")
        assert len(rid) == 12, f"自动生成的 request_id 长度应为 12：{rid}"
        assert re.match(r'^[0-9a-f]{12}$', rid), f"格式不符：{rid}"

    def test_client_provided_request_id_is_passthrough(self, client):
        """客户端传入的 X-Request-ID 被透传"""
        custom_rid = "client-trace-id-abc"
        resp = client.get("/", headers={"X-Request-ID": custom_rid})
        assert resp.headers["X-Request-ID"] == custom_rid

    def test_request_id_in_request_context(self, app):
        """在请求处理过程中 get_request_id() 返回当前请求的 ID"""
        from flask import request as flask_request

        captured = {}

        @app.route("/_test_capture_rid")
        def _capture():
            captured['rid'] = get_request_id()
            return "", 200

        with app.test_client() as c:
            c.get("/_test_capture_rid", headers={"X-Request-ID": "captured-123"})
        assert captured.get('rid') == "captured-123"

    def test_different_requests_get_different_ids(self, client):
        """两次请求（未传 X-Request-ID）应得到不同 request_id"""
        r1 = client.get("/")
        r2 = client.get("/")
        assert r1.headers["X-Request-ID"] != r2.headers["X-Request-ID"]

    def test_static_resource_also_tracked(self, client):
        """静态资源请求也带 request_id（不跳过）"""
        # 静态资源由 Flask static 视图处理，但中间件仍会执行
        resp = client.get("/static/css/tokens.css")
        # 即使 404，也应该有 X-Request-ID 头
        assert "X-Request-ID" in resp.headers

    def test_api_request_tracked(self, client):
        """API 请求也带 request_id"""
        resp = client.get("/api/nav")
        assert "X-Request-ID" in resp.headers
        rid = resp.headers["X-Request-ID"]
        assert len(rid) == 12 or rid == "client-trace-id"  # 自动生成或客户端传入


# ==================== 运行时配置应用测试（任务五续）====================

class TestRuntimeLogConfig:
    """set_log_level / set_console_level / apply_log_config 测试"""

    def teardown_method(self):
        """测试后恢复默认级别，避免污染后续测试"""
        set_log_level("INFO")
        set_console_level("INFO")

    def test_set_log_level_by_string(self):
        """set_log_level 接受字符串级别"""
        set_log_level("DEBUG")
        assert logger.level == logging.DEBUG
        set_log_level("WARNING")
        assert logger.level == logging.WARNING

    def test_set_log_level_by_int(self):
        """set_log_level 接受 int 级别"""
        set_log_level(logging.ERROR)
        assert logger.level == logging.ERROR

    def test_set_log_level_invalid_string_falls_back_to_info(self):
        """非法级别字符串回退到 INFO"""
        set_log_level("INVALID_LEVEL")
        assert logger.level == logging.INFO

    def test_set_console_level_independent(self):
        """set_console_level 独立于主级别"""
        set_log_level("ERROR")          # 主级别 ERROR
        set_console_level("DEBUG")       # 控制台 DEBUG（更详细）
        assert logger.level == logging.ERROR
        assert console_handler.level == logging.DEBUG

    def test_apply_log_config_sets_both_levels(self):
        """apply_log_config 同时设置主级别和控制台级别"""
        config = {"log.level": "WARNING", "log.console_level": "ERROR"}
        apply_log_config(config)
        assert logger.level == logging.WARNING
        assert console_handler.level == logging.ERROR

    def test_apply_log_config_defaults_to_info(self):
        """apply_log_config 缺失字段时回退到 INFO"""
        apply_log_config({})  # 空字典
        assert logger.level == logging.INFO
        assert console_handler.level == logging.INFO

    def test_apply_log_config_updates_slow_threshold(self):
        """apply_log_config 更新 SLOW_THRESHOLD_MS 模块常量"""
        import core.logger as logger_module
        original = logger_module.SLOW_THRESHOLD_MS
        try:
            apply_log_config({"log.slow_threshold_ms": 500})
            assert logger_module.SLOW_THRESHOLD_MS == 500
        finally:
            # 恢复（避免影响其他测试）
            logger_module.SLOW_THRESHOLD_MS = original

    def test_apply_log_config_ignores_invalid_threshold(self):
        """apply_log_config 忽略非法阈值（负数/字符串）"""
        import core.logger as logger_module
        original = logger_module.SLOW_THRESHOLD_MS
        try:
            apply_log_config({"log.slow_threshold_ms": -100})
            # 负数被忽略，保持原值
            assert logger_module.SLOW_THRESHOLD_MS == original
            apply_log_config({"log.slow_threshold_ms": "not-a-number"})
            assert logger_module.SLOW_THRESHOLD_MS == original
        finally:
            logger_module.SLOW_THRESHOLD_MS = original


# ==================== ConfigManager 日志配置项测试 ====================

class TestConfigManagerLogSettings:
    """验证 DEFAULT_CONFIG 中 log.* 配置项完整且类型正确"""

    def test_default_config_has_log_settings(self):
        """DEFAULT_CONFIG 应包含 8 个 log.* 配置项"""
        from core.config_manager import DEFAULT_CONFIG
        log_keys = [k for k in DEFAULT_CONFIG if k.startswith("log.")]
        expected = {
            "log.level", "log.console_level", "log.max_days",
            "log.error_max_bytes", "log.error_backup_count",
            "log.slow_max_bytes", "log.slow_backup_count",
            "log.slow_threshold_ms",
        }
        assert expected.issubset(set(log_keys)), \
            f"缺少配置项：{expected - set(log_keys)}"

    def test_default_log_level_is_info(self):
        """默认日志级别应为 INFO"""
        from core.config_manager import DEFAULT_CONFIG
        assert DEFAULT_CONFIG["log.level"] == "INFO"
        assert DEFAULT_CONFIG["log.console_level"] == "INFO"

    def test_default_max_days_is_30(self):
        """默认保留天数应为 30"""
        from core.config_manager import DEFAULT_CONFIG
        assert DEFAULT_CONFIG["log.max_days"] == 30

    def test_default_file_sizes_match_logger_constants(self):
        """默认文件大小应与 logger.py 中的常量一致"""
        from core.config_manager import DEFAULT_CONFIG
        assert DEFAULT_CONFIG["log.error_max_bytes"] == 10 * 1024 * 1024
        assert DEFAULT_CONFIG["log.slow_max_bytes"] == 10 * 1024 * 1024

    def test_as_dict_returns_log_config(self):
        """ConfigManager.as_dict() 应包含 log.* 配置项"""
        from core.config_manager import ConfigManager
        cm = ConfigManager()
        data = cm.as_dict()
        assert "log.level" in data
        assert "log.console_level" in data
        assert "log.slow_threshold_ms" in data

    def test_as_dict_returns_copy_not_reference(self):
        """as_dict() 返回副本，修改不影响内部状态"""
        from core.config_manager import ConfigManager
        cm = ConfigManager()
        data = cm.as_dict()
        data["log.level"] = "MODIFIED"
        # 内部状态不受影响
        assert cm.get("log.level") != "MODIFIED"
