"""
ERP集成模块
提供材料数据同步、客户数据同步和从ERP导入数据的功能
"""

import json
from datetime import datetime

from core.logger import logger
from core.sql_security import validate_table_name


class ERPIntegration:
    """ERP集成"""

    def __init__(self, erp_config: dict = None):
        self._erp_config = erp_config or {}
        self._password = self._erp_config.pop("_password", "")
        self._connected = False

    def connect(self, host: str = None, port: int = None,
                database: str = None, username: str = None,
                password: str = None) -> dict:
        """连接ERP系统"""
        self._erp_config = {
            "host": host or self._erp_config.get("host", "localhost"),
            "port": port or self._erp_config.get("port", 3306),
            "database": database or self._erp_config.get("database", "erp"),
            "username": username or self._erp_config.get("username", ""),
        }
        if password is not None:
            self._password = password
        elif not self._password:
            self._password = ""
        self._connected = True
        return {
            "connected": self._connected,
            "message": "ERP连接成功（模拟）",
            "config": self._erp_config
        }

    def disconnect(self) -> None:
        """断开ERP连接"""
        self._connected = False

    # 允许同步的表名白名单（C09：防止动态 SQL 标识符注入）
    _SYNC_ALLOWED_TABLES = frozenset({"quotation_customers", "quotation_suppliers"})

    def _sync_table(self, table: str, message: str, key: str) -> dict:
        """通用表同步方法"""
        try:
            validate_table_name(table, allowed=self._SYNC_ALLOWED_TABLES)
        except ValueError:
            return {"error": f"非法的同步表名：{table}"}
        if not self._connected:
            return {"error": "未连接到ERP系统"}
        try:
            from backend.database import get_db
            db = get_db()
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute(f"SELECT * FROM {table}")
            rows = [dict(row) for row in cursor.fetchall()]
            return {
                "synced_count": len(rows),
                key: rows,
                "message": message,
                "synced_at": datetime.now().isoformat()
            }
        except Exception:
            logger.exception("ERP 同步失败")
            return {"error": "ERP 同步失败，请稍后重试"}

    def sync_materials(self) -> dict:
        """同步材料数据"""
        if not self._connected:
            return {"error": "未连接到ERP系统"}
        try:
            from backend.database import get_db
            db = get_db()
            materials = db.export_materials_to_json()
            return {
                "synced_count": len(materials),
                "materials": materials,
                "message": "材料数据同步完成",
                "synced_at": datetime.now().isoformat()
            }
        except Exception:
            logger.exception("ERP 同步失败")
            return {"error": "ERP 同步失败，请稍后重试"}

    def sync_customers(self) -> dict:
        """同步客户数据"""
        return self._sync_table("quotation_customers", "客户数据同步完成", "customers")

    def sync_quotations(self) -> dict:
        """同步报价数据"""
        if not self._connected:
            return {"error": "未连接到ERP系统"}
        try:
            from backend.database import get_db
            db = get_db()
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM quotations")
            quotations = []
            for row in cursor.fetchall():
                d = dict(row)
                data_raw = d.get("data")
                if data_raw:
                    try:
                        d["data"] = json.loads(data_raw)
                    except (json.JSONDecodeError, TypeError):
                        pass
                quotations.append(d)
            return {
                "synced_count": len(quotations),
                "quotations": quotations,
                "message": "报价数据同步完成",
                "synced_at": datetime.now().isoformat()
            }
        except Exception:
            logger.exception("ERP 同步失败")
            return {"error": "ERP 同步失败，请稍后重试"}

    _SYNC_METHODS: dict[str, str] = {
        "materials": "sync_materials",
        "customers": "sync_customers",
        "suppliers": "_sync_suppliers",
        "quotations": "sync_quotations",
    }

    def import_from_erp(self, data_type: str) -> dict:
        """从ERP导入数据"""
        if not self._connected:
            return {"error": "未连接到ERP系统"}
        method_name = self._SYNC_METHODS.get(data_type)
        if method_name is None:
            return {"error": f"不支持的数据类型: {data_type}"}
        return getattr(self, method_name)()

    def _sync_suppliers(self) -> dict:
        return self._sync_table("quotation_suppliers", "供应商数据同步完成", "suppliers")

    def export_to_erp(self, data_type: str, data: list) -> dict:
        """导出数据到ERP"""
        if not self._connected:
            return {"error": "未连接到ERP系统"}

        return {
            "data_type": data_type,
            "exported_count": len(data),
            "message": f"已导出{len(data)}条{data_type}数据到ERP",
            "exported_at": datetime.now().isoformat()
        }