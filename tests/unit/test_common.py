#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""core.common 单元测试。

覆盖范围:
    - safe_float: 安全 float 转换、None/非法值回退默认值
    - safe_int: 安全 int 转换、None/非法值回退默认值
    - show_message: 消息提示分派到不同日志级别
"""

from __future__ import annotations

import logging

import pytest

from core.common import safe_float, safe_int, show_message


# ==================== safe_float ====================

class TestSafeFloat:
    """safe_float 安全转换。"""

    def test_valid_int(self):
        assert safe_float(42) == 42.0

    def test_valid_float(self):
        assert safe_float(3.14) == pytest.approx(3.14)

    def test_valid_string_number(self):
        assert safe_float("2.5") == 2.5

    def test_valid_string_integer(self):
        assert safe_float("100") == 100.0

    def test_valid_negative(self):
        assert safe_float("-3.14") == -3.14

    def test_valid_zero(self):
        assert safe_float(0) == 0.0
        assert safe_float("0") == 0.0

    def test_none_returns_default(self):
        assert safe_float(None) == 0.0
        assert safe_float(None, default=-1.0) == -1.0

    def test_invalid_string_returns_default(self):
        assert safe_float("abc") == 0.0
        assert safe_float("abc", default=99.9) == 99.9

    def test_empty_string_returns_default(self):
        assert safe_float("") == 0.0

    def test_list_returns_default(self):
        assert safe_float([1, 2, 3]) == 0.0

    def test_dict_returns_default(self):
        assert safe_float({"v": 1}) == 0.0

    def test_bool_converted(self):
        """bool 是 int 子类，应被转换为 1.0/0.0。"""
        assert safe_float(True) == 1.0
        assert safe_float(False) == 0.0

    def test_custom_default_used_on_failure(self):
        assert safe_float("invalid", default=42.5) == 42.5


# ==================== safe_int ====================

class TestSafeInt:
    """safe_int 安全转换。"""

    def test_valid_int(self):
        assert safe_int(42) == 42

    def test_valid_float_truncates(self):
        """float 转 int 应截断小数部分。"""
        assert safe_int(3.99) == 3
        assert safe_int(-2.7) == -2

    def test_valid_string_number(self):
        assert safe_int("123") == 123

    def test_string_float_returns_default(self):
        """字符串浮点数（如 '3.99'）无法直接 int() 转换，应返回默认值。

        Python 的 int('3.99') 会抛 ValueError，因此 safe_int 不做
        float-then-truncate 转换。如需此行为，调用方应先 safe_float 再 int()。
        """
        assert safe_int("3.99") == 0
        assert safe_int("3.99", default=-1) == -1

    def test_valid_negative_string(self):
        assert safe_int("-50") == -50

    def test_valid_zero(self):
        assert safe_int(0) == 0
        assert safe_int("0") == 0

    def test_none_returns_default(self):
        assert safe_int(None) == 0
        assert safe_int(None, default=-1) == -1

    def test_invalid_string_returns_default(self):
        assert safe_int("abc") == 0
        assert safe_int("abc", default=99) == 99

    def test_empty_string_returns_default(self):
        assert safe_int("") == 0

    def test_list_returns_default(self):
        assert safe_int([1, 2, 3]) == 0

    def test_bool_converted(self):
        assert safe_int(True) == 1
        assert safe_int(False) == 0

    def test_custom_default_used_on_failure(self):
        assert safe_int("invalid", default=42) == 42


# ==================== show_message ====================

class TestShowMessage:
    """show_message 日志分派。"""

    def test_info_calls_logger_info(self, caplog):
        with caplog.at_level(logging.INFO, logger="MoldStudio"):
            show_message("标题", "内容", "info")
        assert any("标题" in r.message and "内容" in r.message for r in caplog.records)
        assert any(r.levelno == logging.INFO for r in caplog.records)

    def test_warning_calls_logger_warning(self, caplog):
        with caplog.at_level(logging.WARNING, logger="MoldStudio"):
            show_message("警告标题", "警告内容", "warning")
        assert any(r.levelno == logging.WARNING for r in caplog.records)

    def test_error_calls_logger_error(self, caplog):
        with caplog.at_level(logging.ERROR, logger="MoldStudio"):
            show_message("错误标题", "错误内容", "error")
        assert any(r.levelno == logging.ERROR for r in caplog.records)

    def test_default_msg_type_is_info(self, caplog):
        """不指定 msg_type 时默认 info。"""
        with caplog.at_level(logging.INFO, logger="MoldStudio"):
            show_message("标题", "内容")
        assert any(r.levelno == logging.INFO for r in caplog.records)

    def test_unknown_msg_type_falls_back_to_info(self, caplog):
        """未知 msg_type 应回退到 info。"""
        with caplog.at_level(logging.INFO, logger="MoldStudio"):
            show_message("标题", "内容", "unknown_type")
        assert any(r.levelno == logging.INFO for r in caplog.records)

    def test_message_format_contains_title_and_content(self, caplog):
        with caplog.at_level(logging.INFO, logger="MoldStudio"):
            show_message("MyTitle", "MyContent")
        assert any("[MyTitle] MyContent" in r.message for r in caplog.records)
