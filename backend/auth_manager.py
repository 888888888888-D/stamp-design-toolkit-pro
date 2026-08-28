"""
用户认证模块
提供登录、登出、注册和权限检查功能。

安全策略（Sprint 1）：
  - **Token 化 session**：替代共享内存式 ``_current_user``，解决多线程并发场景下
    的认证混淆（原 ``_current_user`` 是实例属性，非 threading.local，多请求会互相覆盖）。
  - 每次登录生成 ``secrets.token_urlsafe(32)`` token，有效期 8 小时。
  - 路由层通过 ``Authorization: Bearer <token>`` 携带 token。
  - 惰性清理过期 session（每次访问时检查）。
  - 保留 ``_current_user`` 用于非 HTTP 场景（如 Service 直接调用）的向后兼容。
"""

import hashlib
import os
import secrets
import sqlite3
import time
from datetime import datetime
from typing import Optional

from core.logger import logger, log_warning, log_error


# 登录失败锁定策略
_MAX_LOGIN_ATTEMPTS = 5  # 最大尝试次数
_LOCK_DURATION_SEC = 300  # 锁定时长（秒）：5 分钟

# Token 有效期：8 小时
_TOKEN_TTL_SEC = 8 * 3600


class AuthManager:
    """用户认证管理器"""

    ROLES = {
        "admin": ["view", "edit", "delete", "review", "manage_users", "manage_system"],
        "manager": ["view", "edit", "review", "manage_projects"],
        "engineer": ["view", "edit", "calculate"],
        "user": ["view", "calculate"],
    }

    def __init__(self):
        from backend.database import get_db
        self._db = get_db()
        # 兼容性：保留 _current_user 用于非 HTTP 场景（如 Service 直接调用）
        self._current_user = None
        # token 化 session 存储：token -> {"user": dict, "expires_at": float}
        self._sessions: dict = {}
        # 登录失败计数器：username -> {"count": int, "locked_until": float}
        self._failed_attempts: dict = {}

    def _hash_password(self, password: str, salt: str = None) -> tuple:
        """密码哈希"""
        if salt is None:
            salt = os.urandom(16).hex()
        hashed = hashlib.pbkdf2_hmac(
            'sha256', password.encode('utf-8'),
            salt.encode('utf-8'), 100000
        ).hex()
        return f"{salt}:{hashed}", salt

    def _verify_password(self, password: str, stored: str) -> bool:
        """验证密码

        Returns:
            True: 密码匹配
            False: 密码不匹配 或 存储格式损坏

        存储格式损坏（如 salt 缺失、字段缺失）会被记录 warning 日志，
        与密码不匹配区分开来，便于定位数据问题。
        """
        if not stored or not isinstance(stored, str):
            log_warning("密码哈希为空或类型错误，按不匹配处理")
            return False
        try:
            parts = stored.split(':')
            if len(parts) != 2:
                log_warning(f"密码哈希格式损坏（期望 salt:hash，实际 {len(parts)} 段）")
                return False
            salt, hashed = parts
            if not salt or not hashed:
                log_warning("密码哈希字段为空（salt 或 hash 缺失）")
                return False
            new_hash = hashlib.pbkdf2_hmac(
                'sha256', password.encode('utf-8'),
                salt.encode('utf-8'), 100000
            ).hex()
            return new_hash == hashed
        except (ValueError, TypeError) as e:
            log_warning(f"密码哈希解析异常: {type(e).__name__}: {e}")
            return False
        except Exception as e:
            log_error(f"密码验证未知异常: {e}", exc_info=True)
            return False

    def _validate_password_strength(self, password: str) -> str | None:
        """验证密码强度，返回错误信息或 None"""
        if len(password) < 8:
            return "密码长度至少8位"
        if not any(c.isupper() for c in password):
            return "密码需包含至少一个大写字母"
        if not any(c.islower() for c in password):
            return "密码需包含至少一个小写字母"
        if not any(c.isdigit() for c in password):
            return "密码需包含至少一个数字"
        return None

    def has_any_user(self) -> bool:
        """检查系统中是否存在任意用户。

        用于"渐进式安全"策略：首次运行时无用户，敏感接口放行；
        用户注册后，敏感接口才要求登录。避免首次使用被阻断。
        """
        try:
            conn = self._db.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM users")
            count = cursor.fetchone()[0]
            return count > 0
        except Exception as e:
            logger.warning(f"检查用户存在性失败: {e}")
            # 出错时保守返回 True（要求登录），避免无鉴权放行
            return True

    def register(self, username: str, password: str,
                 role: str = "user") -> dict:
        """注册新用户

        Args:
            username: 用户名
            password: 密码
            role: 角色

        Returns:
            注册结果
        """
        if not username or not password:
            return {"error": "用户名和密码不能为空"}
        if len(username) < 3:
            return {"error": "用户名长度至少3位"}
        pwd_error = self._validate_password_strength(password)
        if pwd_error:
            return {"error": pwd_error}
        if role not in self.ROLES:
            return {"error": f"无效角色: {role}"}

        password_hash, _ = self._hash_password(password)

        conn = self._db.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                (username, password_hash, role)
            )
            conn.commit()
            return {
                "id": cursor.lastrowid,
                "username": username,
                "role": role,
                "message": "注册成功"
            }
        except sqlite3.IntegrityError as e:
            if "UNIQUE" in str(e).upper():
                return {"error": f"用户名 '{username}' 已存在"}
            logger.exception("用户注册失败")
            return {"error": "注册失败，请稍后重试"}

    def _check_lock_status(self, username: str) -> tuple:
        """检查账户锁定状态

        Returns:
            (is_locked, remaining_seconds)
        """
        info = self._failed_attempts.get(username)
        if not info:
            return False, 0
        locked_until = info.get("locked_until", 0)
        if locked_until and time.time() < locked_until:
            remaining = int(locked_until - time.time())
            return True, remaining
        # 锁定已过期，重置
        if locked_until:
            self._failed_attempts.pop(username, None)
        return False, 0

    def _record_failed_attempt(self, username: str) -> None:
        """记录一次登录失败"""
        info = self._failed_attempts.setdefault(username, {"count": 0, "locked_until": 0})
        info["count"] += 1
        if info["count"] >= _MAX_LOGIN_ATTEMPTS:
            info["locked_until"] = time.time() + _LOCK_DURATION_SEC
            log_warning(
                f"账户 '{username}' 已被锁定 {_LOCK_DURATION_SEC}s "
                f"（连续失败 {info['count']} 次）"
            )

    def _clear_failed_attempts(self, username: str) -> None:
        """登录成功后清空失败计数"""
        self._failed_attempts.pop(username, None)

    def login(self, username: str, password: str) -> dict:
        """登录

        Args:
            username: 用户名
            password: 密码

        Returns:
            登录结果（成功含 ``success``/``token``/``user``，失败含 ``error``/可选 ``locked``）。

        Sprint 1 改进：
          - 成功后生成 token 并存入 ``_sessions``，返回给客户端。
          - 客户端在后续请求中通过 ``Authorization: Bearer <token>`` 携带。
        """
        if not username:
            return {"error": "用户名不能为空"}

        # 1. 检查账户锁定状态
        is_locked, remaining = self._check_lock_status(username)
        if is_locked:
            return {
                "error": f"账户已锁定，请 {remaining} 秒后重试",
                "locked": True,
                "remaining_seconds": remaining,
            }

        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cursor.fetchone()

        if not row:
            # 用户名不存在也记录失败（防穷举：不暴露用户存在与否）
            self._record_failed_attempt(username)
            return {"error": "用户名或密码错误"}

        if not self._verify_password(password, row["password_hash"]):
            self._record_failed_attempt(username)
            # 提示剩余尝试次数（不暴露用户是否存在）
            info = self._failed_attempts.get(username, {})
            remaining_attempts = _MAX_LOGIN_ATTEMPTS - info.get("count", 0)
            if remaining_attempts > 0:
                return {
                    "error": f"用户名或密码错误，剩余尝试 {remaining_attempts} 次",
                    "remaining_attempts": remaining_attempts,
                }
            else:
                return {
                    "error": f"账户已锁定，请 {_LOCK_DURATION_SEC} 秒后重试",
                    "locked": True,
                    "remaining_seconds": _LOCK_DURATION_SEC,
                }

        # 2. 登录成功，清空失败计数
        self._clear_failed_attempts(username)

        user_info = {
            "id": row["id"],
            "username": row["username"],
            "role": row["role"],
            "permissions": self.ROLES.get(row["role"], []),
            "login_at": datetime.now().isoformat()
        }

        # 3. 生成 token 并存入 session（Sprint 1：token 化 session）
        token = secrets.token_urlsafe(32)
        self._sessions[token] = {
            "user": user_info,
            "expires_at": time.time() + _TOKEN_TTL_SEC
        }
        # 兼容性：保留 _current_user（用于非 HTTP 场景的向后兼容）
        self._current_user = user_info

        return {
            "success": True,
            "token": token,
            "user": {
                "id": row["id"],
                "username": row["username"],
                "role": row["role"]
            },
            "message": "登录成功"
        }

    def logout(self, token: str = None) -> dict:
        """登出

        Args:
            token: 可选。如果提供，从 ``_sessions`` 中删除对应 token，
                使该 token 立即失效。
        """
        if token and token in self._sessions:
            del self._sessions[token]
        username = self._current_user["username"] if self._current_user else None
        self._current_user = None
        return {
            "success": True,
            "username": username,
            "message": "已登出"
        }

    def get_user_by_token(self, token: str) -> dict | None:
        """根据 token 获取用户信息

        Args:
            token: 客户端携带的 Bearer token。

        Returns:
            用户信息 dict（含 ``permissions``），或 ``None``（token 无效/过期）。

        Side effect:
            - 惰性清理过期 session。
            - 更新 ``_current_user`` 以保持向后兼容（Service 层直接调用时仍可读取）。
        """
        if not token:
            return None

        self._cleanup_expired_sessions()

        session = self._sessions.get(token)
        if not session:
            return None

        # 检查过期
        if time.time() > session.get("expires_at", 0):
            del self._sessions[token]
            return None

        # 更新 _current_user（保持向后兼容）
        user = session.get("user")
        self._current_user = user
        return user

    def _cleanup_expired_sessions(self) -> None:
        """清理过期 session（惰性清理）"""
        now = time.time()
        expired = [t for t, s in self._sessions.items() if now > s.get("expires_at", 0)]
        for t in expired:
            del self._sessions[t]

    def get_current_user(self) -> dict:
        """获取当前用户（兼容性接口，优先使用 token 化方式）"""
        if self._current_user:
            return self._current_user
        return {"error": "未登录"}

    def check_permission(self, user: dict, permission: str) -> bool:
        """检查权限

        Args:
            user: 用户信息
            permission: 权限名称

        Returns:
            是否有权限
        """
        if not user:
            return False
        role = user.get("role", "user")
        permissions = self.ROLES.get(role, [])
        return permission in permissions

    def check_current_user_permission(self, permission: str) -> bool:
        """检查当前用户权限（兼容性接口，基于 _current_user）"""
        return self.check_permission(self._current_user, permission)

    def get_all_users(self) -> list:
        """获取所有用户（管理员功能）"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, role, created_at FROM users")
        return [dict(row) for row in cursor.fetchall()]

    def delete_user(self, user_id: int) -> dict:
        """删除用户（需要管理员权限）"""
        if not self.check_current_user_permission("manage_users"):
            return {"error": "权限不足：需要管理员权限才能删除用户"}
        if self._current_user and self._current_user.get("id") == user_id:
            return {"error": "不能删除自己"}
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        return {"id": user_id, "message": "用户已删除"}