"""项目管理服务 —— 封装 backend.project_manager"""

from __future__ import annotations

from core.logger import logger


class ProjectService:
    """项目管理服务"""

    def __init__(self) -> None:
        self._manager = None

    @property
    def manager(self):
        if self._manager is None:
            try:
                from backend.project_manager import ProjectManager
                self._manager = ProjectManager()
            except Exception:
                logger.exception("初始化 ProjectManager 失败")
        return self._manager

    def create_project(self, data: dict) -> int | None:
        try:
            if self.manager and hasattr(self.manager, "create_project"):
                return self.manager.create_project(data)
        except Exception as e:
            logger.warning(f"创建项目失败: {e}")
        return None

    def update_project(self, project_id: int, data: dict) -> bool:
        try:
            if self.manager and hasattr(self.manager, "update_project"):
                return self.manager.update_project(project_id, data)
        except Exception as e:
            logger.warning(f"更新项目失败: {e}")
        return False

    def delete_project(self, project_id: int) -> bool:
        try:
            if self.manager and hasattr(self.manager, "delete_project"):
                return self.manager.delete_project(project_id)
        except Exception as e:
            logger.warning(f"删除项目失败: {e}")
        return False

    def get_project(self, project_id: int) -> dict | None:
        try:
            if self.manager and hasattr(self.manager, "get_project"):
                return self.manager.get_project(project_id)
        except Exception as e:
            logger.warning(f"获取项目失败: {e}")
        return None

    def get_projects(self, limit: int = 50, status: str = "") -> list[dict]:
        try:
            if self.manager and hasattr(self.manager, "get_projects"):
                return self.manager.get_projects(limit=limit, status=status) or []
        except Exception as e:
            logger.warning(f"获取项目列表失败: {e}")
        return []

    def set_status(self, project_id: int, status: str) -> bool:
        try:
            if self.manager and hasattr(self.manager, "set_status"):
                return self.manager.set_status(project_id, status)
        except Exception as e:
            logger.warning(f"设置项目状态失败: {e}")
        return False

    def track_status(self, project_id: int) -> dict | None:
        try:
            if self.manager and hasattr(self.manager, "track_status"):
                return self.manager.track_status(project_id)
        except Exception as e:
            logger.warning(f"跟踪项目状态失败: {e}")
        return None
