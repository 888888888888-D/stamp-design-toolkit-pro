#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AuthManager 单元测试。

覆盖范围（P0 - 安全关键模块）:
    - 密码哈希与验证：正常往返、错误密码、损坏的哈希格式
    - 密码强度校验：长度、大小写、数字
    - 用户注册：成功、参数校验、角色校验、重名冲突
    - 用户登录：成功、错误密码、不存在用户、空用户名
    - 账户锁定：连续失败 5 次锁定、锁定期内拒绝登录、锁定过期自动解锁
    - Token 化 session：登录返回 token、token 校验、过期清理、登出失效
    - 权限检查：基于角色的权限矩阵
    - 用户管理：get_all_users 不泄露 password_hash、delete_user 权限校验与自删保护
"""

from __future__ import annotations

import time

import pytest

from backend.auth_manager import (
    _LOCK_DURATION_SEC,
    _MAX_LOGIN_ATTEMPTS,
    _TOKEN_TTL_SEC,
    AuthManager,
)


@pytest.fixture
def auth(fresh_db):
    """每个测试用例独享的 AuthManager 实例（绑定 fresh_db 单例）。

    fresh_db 已重置 Database 单例并提供空表，AuthManager.__init__
    通过 get_db() 拿到的就是这个全新实例。
    """
    return AuthManager()


# ==================== 密码哈希与验证 ====================

class TestPasswordHashing:
    """密码哈希与验证。"""

    def test_hash_password_returns_salt_prefixed_format(self, auth):
        """哈希结果应为 'salt:hash' 格式，且每次 salt 不同。"""
        h1, salt1 = auth._hash_password("Password1")
        h2, salt2 = auth._hash_password("Password1")

        assert ":" in h1
        assert h1.split(":")[0] == salt1
        # 同一密码两次哈希应生成不同 salt（随机性）
        assert salt1 != salt2
        assert h1 != h2

    def test_hash_password_with_explicit_salt_is_deterministic(self, auth):
        """指定 salt 时哈希结果应可重现。"""
        salt = "deadbeef" * 2
        h1, _ = auth._hash_password("Password1", salt=salt)
        h2, _ = auth._hash_password("Password1", salt=salt)
        assert h1 == h2

    def test_verify_password_accepts_correct_password(self, auth):
        """正确密码应通过验证。"""
        stored, _ = auth._hash_password("Password1")
        assert auth._verify_password("Password1", stored) is True

    def test_verify_password_rejects_wrong_password(self, auth):
        """错误密码应拒绝。"""
        stored, _ = auth._hash_password("Password1")
        assert auth._verify_password("WrongPass1", stored) is False

    def test_verify_password_rejects_empty_stored(self, auth):
        """空哈希应按不匹配处理，不抛异常。"""
        assert auth._verify_password("Password1", "") is False
        assert auth._verify_password("Password1", None) is False

    def test_verify_password_rejects_malformed_hash(self, auth):
        """格式损坏的哈希（无冒号）应按不匹配处理。"""
        assert auth._verify_password("Password1", "no_colon_here") is False

    def test_verify_password_rejects_empty_fields(self, auth):
        """salt 或 hash 为空应按不匹配处理。"""
        assert auth._verify_password("Password1", ":abc") is False
        assert auth._verify_password("Password1", "abc:") is False


# ==================== 密码强度校验 ====================

class TestPasswordStrength:
    """密码强度校验。"""

    @pytest.mark.parametrize("password,expected_error_substring", [
        ("Aa1", "长度"),            # 过短
        ("alllowercase1", "大写"),  # 无大写
        ("ALLUPPERCASE1", "小写"),  # 无小写
        ("NoDigitsHere", "数字"),   # 无数字
    ])
    def test_weak_passwords_rejected(self, auth, password, expected_error_substring):
        """各类弱密码应返回对应错误信息。"""
        err = auth._validate_password_strength(password)
        assert err is not None
        assert expected_error_substring in err

    @pytest.mark.parametrize("password", [
        "Password1",     # 标准强密码
        "Abcdefg1",      # 刚好 8 位
        "ComplexP@ss1",  # 含特殊字符
    ])
    def test_strong_passwords_accepted(self, auth, password):
        """强密码应返回 None（无错误）。"""
        assert auth._validate_password_strength(password) is None


# ==================== 用户注册 ====================

class TestRegister:
    """用户注册功能。"""

    def test_register_success_returns_user_info(self, auth):
        """成功注册应返回含 id/username/role/message 的 dict。"""
        result = auth.register("testuser", "Password1", role="engineer")

        assert isinstance(result, dict)
        assert "error" not in result
        assert result["username"] == "testuser"
        assert result["role"] == "engineer"
        assert result["id"] > 0
        assert result["message"] == "注册成功"

    def test_register_default_role_is_user(self, auth):
        """未指定 role 时默认为 'user'。"""
        result = auth.register("defaultuser", "Password1")
        assert result["role"] == "user"

    def test_register_empty_username_rejected(self, auth):
        """空用户名应被拒绝。"""
        result = auth.register("", "Password1")
        assert "error" in result
        assert "不能为空" in result["error"]

    def test_register_empty_password_rejected(self, auth):
        """空密码应被拒绝。"""
        result = auth.register("user1", "")
        assert "error" in result
        assert "不能为空" in result["error"]

    def test_register_short_username_rejected(self, auth):
        """过短用户名（<3 位）应被拒绝。"""
        result = auth.register("ab", "Password1")
        assert "error" in result
        assert "3位" in result["error"]

    def test_register_weak_password_rejected(self, auth):
        """弱密码应被拒绝。"""
        result = auth.register("user1", "weak")
        assert "error" in result
        # 应返回密码强度错误信息
        assert any(kw in result["error"] for kw in ["长度", "大写", "小写", "数字"])

    def test_register_invalid_role_rejected(self, auth):
        """无效角色应被拒绝。"""
        result = auth.register("user1", "Password1", role="superadmin")
        assert "error" in result
        assert "无效角色" in result["error"]

    def test_register_duplicate_username_rejected(self, auth):
        """重复用户名应被拒绝，且错误信息明确指出已存在。"""
        auth.register("dupuser", "Password1")
        result = auth.register("dupuser", "Password2")
        assert "error" in result
        assert "已存在" in result["error"]

    def test_register_password_hashed_not_stored_plaintext(self, auth, fresh_db):
        """注册后数据库中存储的应是哈希，不是明文密码。"""
        auth.register("hashcheck", "Password1")

        conn = fresh_db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT password_hash FROM users WHERE username = ?", ("hashcheck",))
        row = cursor.fetchone()
        assert row is not None
        stored = row["password_hash"]
        assert stored != "Password1"
        assert ":" in stored  # salt:hash 格式


# ==================== 用户登录 ====================

class TestLogin:
    """用户登录功能。"""

    def test_login_success_returns_token_and_user(self, auth):
        """成功登录应返回 success=True、token、user 信息。"""
        auth.register("loginuser", "Password1", role="engineer")
        result = auth.login("loginuser", "Password1")

        assert result.get("success") is True
        assert "token" in result
        assert len(result["token"]) > 20  # token_urlsafe(32) 生成长串
        assert result["user"]["username"] == "loginuser"
        assert result["user"]["role"] == "engineer"
        assert result["message"] == "登录成功"

    def test_login_success_token_is_unique_per_session(self, auth):
        """同一用户两次登录应生成不同 token。"""
        auth.register("duplogin", "Password1")
        t1 = auth.login("duplogin", "Password1")["token"]
        t2 = auth.login("duplogin", "Password1")["token"]
        assert t1 != t2

    def test_login_wrong_password_fails(self, auth):
        """错误密码应登录失败。"""
        auth.register("wpuser", "Password1")
        result = auth.login("wpuser", "WrongPass1")

        assert "success" not in result or result.get("success") is not True
        assert "error" in result
        assert "用户名或密码错误" in result["error"]
        # 不应返回 token
        assert "token" not in result

    def test_login_nonexistent_user_fails(self, auth):
        """不存在的用户应登录失败，且错误信息与密码错误一致（防穷举）。"""
        result = auth.login("ghost", "Password1")
        assert "error" in result
        assert "用户名或密码错误" in result["error"]

    def test_login_empty_username_fails(self, auth):
        """空用户名应被拒绝。"""
        result = auth.login("", "Password1")
        assert "error" in result
        assert "用户名不能为空" in result["error"]

    def test_login_success_clears_failed_attempts(self, auth):
        """登录成功后应清空该用户的失败计数。"""
        auth.register("clearuser", "Password1")
        # 制造 2 次失败
        auth.login("clearuser", "wrong1")
        auth.login("clearuser", "wrong2")
        assert auth._failed_attempts.get("clearuser", {}).get("count", 0) == 2

        # 成功登录
        auth.login("clearuser", "Password1")
        assert "clearuser" not in auth._failed_attempts

    def test_login_success_creates_token_session(self, auth):
        """登录成功应创建 token session（token 化后替代 _current_user）。"""
        auth.register("cuuser", "Password1", role="manager")
        result = auth.login("cuuser", "Password1")
        token = result["token"]
        user = auth.get_user_by_token(token)
        assert user is not None
        assert user["username"] == "cuuser"
        assert user["role"] == "manager"


# ==================== 账户锁定 ====================

class TestAccountLocking:
    """账户锁定策略。"""

    def test_five_failed_attempts_locks_account(self, auth):
        """连续失败 _MAX_LOGIN_ATTEMPTS 次应锁定账户。"""
        auth.register("lockme", "Password1")

        for i in range(_MAX_LOGIN_ATTEMPTS):
            result = auth.login("lockme", "WrongPass1")
            # 前 4 次应提示剩余次数
            if i < _MAX_LOGIN_ATTEMPTS - 1:
                assert "剩余尝试" in result.get("error", "")
            else:
                # 第 5 次应锁定
                assert result.get("locked") is True
                assert result.get("remaining_seconds") == _LOCK_DURATION_SEC

    def test_locked_account_rejects_login_even_with_correct_password(self, auth):
        """锁定期内即使密码正确也应拒绝登录。"""
        auth.register("locked", "Password1")
        # 触发锁定
        for _ in range(_MAX_LOGIN_ATTEMPTS):
            auth.login("locked", "WrongPass1")

        # 用正确密码登录仍应被拒
        result = auth.login("locked", "Password1")
        assert result.get("locked") is True
        assert "锁定" in result["error"]
        assert result.get("remaining_seconds") > 0

    def test_lock_releases_after_duration(self, auth, monkeypatch):
        """锁定过期后应自动解锁，允许正确密码登录。"""
        auth.register("unlock", "Password1")

        # 记录基础时间
        base_time = time.time()
        # time.time 在 auth_manager 中被导入为 time.time，patch time.time 即可
        monkeypatch.setattr(time, "time", lambda: base_time)

        # 触发锁定
        for _ in range(_MAX_LOGIN_ATTEMPTS):
            auth.login("unlock", "WrongPass1")

        # 推进时间超过锁定时长
        monkeypatch.setattr(time, "time", lambda: base_time + _LOCK_DURATION_SEC + 1)

        # 应自动解锁，正确密码可登录
        result = auth.login("unlock", "Password1")
        assert result.get("success") is True
        assert "token" in result

    def test_failed_attempt_for_nonexistent_user_also_counted(self, auth):
        """不存在的用户的失败也应被计数（防止通过尝试穷举用户名）。"""
        for _ in range(_MAX_LOGIN_ATTEMPTS):
            auth.login("ghost", "Password1")

        # 第 6 次应被锁定
        result = auth.login("ghost", "Password1")
        assert result.get("locked") is True

    def test_remaining_attempts_decrements(self, auth):
        """每次失败后剩余尝试次数应递减。"""
        auth.register("decuser", "Password1")
        for expected_remaining in range(_MAX_LOGIN_ATTEMPTS - 1, 0, -1):
            result = auth.login("decuser", "WrongPass1")
            assert result.get("remaining_attempts") == expected_remaining


# ==================== Token 化 session ====================

class TestTokenSession:
    """Token 化 session 管理。"""

    def test_get_user_by_valid_token_returns_user(self, auth):
        """有效 token 应返回用户信息。"""
        auth.register("tokenuser", "Password1", role="admin")
        token = auth.login("tokenuser", "Password1")["token"]

        user = auth.get_user_by_token(token)
        assert user is not None
        assert user["username"] == "tokenuser"
        assert user["role"] == "admin"
        assert "permissions" in user  # 应包含权限列表

    def test_get_user_by_invalid_token_returns_none(self, auth):
        """无效 token 应返回 None。"""
        assert auth.get_user_by_token("invalid_token_xyz") is None

    def test_get_user_by_empty_token_returns_none(self, auth):
        """空 token 应返回 None。"""
        assert auth.get_user_by_token("") is None
        assert auth.get_user_by_token(None) is None

    def test_get_user_by_expired_token_returns_none(self, auth, monkeypatch):
        """过期 token 应返回 None 并被清理。"""
        auth.register("expire", "Password1")
        base_time = time.time()
        monkeypatch.setattr(time, "time", lambda: base_time)
        token = auth.login("expire", "Password1")["token"]

        # 推进时间超过 token TTL
        monkeypatch.setattr(time, "time", lambda: base_time + _TOKEN_TTL_SEC + 1)

        assert auth.get_user_by_token(token) is None
        # 过期 token 应已从 _sessions 中清理
        assert token not in auth._sessions

    def test_expired_sessions_are_lazily_cleaned(self, auth, monkeypatch):
        """惰性清理：访问任意 token 时应顺带清理所有过期 session。"""
        auth.register("lazy", "Password1")
        base_time = time.time()
        monkeypatch.setattr(time, "time", lambda: base_time)

        # 创建两个 token
        t1 = auth.login("lazy", "Password1")["token"]
        t2 = auth.login("lazy", "Password1")["token"]
        assert len(auth._sessions) == 2

        # 时间推进让 t1 过期
        monkeypatch.setattr(time, "time", lambda: base_time + _TOKEN_TTL_SEC + 1)
        # 此时再登录生成 t3，但 _cleanup 仅在 get_user_by_token 中触发
        # 直接调用 get_user_by_token(t2) 应触发清理（t1 过期）
        monkeypatch.setattr(time, "time", lambda: base_time + _TOKEN_TTL_SEC + 1)
        # t2 也已过期，应返回 None 且被清理
        assert auth.get_user_by_token(t2) is None
        assert t1 not in auth._sessions
        assert t2 not in auth._sessions

    def test_logout_invalidates_token(self, auth):
        """登出应使对应 token 立即失效。"""
        auth.register("logout", "Password1")
        token = auth.login("logout", "Password1")["token"]
        assert auth.get_user_by_token(token) is not None

        auth.logout(token=token)
        assert auth.get_user_by_token(token) is None
        assert token not in auth._sessions

    def test_logout_with_unknown_token_is_safe(self, auth):
        """登出未知 token 不应抛异常。"""
        # 不应抛异常
        result = auth.logout(token="unknown_token")
        assert result["success"] is True

    def test_logout_returns_username_of_token_session(self, auth):
        """登出（携带 token）应返回该 session 的用户名。"""
        auth.register("logoutcu", "Password1")
        token = auth.login("logoutcu", "Password1")["token"]

        result = auth.logout(token=token)
        assert result["success"] is True
        assert result["username"] == "logoutcu"
        # token 已失效
        assert auth.get_user_by_token(token) is None


# ==================== 权限检查 ====================

class TestPermission:
    """权限检查。"""

    @pytest.mark.parametrize("role,permission,expected", [
        ("admin", "manage_users", True),
        ("admin", "view", True),
        ("admin", "nonexistent_perm", False),
        ("manager", "review", True),
        ("manager", "manage_users", False),
        ("engineer", "edit", True),
        ("engineer", "delete", False),
        ("user", "view", True),
        ("user", "edit", False),
    ])
    def test_check_permission_by_role(self, auth, role, permission, expected):
        """各角色权限矩阵应符合 ROLES 定义。"""
        user = {"role": role}
        assert auth.check_permission(user, permission) is expected

    def test_check_permission_with_empty_user(self, auth):
        """空用户应无任何权限。"""
        assert auth.check_permission(None, "view") is False
        assert auth.check_permission({}, "view") is False

    def test_check_permission_with_unknown_role(self, auth):
        """未知角色应无任何权限（fallback 到空列表）。"""
        user = {"role": "ghost_role"}
        assert auth.check_permission(user, "view") is False

    def test_delete_user_permission_via_token(self, auth):
        """delete_user 权限应基于请求 token 解析的用户。"""
        auth.register("victim", "Password1", role="user")
        victim_id = next(
            u["id"] for u in auth.get_all_users() if u["username"] == "victim"
        )

        # 未携带 token（未登录）：应拒绝
        result = auth.delete_user(victim_id)
        assert "error" in result
        assert "权限" in result["error"]

        # 普通用户 token：应拒绝
        auth.register("plain", "Password1", role="user")
        plain_token = auth.login("plain", "Password1")["token"]
        result = auth.delete_user(victim_id, token=plain_token)
        assert "error" in result


# ==================== 用户管理 ====================

class TestUserManagement:
    """用户管理功能（管理员）。"""

    def test_get_all_users_returns_safe_fields(self, auth):
        """get_all_users 不应返回 password_hash。"""
        auth.register("user_one", "Password1")
        auth.register("user_two", "Password2", role="manager")

        users = auth.get_all_users()
        assert len(users) >= 2
        for u in users:
            assert "password_hash" not in u  # 安全：不应泄露哈希
            assert "id" in u
            assert "username" in u
            assert "role" in u

    def test_delete_user_requires_admin_permission(self, auth):
        """非管理员删除用户应被拒绝。"""
        # 注册一个普通用户作为删除目标
        auth.register("victim", "Password1", role="user")
        victim_id = auth.get_all_users()[0]["id"]

        # 无 token（未登录）：应拒绝
        result = auth.delete_user(victim_id)
        assert "error" in result
        assert "权限" in result["error"]

        # 无效 token：应拒绝
        result = auth.delete_user(victim_id, token="invalid_token")
        assert "error" in result

    def test_delete_user_admin_can_delete_others(self, auth):
        """管理员可以删除其他用户。"""
        auth.register("victim", "Password1", role="user")
        auth.register("boss", "Password1", role="admin")
        victim_id = next(
            u["id"] for u in auth.get_all_users() if u["username"] == "victim"
        )
        admin_token = auth.login("boss", "Password1")["token"]

        result = auth.delete_user(victim_id, token=admin_token)
        assert result.get("id") == victim_id
        assert "已删除" in result["message"]

        # 验证已删除
        remaining = [u for u in auth.get_all_users() if u["id"] == victim_id]
        assert remaining == []

    def test_delete_user_cannot_delete_self(self, auth):
        """管理员不能删除自己。"""
        auth.register("boss", "Password1", role="admin")
        boss_id = next(
            u["id"] for u in auth.get_all_users() if u["username"] == "boss"
        )
        admin_token = auth.login("boss", "Password1")["token"]

        result = auth.delete_user(boss_id, token=admin_token)
        assert "error" in result
        assert "自己" in result["error"]
