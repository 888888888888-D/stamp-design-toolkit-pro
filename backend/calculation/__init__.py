"""
计算领域包。

包含原 terminal_calculation_engine.py：
    engine.py    ← terminal_calculation_engine.py    主计算引擎
"""

from .engine import (
    ContactForceResult,
    SpringbackResult,
    TerminalCalculationEngine,
    UnfoldResult,
    get_terminal_engine,
)

__all__ = [
    "UnfoldResult",
    "SpringbackResult",
    "ContactForceResult",
    "TerminalCalculationEngine",
    "get_terminal_engine",
]
