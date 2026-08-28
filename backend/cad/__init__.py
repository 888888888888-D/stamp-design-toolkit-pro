"""
CAD 绘图领域包。

整合原 5 个 terminal_ 前缀的 CAD 相关模块：
    drawer.py          ← terminal_cad_drawer.py     核心绘图引擎
    drawing_tools.py   ← terminal_drawing_tools.py   绘图工具集
    symbol_tools.py    ← terminal_symbol_tools.py    符号标注工具
    text_tools.py      ← terminal_text_block_tools.py 文字块工具
    layer_manager.py   ← terminal_layer_manager.py   图层管理
    style_manager.py   ← terminal_style_manager.py   样式管理
"""

from .drawer import TerminalCADDrawer
from .drawing_tools import DrawingEditTools, get_drawing_tools
from .symbol_tools import SymbolAnnotationTools, get_symbol_tools
from .text_tools import TextBlockTools, get_text_block_tools
from .layer_manager import LayerManager, get_layer_manager
from .style_manager import StyleManager, get_style_manager

__all__ = [
    "TerminalCADDrawer",
    "DrawingEditTools",
    "get_drawing_tools",
    "SymbolAnnotationTools",
    "get_symbol_tools",
    "TextBlockTools",
    "get_text_block_tools",
    "LayerManager",
    "get_layer_manager",
    "StyleManager",
    "get_style_manager",
]
