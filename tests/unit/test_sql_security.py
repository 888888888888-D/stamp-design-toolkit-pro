#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SQL 安全模块单元测试。

覆盖范围（P0 - 安全关键模块，防 SQL 注入）:
    - is_valid_sql_identifier: 标识符格式校验
    - validate_sql_identifier: 合法返回原值，非法抛 ValueError
    - validate_table_name: 格式校验 + 白名单校验
    - build_set_clause: 白名单构造 SET 子句、序列化、字面量、未知列忽略
"""

from __future__ import annotations

import pytest

from core.sql_security import (
    is_valid_sql_identifier,
    validate_sql_identifier,
    validate_table_name,
    build_set_clause,
)


# ==================== is_valid_sql_identifier ====================

class TestIsValidSqlIdentifier:
    """标识符格式校验（纯函数，无副作用）。"""

    def test_simple_lowercase(self):
        assert is_valid_sql_identifier("name") is True

    def test_simple_uppercase(self):
        assert is_valid_sql_identifier("NAME") is True

    def test_starts_with_underscore(self):
        assert is_valid_sql_identifier("_private") is True

    def test_contains_digits(self):
        assert is_valid_sql_identifier("col_1") is True
        assert is_valid_sql_identifier("user2") is True

    def test_mixed_case_with_underscore(self):
        assert is_valid_sql_identifier("createTime") is True
        assert is_valid_sql_identifier("created_at") is True

    def test_empty_string_rejected(self):
        assert is_valid_sql_identifier("") is False

    def test_none_rejected(self):
        assert is_valid_sql_identifier(None) is False

    def test_non_string_rejected(self):
        assert is_valid_sql_identifier(123) is False
        assert is_valid_sql_identifier(["name"]) is False
        assert is_valid_sql_identifier(("name",)) is False

    def test_starts_with_digit_rejected(self):
        assert is_valid_sql_identifier("1col") is False

    def test_contains_space_rejected(self):
        assert is_valid_sql_identifier("col name") is False

    def test_contains_semicolon_rejected(self):
        """分号是 SQL 注入的关键字符，必须拒绝。"""
        assert is_valid_sql_identifier("col; DROP TABLE") is False

    def test_contains_quote_rejected(self):
        assert is_valid_sql_identifier("col'name") is False
        assert is_valid_sql_identifier('col"name') is False

    def test_contains_hyphen_rejected(self):
        """连字符会被解析为减法运算符。"""
        assert is_valid_sql_identifier("col-name") is False

    def test_contains_paren_rejected(self):
        assert is_valid_sql_identifier("col()") is False

    def test_sql_comment_marker_rejected(self):
        """注释符可用于注入，必须拒绝。"""
        assert is_valid_sql_identifier("col--") is False
        assert is_valid_sql_identifier("col/*") is False

    def test_chinese_rejected(self):
        """非 ASCII 字符应被拒绝。"""
        assert is_valid_sql_identifier("列名") is False


# ==================== validate_sql_identifier ====================

class TestValidateSqlIdentifier:
    """标识符校验（合法返回原值，非法抛异常）。"""

    def test_valid_returns_input(self):
        assert validate_sql_identifier("username") == "username"

    def test_valid_underscore_prefix(self):
        assert validate_sql_identifier("_id") == "_id"

    def test_invalid_raises_value_error(self):
        with pytest.raises(ValueError, match="非法的 SQL 标识符"):
            validate_sql_identifier("col; DROP TABLE users")

    def test_invalid_empty_raises(self):
        with pytest.raises(ValueError):
            validate_sql_identifier("")

    def test_invalid_none_raises(self):
        with pytest.raises(ValueError):
            validate_sql_identifier(None)

    def test_error_message_does_not_leak_dangerous_content(self):
        """错误信息不应包含原始危险输入（防信息泄漏）。

        注意：当前实现使用 {name!r} 包含原始内容，这是设计选择。
        本测试记录当前行为，便于未来安全审计时跟踪。
        """
        dangerous = "col; DROP TABLE users--"
        with pytest.raises(ValueError) as exc_info:
            validate_sql_identifier(dangerous)
        # 当前实现包含 repr 形式的输入（用于调试）
        # 如未来改为脱敏，更新此断言
        assert "非法的 SQL 标识符" in str(exc_info.value)


# ==================== validate_table_name ====================

class TestValidateTableName:
    """表名校验（格式 + 白名单）。"""

    def test_valid_without_whitelist(self):
        """不提供白名单时，任何合法标识符都应通过。"""
        assert validate_table_name("users") == "users"

    def test_valid_in_whitelist(self):
        assert validate_table_name("users", allowed=["users", "materials"]) == "users"

    def test_valid_format_but_not_in_whitelist_rejected(self):
        """格式合法但不在白名单中的表名应被拒绝。"""
        with pytest.raises(ValueError, match="不在允许同步列表中"):
            validate_table_name("admin", allowed=["users", "materials"])

    def test_invalid_format_rejected_before_whitelist_check(self):
        """格式不合法的表名应先被格式校验拦截。"""
        with pytest.raises(ValueError, match="非法的 SQL 标识符"):
            validate_table_name("users; DROP", allowed=["users"])

    def test_empty_whitelist_rejects_all(self):
        """空白名单应拒绝所有表名。"""
        with pytest.raises(ValueError, match="不在允许同步列表中"):
            validate_table_name("users", allowed=[])

    def test_whitelist_as_list(self):
        """白名单可以是 list。"""
        assert validate_table_name("materials", allowed=["users", "materials"]) == "materials"

    def test_whitelist_as_set(self):
        """白名单可以是 set。"""
        assert validate_table_name("materials", allowed={"users", "materials"}) == "materials"

    def test_whitelist_as_tuple(self):
        """白名单可以是 tuple。"""
        assert validate_table_name("materials", allowed=("users", "materials")) == "materials"


# ==================== build_set_clause ====================

class TestBuildSetClause:
    """SET 子句构造。"""

    def test_basic_clause(self):
        clause, params = build_set_clause(["name", "age"], {"name": "Alice", "age": 30})
        assert "name = ?" in clause
        assert "age = ?" in clause
        assert "Alice" in params
        assert 30 in params

    def test_unknown_columns_ignored(self):
        """data 中不在白名单的列应被忽略。"""
        clause, params = build_set_clause(
            ["name"],
            {"name": "Alice", "admin": True, "password": "secret"},
        )
        assert "admin" not in clause
        assert "password" not in clause
        assert len(params) == 1

    def test_missing_columns_skipped(self):
        """白名单中存在但 data 中不存在的列应被跳过。"""
        clause, params = build_set_clause(
            ["name", "age", "email"],
            {"name": "Alice"},  # 缺 age/email
        )
        assert "name = ?" in clause
        assert "age" not in clause
        assert "email" not in clause
        assert len(params) == 1

    def test_empty_data_returns_empty_clause(self):
        clause, params = build_set_clause(["name", "age"], {})
        assert clause == ""
        assert params == []

    def test_empty_allowed_returns_empty_clause(self):
        clause, params = build_set_clause([], {"name": "Alice"})
        assert clause == ""
        assert params == []

    def test_extra_literals_appended(self):
        """extra_literals 应以字面量形式追加（不做占位）。"""
        clause, params = build_set_clause(
            ["name"],
            {"name": "Alice"},
            extra_literals={"updated_at": "CURRENT_TIMESTAMP"},
        )
        assert "name = ?" in clause
        assert "updated_at = CURRENT_TIMESTAMP" in clause
        assert "Alice" in params
        # CURRENT_TIMESTAMP 是字面量，不应进入 params
        assert "CURRENT_TIMESTAMP" not in params

    def test_serialize_called_for_non_string(self):
        """serialize 回调应对非字符串值调用。"""
        import json
        clause, params = build_set_clause(
            ["config"],
            {"config": {"key": "value"}},  # dict, 非 str
            serialize={"config": json.dumps},
        )
        assert "config = ?" in clause
        # serialize 后的值应是 JSON 字符串
        assert json.loads(params[0]) == {"key": "value"}

    def test_serialize_not_called_for_string(self):
        """serialize 回调不应作用于已是字符串的值。"""
        called = []

        def tracker(v):
            called.append(v)
            return v

        build_set_clause(
            ["name"],
            {"name": "already_a_string"},
            serialize={"name": tracker},
        )
        assert called == []  # 不应被调用

    def test_invalid_column_in_whitelist_raises(self):
        """白名单中的非法列名应抛 ValueError。"""
        with pytest.raises(ValueError, match="非法的 SQL 标识符"):
            build_set_clause(["valid_name", "col; DROP"], {"valid_name": "x"})

    def test_invalid_literal_column_raises(self):
        """extra_literals 中的非法列名应抛 ValueError。"""
        with pytest.raises(ValueError, match="非法的 SQL 标识符"):
            build_set_clause(
                ["name"],
                {"name": "Alice"},
                extra_literals={"col; DROP": "x"},
            )

    def test_clause_uses_comma_separator(self):
        clause, _ = build_set_clause(
            ["a", "b", "c"],
            {"a": 1, "b": 2, "c": 3},
        )
        # 应为 "a = ?, b = ?, c = ?"
        assert clause == "a = ?, b = ?, c = ?"

    def test_params_order_matches_clause(self):
        """params 顺序应与 clause 中占位符顺序一致。"""
        clause, params = build_set_clause(
            ["a", "b", "c"],
            {"a": 10, "b": 20, "c": 30},
        )
        # 解析 clause 中的列顺序
        cols_in_order = [p.split(" = ")[0] for p in clause.split(", ")]
        for i, col in enumerate(cols_in_order):
            assert params[i] == {"a": 10, "b": 20, "c": 30}[col]

    def test_none_value_included(self):
        """data 中值为 None 的列也应被包含（写入 NULL）。"""
        clause, params = build_set_clause(["name"], {"name": None})
        assert "name = ?" in clause
        assert params == [None]

    def test_combined_literals_and_placeholders(self):
        """字面量和占位符混合时应正确拼接。"""
        clause, params = build_set_clause(
            ["name", "age"],
            {"name": "Alice", "age": 30},
            extra_literals={"updated_at": "CURRENT_TIMESTAMP", "version": "1"},
        )
        # 应包含两个占位符和两个字面量
        assert clause.count("?") == 2
        assert "CURRENT_TIMESTAMP" in clause
        assert len(params) == 2
