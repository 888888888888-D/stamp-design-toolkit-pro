"""AI 集成服务 —— 封装 backend.ai_integration / ai_cad_center / ai_drawing_review / ai_workbench / terminal_llm_adapter"""

from __future__ import annotations

from typing import Generator

from core.logger import logger


class AIService:
    """AI 集成服务"""

    def __init__(self) -> None:
        self._integration = None
        self._cad_center = None
        self._drawing_review = None
        self._workbench = None
        self._llm_adapter = None

    @property
    def integration(self):
        if self._integration is None:
            try:
                from backend.ai_integration import AIIntegration
                self._integration = AIIntegration()
            except Exception:
                logger.exception("初始化 AIIntegration 失败")
        return self._integration

    @property
    def cad_center(self):
        if self._cad_center is None:
            try:
                from backend.ai_cad_center import AICadCenter
                self._cad_center = AICadCenter()
            except Exception:
                logger.exception("初始化 AICadCenter 失败")
        return self._cad_center

    @property
    def drawing_review(self):
        if self._drawing_review is None:
            try:
                from backend.ai_drawing_review import AIDrawingReview
                self._drawing_review = AIDrawingReview()
            except Exception:
                logger.exception("初始化 AIDrawingReview 失败")
        return self._drawing_review

    @property
    def workbench(self):
        if self._workbench is None:
            try:
                from backend.ai_workbench import AIWorkbench
                self._workbench = AIWorkbench()
            except Exception:
                logger.exception("初始化 AIWorkbench 失败")
        return self._workbench

    # ------------------------------------------------------------------
    # 对话
    # ------------------------------------------------------------------
    def chat(self, message: str, context: dict | None = None) -> str:
        """同步对话"""
        try:
            if self.integration is None:
                return "AI 服务未初始化"
            if hasattr(self.integration, "chat"):
                return self.integration.chat(message, context or {}) or ""
            return ""
        except (ValueError, RuntimeError) as e:
            # 配置类错误（未配置密钥）与供应商错误（HTTP 401/429 等）：
            # 透传原始提示，告知用户解决途径
            logger.warning(f"AI 对话失败: {e}")
            return f"AI 对话失败：{str(e)[:300]}"
        except Exception:
            logger.exception("AI 对话失败")
            return "AI 对话失败，请稍后重试"

    def chat_stream(self, message: str, context: dict | None = None) -> Generator[str, None, None]:
        """流式对话（生成器）"""
        try:
            if self.integration is None:
                yield "AI 服务未初始化"
                return
            if hasattr(self.integration, "chat_stream"):
                yield from self.integration.chat_stream(message, context or {})
            else:
                # 退化为同步
                yield self.chat(message, context)
        except (ValueError, RuntimeError) as e:
            # 配置类错误（未配置密钥）与供应商错误（HTTP 401/429 等）：
            # 透传原始提示，告知用户解决途径
            logger.warning(f"AI 流式对话失败: {e}")
            yield f"AI 对话失败：{str(e)[:300]}"
        except Exception:
            logger.exception("AI 流式对话失败")
            yield "AI 对话失败，请稍后重试"

    # ------------------------------------------------------------------
    # 提示词与会话
    # ------------------------------------------------------------------
    def get_prompts(self) -> list[dict]:
        try:
            if self.integration and hasattr(self.integration, "get_prompts"):
                return self.integration.get_prompts() or []
        except Exception:
            pass
        return []

    def add_prompt(self, data: dict) -> int | None:
        try:
            if self.integration and hasattr(self.integration, "add_prompt"):
                return self.integration.add_prompt(data)
        except Exception:
            pass
        return None

    def delete_prompt(self, prompt_id: int) -> bool:
        try:
            if self.integration and hasattr(self.integration, "delete_prompt"):
                return self.integration.delete_prompt(prompt_id)
        except Exception:
            pass
        return False

    def get_sessions(self) -> list[dict]:
        try:
            if self.integration and hasattr(self.integration, "get_sessions"):
                return self.integration.get_sessions() or []
        except Exception:
            pass
        return []

    def create_session(self, title: str = "") -> int | None:
        try:
            if self.integration and hasattr(self.integration, "create_session"):
                return self.integration.create_session(title)
        except Exception:
            pass
        return None

    def delete_session(self, session_id: int) -> bool:
        try:
            if self.integration and hasattr(self.integration, "delete_session"):
                return self.integration.delete_session(session_id)
        except Exception:
            pass
        return False

    # ------------------------------------------------------------------
    # CAD 智能辅助
    # ------------------------------------------------------------------
    def analyze_drawing(self, drawing_id: int) -> dict:
        try:
            if self.drawing_review and hasattr(self.drawing_review, "analyze"):
                return self.drawing_review.analyze(drawing_id) or {}
        except Exception as e:
            logger.warning(f"AI 审图失败: {e}")
        return {}

    def suggest_design(self, params: dict) -> dict:
        try:
            if self.workbench and hasattr(self.workbench, "suggest"):
                return self.workbench.suggest(params) or {}
        except Exception as e:
            logger.warning(f"AI 设计建议失败: {e}")
        return {}

    def generate_cad_command(self, intent: str) -> str:
        try:
            if self.cad_center and hasattr(self.cad_center, "generate_command"):
                return self.cad_center.generate_command(intent) or ""
        except Exception as e:
            logger.warning(f"AI CAD 命令生成失败: {e}")
        return ""
