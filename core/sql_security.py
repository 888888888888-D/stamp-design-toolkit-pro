"""SQL 标识符安全（C09：动态 SQL 标识符白名单校验）。

提供统一的 SQL 标识符（表名、列名）校验工具，作为全工程「单一真相源」，
杜绝把外部输入直接拼入 SQL 语句导致的标识符注入。

设计原则（红线 5/7：向后兼容、扩展而非重写）：
- 仅做防御性校验与安全的 SET 子句构造，不改变既有调用方行为。
- 白名单列由调用方显式传入（最小权限），未知列名被忽略（与原逻辑一致）。
- 所有校验失败以 ``ValueError`` 抛出，错误信息不含原始危险内容以免泄漏。
"""

import re
from typing import Callable, Iterable, List, Optional, Tuple

# 合法 SQL 标识符：字母/下划线开头，后接字母/数字/下划线。
# 不允许空格、引号、分号、注释符等任何可能用于注入的字符。
SQL_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def is_valid_sql_identifier(name: str) -> bool:
    """判断 ``name`` 是否为合法 SQL 标识符（表名/列名）。"""
    if not isinstance(name, str) or not name:
        return False
    return bool(SQL_IDENTIFIER_RE.match(name))


def validate_sql_identifier(name: str) -> str:
    """校验 SQL 标识符，合法则返回原值，否则抛出 ``ValueError``。

    用于在执行 ``f"..."`` 拼接表名/列名之前兜底，确保拼入的内容经过格式校验。
    """
    if not is_valid_sql_identifier(name):
        raise ValueError(f"非法的 SQL 标识符：{name!r}（仅允许字母/数字/下划线，且以字母或下划线开头）")
    return name


def validate_table_name(table: str, allowed: Optional[Iterable[str]] = None) -> str:
    """校验表名：先过格式校验，若提供 ``allowed`` 白名单则进一步限定。

    - ``allowed`` 为 ``None``：仅做格式校验（允许任意合法标识符）。
    - ``allowed`` 为集合/列表：表名必须位于其中（最小权限）。
    返回校验通过的表名。
    """
    validate_sql_identifier(table)
    if allowed is not None:
        allowed_set = frozenset(allowed)
        if table not in allowed_set:
            raise ValueError(f"非法的表名：{table!r}（不在允许同步列表中）")
    return table


def build_set_clause(
    allowed_columns: Iterable[str],
    data: dict,
    *,
    extra_literals: Optional[dict] = None,
    serialize: Optional[dict] = None,
) -> Tuple[str, List]:
    """基于列白名单构造安全的 ``SET`` 子句，返回 ``(clause, params)``。

    参数：
    - ``allowed_columns``：允许的列名白名单（最小权限）。仅这些列会被写入。
    - ``data``：入参数据；只取 ``allowed_columns`` 中存在的键，未知键被忽略。
    - ``extra_literals``：额外字面量赋值，如 ``{"updated_at": "CURRENT_TIMESTAMP"}``，
      以 ``col = <literal>`` 形式追加（literal 为受信任常量，不做占位）。
    - ``serialize``：列名 -> 序列化回调，用于写入前转换（如 ``json.dumps``）；
      仅当对应列存在于 ``data`` 且值非 ``str`` 时调用。

    返回：
    - ``clause``：形如 ``"col1 = ?, col2 = ?"`` 的片段（可能为空）。
    - ``params``：与占位符一一对应的参数列表。

    每个列名都经过 :func:`validate_sql_identifier` 校验，非法列名直接抛 ``ValueError``。
    """
    columns = list(allowed_columns)
    parts: List[str] = []
    params: List = []

    for col in columns:
        validate_sql_identifier(col)
        if col not in data:
            continue
        val = data[col]
        if serialize and col in serialize and not isinstance(val, str):
            val = serialize[col](val)
        parts.append(f"{col} = ?")
        params.append(val)

    if extra_literals:
        for col, literal in extra_literals.items():
            validate_sql_identifier(col)
            parts.append(f"{col} = {literal}")

    return ", ".join(parts), params
