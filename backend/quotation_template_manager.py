"""
报价模板管理模块
提供报价模板的CRUD、列配置、公式管理和导入导出功能
"""

import json
from typing import Optional

from core.logger import logger
from core.sql_security import build_set_clause


class QuotationTemplateManager:
    """报价模板管理器"""

    def __init__(self):
        from backend.database import get_db
        self._db = get_db()

    def create_template(self, name: str, description: str = "",
                        columns_config: list = None,
                        formulas: dict = None) -> dict:
        """创建模板"""
        conn = self._db._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """INSERT INTO quotation_templates (name, description, columns_config, formulas)
                   VALUES (?, ?, ?, ?)""",
                (name, description,
                 json.dumps(columns_config or [], ensure_ascii=False),
                 json.dumps(formulas or {}, ensure_ascii=False))
            )
            conn.commit()
            return {"id": cursor.lastrowid, "message": "模板创建成功"}
        except Exception:
            logger.exception("报价模板操作失败")
            return {"error": "报价模板操作失败，请稍后重试"}

    def update_template(self, template_id: int, data: dict) -> dict:
        """更新模板"""
        conn = self._db._get_connection()
        cursor = conn.cursor()
        clause, values = build_set_clause(
            ["name", "description", "columns_config", "formulas"], data,
            extra_literals={"updated_at": "CURRENT_TIMESTAMP"},
            serialize={
                "columns_config": lambda v: json.dumps(v, ensure_ascii=False),
                "formulas": lambda v: json.dumps(v, ensure_ascii=False),
            },
        )
        if not clause:
            return {"error": "没有要更新的字段"}
        values.append(template_id)
        cursor.execute(f"UPDATE quotation_templates SET {clause} WHERE id = ?", values)
        conn.commit()
        return {"id": template_id, "message": "模板更新成功"}

    def delete_template(self, template_id: int) -> dict:
        """删除模板"""
        conn = self._db._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM quotation_templates WHERE id = ?", (template_id,))
        conn.commit()
        return {"id": template_id, "message": "模板已删除"}

    def get_template(self, template_id: int) -> dict:
        """获取单个模板"""
        conn = self._db._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM quotation_templates WHERE id = ?", (template_id,))
        row = cursor.fetchone()
        if row:
            d = dict(row)
            try:
                d["columns_config"] = json.loads(d["columns_config"])
            except (json.JSONDecodeError, TypeError):
                pass
            try:
                d["formulas"] = json.loads(d["formulas"])
            except (json.JSONDecodeError, TypeError):
                pass
            return d
        return {"error": "模板不存在"}

    def get_all_templates(self) -> list:
        """获取所有模板"""
        conn = self._db._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM quotation_templates ORDER BY updated_at DESC")
        result = []
        for row in cursor.fetchall():
            d = dict(row)
            try:
                d["columns_config"] = json.loads(d["columns_config"])
            except (json.JSONDecodeError, TypeError):
                pass
            try:
                d["formulas"] = json.loads(d["formulas"])
            except (json.JSONDecodeError, TypeError):
                pass
            result.append(d)
        return result

    def copy_template(self, template_id: int, new_name: str) -> dict:
        """复制模板"""
        original = self.get_template(template_id)
        if "error" in original:
            return original
        return self.create_template(
            name=new_name,
            description=f"复制自: {original.get('name', '')}",
            columns_config=original.get("columns_config", []),
            formulas=original.get("formulas", {})
        )

    def export_template(self, template_id: int, file_path: str) -> str:
        """导出模板为JSON"""
        template = self.get_template(template_id)
        if "error" in template:
            raise ValueError(template["error"])
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(template, f, ensure_ascii=False, indent=2, default=str)
        return file_path

    def import_template(self, file_path: str) -> dict:
        """从JSON导入模板"""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return self.create_template(
            name=data.get("name", "导入模板"),
            description=data.get("description", ""),
            columns_config=data.get("columns_config", []),
            formulas=data.get("formulas", {})
        )

    def set_columns_config(self, template_id: int, columns: list) -> dict:
        """设置列配置"""
        return self.update_template(template_id, {"columns_config": columns})

    def set_formulas(self, template_id: int, formulas: dict) -> dict:
        """设置公式"""
        return self.update_template(template_id, {"formulas": formulas})

    def get_default_columns(self) -> list:
        """获取默认列配置"""
        return [
            {"key": "item_no", "label": "序号", "width": 60, "type": "number"},
            {"key": "name", "label": "项目名称", "width": 200, "type": "text"},
            {"key": "spec", "label": "规格", "width": 120, "type": "text"},
            {"key": "material", "label": "材料", "width": 100, "type": "text"},
            {"key": "quantity", "label": "数量", "width": 80, "type": "number"},
            {"key": "unit_price", "label": "单价", "width": 100, "type": "number"},
            {"key": "total_price", "label": "总价", "width": 120, "type": "formula"},
            {"key": "remark", "label": "备注", "width": 150, "type": "text"},
        ]