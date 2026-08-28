"""图纸管理服务 —— 封装 backend.drawing_manager"""

from __future__ import annotations

from typing import Optional

from core.logger import logger


class DrawingService:
    """图纸管理服务"""

    def __init__(self) -> None:
        self._manager = None

    @property
    def manager(self):
        if self._manager is None:
            try:
                from backend.drawing_manager import DrawingManager
                self._manager = DrawingManager()
            except Exception:
                logger.exception("初始化 DrawingManager 失败")
        return self._manager

    def upload_drawing(self, file_path: str, metadata: dict | None = None) -> int | None:
        try:
            if self.manager and hasattr(self.manager, "upload_drawing"):
                return self.manager.upload_drawing(file_path, metadata or {})
        except Exception as e:
            logger.warning(f"上传图纸失败: {e}")
        return None

    def batch_upload(self, file_paths: list[str]) -> list[int]:
        try:
            if self.manager and hasattr(self.manager, "batch_upload"):
                return self.manager.batch_upload(file_paths) or []
        except Exception as e:
            logger.warning(f"批量上传图纸失败: {e}")
        return []

    def get_drawing(self, drawing_id: int) -> dict | None:
        try:
            if self.manager and hasattr(self.manager, "get_drawing"):
                return self.manager.get_drawing(drawing_id)
        except Exception as e:
            logger.warning(f"获取图纸失败: {e}")
        return None

    def get_drawings(self, limit: int = 50, category: str = "") -> list[dict]:
        try:
            if self.manager and hasattr(self.manager, "get_drawings"):
                return self.manager.get_drawings(limit=limit, category=category) or []
        except Exception as e:
            logger.warning(f"获取图纸列表失败: {e}")
        return []

    def search_drawings(self, keyword: str) -> list[dict]:
        try:
            if self.manager and hasattr(self.manager, "search_drawings"):
                return self.manager.search_drawings(keyword) or []
        except Exception as e:
            logger.warning(f"搜索图纸失败: {e}")
        return []

    def delete_drawing(self, drawing_id: int) -> bool:
        try:
            if self.manager and hasattr(self.manager, "delete_drawing"):
                return self.manager.delete_drawing(drawing_id)
        except Exception as e:
            logger.warning(f"删除图纸失败: {e}")
        return False

    def auto_classify(self, drawing_id: int) -> str:
        try:
            if self.manager and hasattr(self.manager, "auto_classify"):
                return self.manager.auto_classify(drawing_id) or ""
        except Exception as e:
            logger.warning(f"自动分类图纸失败: {e}")
        return ""

    def add_version(self, drawing_id: int, file_path: str, comment: str = "") -> int | None:
        try:
            if self.manager and hasattr(self.manager, "add_version"):
                return self.manager.add_version(drawing_id, file_path, comment)
        except Exception as e:
            logger.warning(f"添加图纸版本失败: {e}")
        return None

    def get_versions(self, drawing_id: int) -> list[dict]:
        try:
            if self.manager and hasattr(self.manager, "get_versions"):
                return self.manager.get_versions(drawing_id) or []
        except Exception as e:
            logger.warning(f"获取图纸版本失败: {e}")
        return []

    def preview_drawing(self, drawing_id: int) -> Optional[str]:
        """获取图纸预览图路径"""
        try:
            if self.manager and hasattr(self.manager, "preview_drawing"):
                return self.manager.preview_drawing(drawing_id)
        except Exception as e:
            logger.warning(f"获取图纸预览失败: {e}")
        return None

    def get_supported_formats(self) -> list[str]:
        try:
            if self.manager and hasattr(self.manager, "get_supported_formats"):
                return self.manager.get_supported_formats() or []
        except Exception:
            return [".dxf", ".dwg", ".pdf", ".png", ".jpg"]
