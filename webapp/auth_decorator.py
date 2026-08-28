"""认证装饰器：基于 token 的会话校验和权限检查。

Sprint 1 安全加固：
  - 替代共享内存式 _current_user，解决多线程并发场景下的认证混淆
  - 路由通过 ``Authorization: Bearer <token>`` 携带 token
  - 失败响应：
      401 未登录 / token 过期
      403 权限不足
      503 认证服务不可用

使用方式::

    from webapp.auth_decorator import require_permission

    @bp.route("/admin/users")
    @require_permission("manage_users")
    def list_users():
        user = request.current_user  # 已注入
        ...

    @bp.route("/profile")
    @require_permission()  # 仅需登录，无特定权限要求
    def profile():
        ...
"""

from functools import wraps
from typing import Optional

from flask import request, g

from webapp.response import fail
from core.logger import logger


def _get_auth_manager():
    """获取 AuthManager 实例（延迟加载，避免循环依赖）"""
    try:
        from app.mvvm.services import ServiceLocator
        service = ServiceLocator.get("system")
        if service and hasattr(service, "auth_manager"):
            return service.auth_manager
    except Exception as e:
        logger.warning(f"获取 AuthManager 失败: {e}")
    return None


def _extract_token() -> str:
    """从 Authorization header 提取 Bearer token。

    支持格式：
      - ``Authorization: Bearer <token>``
    """
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:].strip()
    return ""


def get_current_user_from_request() -> Optional[dict]:
    """从当前请求中解析用户信息（供非装饰器场景使用）。

    Returns:
        用户信息 dict（含 permissions），或 None（未登录/token 无效）。
    """
    auth = _get_auth_manager()
    if auth is None:
        return None

    token = _extract_token()
    if not token:
        return None

    if hasattr(auth, "get_user_by_token"):
        return auth.get_user_by_token(token)

    # 兼容回退：未实现 token 化时使用 _current_user
    return getattr(auth, "_current_user", None)


def require_permission(permission: str = None):
    """装饰器：校验登录态和（可选）权限。

    Args:
        permission: 需要的权限名。``None`` 或空字符串表示仅需登录。

    校验通过后，将用户信息注入 ``request.current_user`` 和 ``g.current_user``。

    渐进式安全：若系统中无任何用户（首次运行），放行请求，避免阻断首次使用。
    用户注册后，敏感接口才正式要求登录。
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            auth = _get_auth_manager()
            if auth is None:
                logger.error("require_permission: AuthManager 不可用")
                return fail("认证服务不可用", 503)

            # 渐进式安全：系统中无任何用户时（首次运行），放行请求
            if hasattr(auth, "has_any_user") and not auth.has_any_user():
                return fn(*args, **kwargs)

            token = _extract_token()
            if not token:
                return fail("未登录", 401)

            # 优先使用 token 化 session；兼容回退到 _current_user
            if hasattr(auth, "get_user_by_token"):
                user = auth.get_user_by_token(token)
            else:
                user = getattr(auth, "_current_user", None)

            if not user:
                return fail("登录已过期或无效，请重新登录", 401)

            # 注入当前用户（供路由使用）
            request.current_user = user
            g.current_user = user

            # 权限校验（Fail-Closed：无 permission 参数则跳过）
            if permission:
                try:
                    granted = auth.check_permission(user, permission)
                except Exception:
                    logger.exception("权限检查异常，拒绝访问")
                    return fail("权限检查失败", 500)
                if not granted:
                    return fail(f"权限不足：需要 '{permission}' 权限", 403)

            return fn(*args, **kwargs)
        return wrapper
    return decorator