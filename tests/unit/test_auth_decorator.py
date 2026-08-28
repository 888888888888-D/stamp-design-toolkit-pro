#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""auth_decorator 单元测试。

覆盖范围（P0 - 安全关键模块）:
    - _extract_token: Bearer token 提取、格式校验
    - _get_auth_manager: ServiceLocator 解析、auth_manager 属性获取
    - get_current_user_from_request: token 解析、无效 token、未登录
    - require_permission: 登录态校验、权限校验、注入 current_user、失败响应码
"""

from __future__ import annotations

import pytest
from flask import Flask, request

from webapp import auth_decorator
from webapp.auth_decorator import (
    _extract_token,
    _get_auth_manager,
    get_current_user_from_request,
    require_permission,
)
from app.mvvm.services import ServiceLocator


# ==================== fixtures ====================

@pytest.fixture
def app():
    """Flask 应用上下文（用于 request.headers 等访问）。"""
    return Flask(__name__)


@pytest.fixture
def fake_system_service():
    """注册一个 fake system 服务到 ServiceLocator，含 auth_manager 属性。

    使用 FakeAuthManager 模拟 token 校验和权限检查，避免依赖真实 AuthManager。
    """
    class FakeAuthManager:
        def __init__(self):
            self._tokens = {}  # token -> user dict
            self._current_user = None

        def add_user(self, token: str, user: dict):
            self._tokens[token] = user

        def get_user_by_token(self, token: str):
            return self._tokens.get(token)

        def check_permission(self, user: dict, permission: str) -> bool:
            if not user:
                return False
            return permission in user.get("permissions", [])

    class FakeSystemService:
        def __init__(self):
            self.auth_manager = FakeAuthManager()

    fake = FakeSystemService()
    ServiceLocator.register("system", fake)
    yield fake
    ServiceLocator.unregister("system")


@pytest.fixture
def auth(fake_system_service):
    """便捷访问 fake auth_manager。"""
    return fake_system_service.auth_manager


# ==================== _extract_token ====================

class TestExtractToken:
    """Bearer token 提取。"""

    def test_valid_bearer_token(self, app):
        with app.test_request_context(headers={"Authorization": "Bearer abc123"}):
            assert _extract_token() == "abc123"

    def test_token_with_whitespace_trimmed(self, app):
        with app.test_request_context(headers={"Authorization": "Bearer   xyz  "}):
            assert _extract_token() == "xyz"

    def test_missing_authorization_header(self, app):
        with app.test_request_context():
            assert _extract_token() == ""

    def test_empty_authorization_header(self, app):
        with app.test_request_context(headers={"Authorization": ""}):
            assert _extract_token() == ""

    def test_non_bearer_scheme_rejected(self, app):
        """非 Bearer 前缀应返回空字符串。"""
        with app.test_request_context(headers={"Authorization": "Basic abc123"}):
            assert _extract_token() == ""

    def test_bearer_without_token(self, app):
        """只有 'Bearer ' 没有 token 时应返回空字符串。"""
        with app.test_request_context(headers={"Authorization": "Bearer "}):
            assert _extract_token() == ""

    def test_case_sensitive_bearer_prefix(self, app):
        """Bearer 前缀应大小写敏感（RFC 6750 标准）。"""
        with app.test_request_context(headers={"Authorization": "bearer abc"}):
            assert _extract_token() == ""


# ==================== _get_auth_manager ====================

class TestGetAuthManager:
    """AuthManager 实例获取。"""

    def test_returns_auth_manager_when_registered(self, fake_system_service):
        result = _get_auth_manager()
        assert result is fake_system_service.auth_manager

    def test_returns_none_when_service_not_registered(self):
        """未注册 system 服务时应返回 None（不抛异常）。"""
        ServiceLocator.unregister("system")
        assert _get_auth_manager() is None

    def test_returns_none_when_no_auth_manager_attr(self):
        """system 服务无 auth_manager 属性时应返回 None。"""
        ServiceLocator.register("system", object())  # 无 auth_manager 属性
        try:
            assert _get_auth_manager() is None
        finally:
            ServiceLocator.unregister("system")


# ==================== get_current_user_from_request ====================

class TestGetCurrentUserFromRequest:
    """从请求中解析当前用户。"""

    def test_returns_user_for_valid_token(self, app, auth):
        user = {"id": 1, "username": "test", "role": "admin"}
        auth.add_user("valid_token", user)

        with app.test_request_context(headers={"Authorization": "Bearer valid_token"}):
            result = get_current_user_from_request()
            assert result == user

    def test_returns_none_when_no_token(self, app, fake_system_service):
        with app.test_request_context():
            assert get_current_user_from_request() is None

    def test_returns_none_for_invalid_token(self, app, auth):
        with app.test_request_context(headers={"Authorization": "Bearer invalid"}):
            assert get_current_user_from_request() is None

    def test_returns_none_when_auth_service_unavailable(self, app):
        """认证服务不可用时应返回 None。"""
        ServiceLocator.unregister("system")
        with app.test_request_context(headers={"Authorization": "Bearer abc"}):
            assert get_current_user_from_request() is None


# ==================== require_permission ====================

class TestRequirePermission:
    """require_permission 装饰器。"""

    def test_login_required_passes_for_valid_token(self, app, auth):
        """仅需登录（无权限要求）+ 有效 token 应通过。"""
        user = {"id": 1, "username": "u1", "role": "user", "permissions": []}
        auth.add_user("tok1", user)

        @require_permission()
        def view():
            return "OK"

        with app.test_request_context(headers={"Authorization": "Bearer tok1"}):
            # 装饰器内调用 fn(*args, **kwargs)，返回原始响应
            assert view() == "OK"
            # 验证 current_user 已注入
            assert request.current_user == user

    def test_returns_401_when_no_token(self, app, fake_system_service):
        @require_permission()
        def view():
            return "should not reach"

        with app.test_request_context():
            # fail() 返回 (Response, status_code) 元组
            result = view()
            assert result[1] == 401

    def test_returns_401_for_invalid_token(self, app, auth):
        @require_permission()
        def view():
            return "should not reach"

        with app.test_request_context(headers={"Authorization": "Bearer bad_token"}):
            result = view()
            assert result[1] == 401

    def test_returns_503_when_auth_service_unavailable(self, app):
        """AuthManager 不可用时应返回 503。"""
        ServiceLocator.unregister("system")

        @require_permission()
        def view():
            return "should not reach"

        with app.test_request_context(headers={"Authorization": "Bearer abc"}):
            result = view()
            assert result[1] == 503

    def test_permission_check_passes_with_permission(self, app, auth):
        """有所需权限时应通过。"""
        user = {"id": 1, "role": "admin", "permissions": ["manage_users"]}
        auth.add_user("admin_tok", user)

        @require_permission("manage_users")
        def view():
            return "ADMIN_OK"

        with app.test_request_context(headers={"Authorization": "Bearer admin_tok"}):
            assert view() == "ADMIN_OK"

    def test_permission_check_returns_403_without_permission(self, app, auth):
        """无所需权限时应返回 403。"""
        user = {"id": 1, "role": "user", "permissions": []}
        auth.add_user("user_tok", user)

        @require_permission("manage_users")
        def view():
            return "should not reach"

        with app.test_request_context(headers={"Authorization": "Bearer user_tok"}):
            result = view()
            assert result[1] == 403

    def test_permission_check_failure_closed_on_exception(self, app, auth):
        """权限检查抛异常时应 Fail-Closed（返回 500）。"""
        class BadAuth:
            def get_user_by_token(self, token):
                return {"id": 1, "role": "user"}

            def check_permission(self, user, permission):
                raise RuntimeError("DB error")

        ServiceLocator.register("system", type("S", (), {"auth_manager": BadAuth()})())
        try:
            @require_permission("manage_users")
            def view():
                return "should not reach"

            with app.test_request_context(headers={"Authorization": "Bearer x"}):
                result = view()
                assert result[1] == 500
        finally:
            ServiceLocator.unregister("system")

    def test_injects_current_user_to_request_and_g(self, app, auth):
        """应同时注入 request.current_user 和 g.current_user。"""
        from flask import g
        user = {"id": 1, "role": "user", "permissions": []}
        auth.add_user("inject_tok", user)

        @require_permission()
        def view():
            # 验证 g.current_user 也已注入
            assert g.current_user == user
            return "OK"

        with app.test_request_context(headers={"Authorization": "Bearer inject_tok"}):
            view()
            assert request.current_user == user

    def test_preserves_function_metadata(self):
        """@wraps(fn) 应保留原函数名和 docstring。"""
        @require_permission()
        def my_view():
            """My docstring."""
            return "OK"

        assert my_view.__name__ == "my_view"
        assert my_view.__doc__ == "My docstring."

    def test_passes_args_and_kwargs(self, app, auth):
        """装饰器应正确透传位置参数和关键字参数。"""
        user = {"id": 1, "role": "user", "permissions": []}
        auth.add_user("args_tok", user)

        @require_permission()
        def view(a, b, c=None):
            return f"{a}-{b}-{c}"

        with app.test_request_context(headers={"Authorization": "Bearer args_tok"}):
            assert view(1, 2, c=3) == "1-2-3"
