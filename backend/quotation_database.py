"""
报价数据库模块
提供客户管理、供应商管理、材料价格和加工费管理功能
"""

from typing import Optional

from core.logger import logger
from core.sql_security import build_set_clause


class QuotationDatabase:
    """报价数据库"""

    def __init__(self):
        from backend.database import get_db
        self._db = get_db()

    # ==================== 客户管理 ====================

    def create_customer(self, data: dict) -> dict:
        conn = self._db.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """INSERT INTO quotation_customers (name, contact, phone, email, address, notes)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (data.get("name"), data.get("contact"), data.get("phone"),
                 data.get("email"), data.get("address"), data.get("notes"))
            )
            conn.commit()
            return {"id": cursor.lastrowid, "message": "客户创建成功"}
        except Exception:
            logger.exception("报价数据操作失败")
            return {"error": "报价数据操作失败，请稍后重试"}

    def update_customer(self, customer_id: int, data: dict) -> dict:
        conn = self._db.get_connection()
        cursor = conn.cursor()
        clause, values = build_set_clause(
            ["name", "contact", "phone", "email", "address", "notes"], data
        )
        if not clause:
            return {"error": "没有要更新的字段"}
        values.append(customer_id)
        cursor.execute(f"UPDATE quotation_customers SET {clause} WHERE id = ?", values)
        conn.commit()
        return {"id": customer_id, "message": "客户更新成功"}

    def delete_customer(self, customer_id: int) -> dict:
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM quotation_customers WHERE id = ?", (customer_id,))
        conn.commit()
        return {"id": customer_id, "message": "客户已删除"}

    def get_customers(self, keyword: str = None) -> list:
        conn = self._db.get_connection()
        cursor = conn.cursor()
        if keyword:
            cursor.execute(
                "SELECT * FROM quotation_customers WHERE name LIKE ? OR contact LIKE ?",
                (f"%{keyword}%", f"%{keyword}%")
            )
        else:
            cursor.execute("SELECT * FROM quotation_customers ORDER BY name")
        return [dict(row) for row in cursor.fetchall()]

    def search_customers(self, keyword: str) -> list:
        return self.get_customers(keyword)

    # ==================== 供应商管理 ====================

    def create_supplier(self, data: dict) -> dict:
        conn = self._db.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """INSERT INTO quotation_suppliers (name, contact, phone, email, address, material_types, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (data.get("name"), data.get("contact"), data.get("phone"),
                 data.get("email"), data.get("address"),
                 data.get("material_types"), data.get("notes"))
            )
            conn.commit()
            return {"id": cursor.lastrowid, "message": "供应商创建成功"}
        except Exception:
            logger.exception("报价数据操作失败")
            return {"error": "报价数据操作失败，请稍后重试"}

    def update_supplier(self, supplier_id: int, data: dict) -> dict:
        conn = self._db.get_connection()
        cursor = conn.cursor()
        clause, values = build_set_clause(
            ["name", "contact", "phone", "email", "address", "material_types", "notes"], data
        )
        if not clause:
            return {"error": "没有要更新的字段"}
        values.append(supplier_id)
        cursor.execute(f"UPDATE quotation_suppliers SET {clause} WHERE id = ?", values)
        conn.commit()
        return {"id": supplier_id, "message": "供应商更新成功"}

    def delete_supplier(self, supplier_id: int) -> dict:
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM quotation_suppliers WHERE id = ?", (supplier_id,))
        conn.commit()
        return {"id": supplier_id, "message": "供应商已删除"}

    def get_suppliers(self, keyword: str = None) -> list:
        conn = self._db.get_connection()
        cursor = conn.cursor()
        if keyword:
            cursor.execute(
                "SELECT * FROM quotation_suppliers WHERE name LIKE ? OR material_types LIKE ?",
                (f"%{keyword}%", f"%{keyword}%")
            )
        else:
            cursor.execute("SELECT * FROM quotation_suppliers ORDER BY name")
        return [dict(row) for row in cursor.fetchall()]

    def search_suppliers(self, keyword: str) -> list:
        return self.get_suppliers(keyword)

    # ==================== 材料价格管理 ====================

    def set_material_price(self, material_name: str, unit_price: float,
                           supplier_id: int = None, unit: str = "kg",
                           price_date: str = None) -> dict:
        conn = self._db.get_connection()
        cursor = conn.cursor()

        # 将旧价格标记为非当前
        cursor.execute(
            "UPDATE material_prices SET is_current = 0 WHERE material_name = ?",
            (material_name,)
        )

        from datetime import datetime
        if price_date is None:
            price_date = datetime.now().strftime("%Y-%m-%d")

        cursor.execute(
            """INSERT INTO material_prices (material_name, supplier_id, unit_price, unit, price_date, is_current)
               VALUES (?, ?, ?, ?, ?, 1)""",
            (material_name, supplier_id, unit_price, unit, price_date)
        )
        conn.commit()
        return {"id": cursor.lastrowid, "message": "材料价格设置成功"}

    def get_material_price(self, material_name: str, include_history: bool = False) -> list:
        conn = self._db.get_connection()
        cursor = conn.cursor()
        if include_history:
            cursor.execute(
                "SELECT * FROM material_prices WHERE material_name = ? ORDER BY price_date DESC",
                (material_name,)
            )
        else:
            cursor.execute(
                "SELECT * FROM material_prices WHERE material_name = ? AND is_current = 1",
                (material_name,)
            )
        return [dict(row) for row in cursor.fetchall()]

    def get_material_price_history(self, material_name: str) -> list:
        return self.get_material_price(material_name, include_history=True)

    # ==================== 加工费管理 ====================

    def set_processing_fee(self, process_type: str, complexity: str,
                           unit_price: float, unit: str = "hour") -> dict:
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO processing_fees (process_type, complexity, unit_price, unit)
               VALUES (?, ?, ?, ?)""",
            (process_type, complexity, unit_price, unit)
        )
        conn.commit()
        return {"id": cursor.lastrowid, "message": "加工费设置成功"}

    def get_processing_fees(self, process_type: str = None) -> list:
        conn = self._db.get_connection()
        cursor = conn.cursor()
        if process_type:
            cursor.execute(
                "SELECT * FROM processing_fees WHERE process_type = ? ORDER BY complexity",
                (process_type,)
            )
        else:
            cursor.execute("SELECT * FROM processing_fees ORDER BY process_type, complexity")
        return [dict(row) for row in cursor.fetchall()]

    # ==================== Excel导入导出 ====================

    def import_from_excel(self, file_path: str, data_type: str) -> dict:
        """从Excel导入数据"""
        try:
            import openpyxl
            wb = openpyxl.load_workbook(file_path)
            ws = wb.active
            rows = list(ws.iter_rows(values_only=True))
            if len(rows) < 2:
                return {"error": "Excel文件为空或只有表头"}

            headers = [str(h).strip() if h else "" for h in rows[0]]
            count = 0

            for row in rows[1:]:
                data = {}
                for i, header in enumerate(headers):
                    if i < len(row) and header:
                        data[header] = row[i]

                if data_type == "materials":
                    result = self._db.add_material(data)
                elif data_type == "customers":
                    result = self.create_customer(data)
                elif data_type == "suppliers":
                    result = self.create_supplier(data)
                else:
                    continue

                if "error" not in result:
                    count += 1

            return {"imported_count": count, "message": f"成功导入{count}条数据"}
        except ImportError:
            return {"error": "请安装openpyxl库: pip install openpyxl"}
        except Exception:
            logger.exception("报价数据操作失败")
            return {"error": "报价数据操作失败，请稍后重试"}

    def export_to_excel(self, data_type: str, file_path: str) -> str:
        """导出到Excel"""
        try:
            import openpyxl
            wb = openpyxl.Workbook()
            ws = wb.active

            if data_type == "materials":
                data = self._db.export_materials_to_json()
                if data:
                    headers = list(data[0].keys())
                    ws.append(headers)
                    for row in data:
                        ws.append(list(row.values()))
            elif data_type == "customers":
                data = self.get_customers()
                if data:
                    headers = list(data[0].keys())
                    ws.append(headers)
                    for row in data:
                        ws.append(list(row.values()))
            elif data_type == "suppliers":
                data = self.get_suppliers()
                if data:
                    headers = list(data[0].keys())
                    ws.append(headers)
                    for row in data:
                        ws.append(list(row.values()))

            wb.save(file_path)
            return file_path
        except ImportError:
            raise ImportError("请安装openpyxl库: pip install openpyxl")