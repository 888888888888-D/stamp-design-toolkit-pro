"""计算引擎统一契约（C02）。

以结构化协议（Protocol）定义所有计算引擎应实现的统一接口，
不强制继承、不破坏既有类/方法签名（红线 5/7）。新增计算引擎只需
在结构上满足 `CalculationContract` 即可被统一调度层识别。
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class CalculationContract(Protocol):
    """所有计算引擎应实现的统一契约。

    任何具备 `calculate(calc_type, params) -> result` 方法的对象都满足该协议，
    可被调度器/缓存层以统一方式调用，而无需修改其继承体系。
    """

    def calculate(self, calc_type: Any, params: dict) -> Any:
        """执行计算并返回结果（具体返回类型由实现决定，通常为 CalcResult）。"""
        ...
