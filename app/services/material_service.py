"""材料库服务 —— 封装 backend.database（materials 表） + core.common_data

为 ViewModel 提供：
  - 获取材料列表
  - 搜索材料
  - 添加/更新/删除材料
  - 导入/导出材料库
"""

from __future__ import annotations

from typing import Any

from core.logger import logger


class MaterialService:
    """材料库服务（单例，通过 ServiceLocator 获取）"""

    def __init__(self) -> None:
        self._db = None

    @property
    def db(self):
        if self._db is None:
            try:
                from backend.database import get_db
                self._db = get_db()
            except Exception:
                logger.exception("初始化数据库失败")
        return self._db

    # ------------------------------------------------------------------
    # 查询
    # ------------------------------------------------------------------
    def get_materials(self, category: str = "") -> list[dict]:
        """获取材料列表"""
        try:
            if self.db is None:
                return []
            if hasattr(self.db, "get_all_materials"):
                return self.db.get_all_materials(category=category) if category else self.db.get_all_materials()
            return []
        except Exception as e:
            logger.warning(f"获取材料列表失败: {e}")
            return []

    def get_unified_materials(self) -> list[dict]:
        """获取统一材料库（materials + terminal_material 合并）"""
        try:
            if self.db is not None and hasattr(self.db, "get_unified_materials"):
                return self.db.get_unified_materials() or []
            return self.get_materials()
        except Exception as e:
            logger.warning(f"获取统一材料库失败: {e}")
            return []

    def search_materials(self, keyword: str) -> list[dict]:
        """搜索材料"""
        try:
            if self.db is None:
                return []
            if hasattr(self.db, "search_materials"):
                return self.db.search_materials(keyword) or []
            # 退化：本地过滤
            all_mats = self.get_materials()
            kw = keyword.lower()
            return [m for m in all_mats if kw in str(m).lower()]
        except Exception as e:
            logger.warning(f"搜索材料失败: {e}")
            return []

    def get_material_by_id(self, material_id: int) -> dict | None:
        try:
            if self.db is None:
                return None
            all_mats = self.get_materials()
            return next((m for m in all_mats if m.get("id") == material_id), None)
        except Exception as e:
            logger.warning(f"获取材料失败: {e}")
            return None

    # ------------------------------------------------------------------
    # 增删改
    # ------------------------------------------------------------------
    def add_material(self, data: dict) -> int | None:
        """添加材料，返回新ID"""
        try:
            if self.db is None:
                return None
            if hasattr(self.db, "add_material"):
                return self.db.add_material(data)
        except Exception as e:
            logger.warning(f"添加材料失败: {e}")
        return None

    def update_material(self, material_id: int, data: dict) -> bool:
        try:
            if self.db is None:
                return False
            if hasattr(self.db, "update_material"):
                return self.db.update_material(material_id, data)
        except Exception as e:
            logger.warning(f"更新材料失败: {e}")
        return False

    def delete_material(self, material_id: int) -> bool:
        try:
            if self.db is None:
                return False
            if hasattr(self.db, "delete_material"):
                return self.db.delete_material(material_id)
        except Exception as e:
            logger.warning(f"删除材料失败: {e}")
        return False

    # ------------------------------------------------------------------
    # 导入导出
    # ------------------------------------------------------------------
    def import_materials(self, file_path: str) -> int:
        """导入材料库，返回导入数量"""
        try:
            if self.db is None:
                return 0
            if hasattr(self.db, "import_materials_from_json"):
                import json
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return self.db.import_materials_from_json(data)
        except Exception as e:
            logger.warning(f"导入材料失败: {e}")
        return 0

    def export_materials(self, file_path: str) -> bool:
        try:
            if self.db is None:
                return False
            if hasattr(self.db, "export_materials_to_json"):
                import json
                data = self.db.export_materials_to_json()
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                return True
        except Exception as e:
            logger.warning(f"导出材料失败: {e}")
        return False

    # ------------------------------------------------------------------
    # 内置材料数据（core/common_data.py）
    # ------------------------------------------------------------------
    def get_builtin_materials(self) -> list[dict]:
        """获取内置材料数据库（不依赖SQLite）"""
        try:
            from core.common_data import MATERIAL_DB
            if isinstance(MATERIAL_DB, list):
                return MATERIAL_DB
            if isinstance(MATERIAL_DB, dict):
                return [{"name": k, **v} for k, v in MATERIAL_DB.items()]
            return []
        except Exception as e:
            logger.warning(f"获取内置材料数据失败: {e}")
            return []

    def get_spring_table(self) -> list[dict]:
        """获取弹簧规格表"""
        try:
            from core.common_data import SPRING_TABLE
            if isinstance(SPRING_TABLE, list):
                return SPRING_TABLE
            if isinstance(SPRING_TABLE, dict):
                return [{"spec": k, **v} for k, v in SPRING_TABLE.items()]
            return []
        except Exception:
            return []
