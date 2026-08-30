"""
AI 领域包。

当前仅包含原 terminal_llm_adapter.py：
    llm_adapter.py    ← terminal_llm_adapter.py    LLM 适配器

注意：现有 ai_integration.py / ai_workbench.py / ai_cad_center.py 暂未整合到此包，
保留在 backend/ 根目录。后续可逐步迁移。
"""

from .llm_adapter import LLMAdapter, LLMProvider, get_llm_adapter

__all__ = ["LLMProvider", "LLMAdapter", "get_llm_adapter"]
