"""
项目管理模块
提供项目的创建、更新、删除和状态跟踪功能
"""

from datetime import datetime
from typing import Optional

from core.logger import logger
from core.sql_security import build_set_clause


class ProjectManager:
    """项目管理器"""

    PROJECT_STATUSES = ["active", "paused", "completed", "cancelled"]

    def __init__(self):
        from backend.database import get_db
        self._db = get_db()

    def create_project(self, name: str, description: str = "",
                       customer: str = "") -> dict:
        """创建项目"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """INSERT INTO projects (name, description, customer, status)
                   VALUES (?, ?, ?, 'active')""",
                (name, description, customer)
            )
            conn.commit()
            return {
                "id": cursor.lastrowid,
                "name": name,
                "status": "active",
                "message": "项目创建成功",
                "created_at": datetime.now().isoformat()
            }
        except Exception:
            logger.exception("项目操作失败")
            return {"error": "项目操作失败，请稍后重试"}

    def update_project(self, project_id: int, data: dict) -> dict:
        """更新项目"""
        # 先检查 data 中是否有任何白名单字段（避免空更新只刷 updated_at）
        allowed = ["name", "description", "customer", "status"]
        if not any(col in data for col in allowed):
            return {"error": "没有要更新的字段"}
        conn = self._db.get_connection()
        cursor = conn.cursor()
        clause, values = build_set_clause(
            allowed, data,
            extra_literals={"updated_at": "CURRENT_TIMESTAMP"},
        )
        if not clause:
            return {"error": "没有要更新的字段"}
        values.append(project_id)
        cursor.execute(f"UPDATE projects SET {clause} WHERE id = ?", values)
        conn.commit()
        return {"id": project_id, "message": "项目更新成功"}

    def delete_project(self, project_id: int) -> dict:
        """删除项目"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        conn.commit()
        return {"id": project_id, "message": "项目已删除"}

    def get_project(self, project_id: int) -> dict:
        """获取单个项目"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM projects WHERE id = ?", (project_id,))
        row = cursor.fetchone()
        if row:
            return dict(row)
        return {"error": "项目不存在"}

    def get_project_list(self, status: str = None) -> list:
        """获取项目列表"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        if status:
            cursor.execute(
                "SELECT * FROM projects WHERE status = ? ORDER BY updated_at DESC",
                (status,)
            )
        else:
            cursor.execute("SELECT * FROM projects ORDER BY updated_at DESC")
        return [dict(row) for row in cursor.fetchall()]

    def track_project_status(self, project_id: int = None) -> dict:
        """跟踪项目状态"""
        if project_id:
            project = self.get_project(project_id)
            if "error" in project:
                return project
            return {"project": project}

        projects = self.get_project_list()
        status_count = {}
        for p in projects:
            s = p.get("status", "active")
            status_count[s] = status_count.get(s, 0) + 1

        return {
            "total": len(projects),
            "by_status": status_count,
            "active": status_count.get("active", 0),
            "completed": status_count.get("completed", 0),
            "tracked_at": datetime.now().isoformat()
        }

    def set_project_status(self, project_id: int, status: str) -> dict:
        """设置项目状态"""
        if status not in self.PROJECT_STATUSES:
            return {"error": f"无效状态: {status}，有效状态: {self.PROJECT_STATUSES}"}
        return self.update_project(project_id, {"status": status})