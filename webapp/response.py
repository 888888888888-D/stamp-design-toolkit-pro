"""统一响应格式 —— {success, data, error}

Service 方法可能返回：
  - 纯数据 dict / list / 基础类型 → ok()
  - 含 "error" 键的 dict → fail()
本模块提供 normalize() 辅助函数自动归一化。

输入验证辅助：
  - parse_int_arg  从 request.args 解析整数并校验范围，返回 (value, error_msg)
  - require_fields 校验 JSON body 必填字段，返回 error_msg 或 None
"""

from __future__ import annotations

from typing import Any

from flask import jsonify, request


def ok(data: Any = None, meta: dict | None = None):
    """成功响应"""
    payload = {"success": True, "data": data, "error": None}
    if meta:
        payload["meta"] = meta
    return jsonify(payload)


def fail(error: str, status: int = 400, data: Any = None):
    """失败响应"""
    return jsonify({"success": False, "data": data, "error": error}), status


def normalize(service_result: Any):
    """归一化 Service 返回值

    - None / [] / {} / 0 / False → ok(data=null/[]/0/False)
    - dict 含 "error" 键 → fail(error)
    - 其他 → ok(data)
    """
    if isinstance(service_result, dict) and "error" in service_result:
        err = service_result.get("error") or "操作失败"
        return fail(str(err), 400)
    return ok(service_result)


def parse_int_arg(
    name: str,
    default: int,
    *,
    min_val: int = 0,
    max_val: int = 1000,
) -> tuple[int, str | None]:
    """从 ``request.args`` 解析整数并校验范围。

    Args:
        name: 查询参数名。
        default: 参数缺失时的默认值（仍会校验范围）。
        min_val: 允许的最小值（含）。
        max_val: 允许的最大值（含），防止过大值导致全表扫描 DoS。

    Returns:
        ``(value, error_msg)`` — ``error_msg`` 为 ``None`` 表示解析成功。
        非数字输入或超范围时返回错误信息，调用方应转为 ``fail(err, 400)``。

    用法::

        limit, err = parse_int_arg("limit", 50, min_val=1, max_val=500)
        if err:
            return fail(err, 400)
    """
    raw = request.args.get(name, default)
    try:
        value = int(raw)
    except (ValueError, TypeError):
        return default, f"参数 {name} 必须是整数"
    if value < min_val:
        return min_val, f"参数 {name} 不能小于 {min_val}"
    if value > max_val:
        return max_val, f"参数 {name} 不能大于 {max_val}"
    return value, None


def require_fields(data: dict, fields: list[str]) -> str | None:
    """校验 JSON body 必填字段非空。

    Args:
        data: 请求体 dict。
        fields: 必填字段名列表。

    Returns:
        缺失字段的错误信息，或 ``None`` 表示全部通过。
        空字符串、``None``、空列表均视为缺失。
    """
    missing = [f for f in fields if not data.get(f)]
    if missing:
        return f"缺少必填字段: {', '.join(missing)}"
    return None
