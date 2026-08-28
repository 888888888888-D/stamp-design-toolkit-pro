"""
模具设计领域包。

包含原 2 个 terminal_ 前缀的模具设计模块：
    die_design.py    ← terminal_die_design.py     模具设计核心
    strip_layout.py  ← terminal_strip_layout.py   料带排样
"""

from .die_design import (
    DieConfig,
    MoldBaseResult,
    PunchResult,
    DieInsertResult,
    StripperResult,
    GuideResult,
    TerminalDieDesign,
)
from .strip_layout import (
    StripLayoutConfig,
    LayoutResult,
    StationConfig,
    TerminalStripLayout,
)

__all__ = [
    "DieConfig",
    "MoldBaseResult",
    "PunchResult",
    "DieInsertResult",
    "StripperResult",
    "GuideResult",
    "TerminalDieDesign",
    "StripLayoutConfig",
    "LayoutResult",
    "StationConfig",
    "TerminalStripLayout",
]
