"""
报价单管理模块
提供报价单的创建、更新、审核流程管理
"""

import json
from enum import Enum
from datetime import datetime
from typing import Optional

from core.logger import logger


class QuotationStatus(Enum):
    DRAFT = "DRAFT"
    PENDING_REVIEW = "PENDING_REVIEW"
    APPROVED = "APPROVED"
    SENT = "SENT"
    CONFIRMED = "CONFIRMED"
    REJECTED = "REJECTED"


class QuotationManager:
    """报价单管理器"""

    def __init__(self):
        from backend.database import get_db
        self._db = get_db()

    def create_quotation(self, data: dict) -> dict:
        """创建报价单"""
        quotation_no = data.get("quotation_no") or self._generate_quotation_no()
        conn = self._db.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """INSERT INTO quotations (quotation_no, customer_name, project_name, status, data)
                   VALUES (?, ?, ?, ?, ?)""",
                (quotation_no,
                 data.get("customer_name", ""),
                 data.get("project_name", ""),
                 QuotationStatus.DRAFT.value,
                 json.dumps(data, ensure_ascii=False))
            )
            conn.commit()
            return {
                "id": cursor.lastrowid,
                "quotation_no": quotation_no,
                "status": QuotationStatus.DRAFT.value,
                "message": "报价单创建成功"
            }
        except Exception:
            logger.exception("报价计算失败")
            return {"error": "报价计算失败，请稍后重试"}

    def update_quotation(self, quotation_id: int, data: dict) -> dict:
        """更新报价单"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE quotations SET data = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (json.dumps(data, ensure_ascii=False), quotation_id)
        )
        conn.commit()
        return {"id": quotation_id, "message": "报价单更新成功"} if cursor.rowcount > 0 else {"error": "报价单不存在"}

    def delete_quotation(self, quotation_id: int) -> dict:
        """删除报价单"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM quotations WHERE id = ?", (quotation_id,))
        conn.commit()
        return {"id": quotation_id, "message": "报价单已删除"} if cursor.rowcount > 0 else {"error": "报价单不存在"}

    def submit_review(self, quotation_id: int) -> dict:
        """提交审核"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT status FROM quotations WHERE id = ?", (quotation_id,))
        row = cursor.fetchone()
        if not row:
            return {"error": "报价单不存在"}
        if row["status"] != QuotationStatus.DRAFT.value:
            return {"error": f"当前状态 {row['status']} 不允许提交审核"}

        cursor.execute(
            "UPDATE quotations SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (QuotationStatus.PENDING_REVIEW.value, quotation_id)
        )
        conn.commit()
        return {"id": quotation_id, "status": QuotationStatus.PENDING_REVIEW.value, "message": "已提交审核"}

    def approve(self, quotation_id: int, reviewer: str = "", comment: str = "") -> dict:
        """审核通过"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT status FROM quotations WHERE id = ?", (quotation_id,))
        row = cursor.fetchone()
        if not row:
            return {"error": "报价单不存在"}
        if row["status"] != QuotationStatus.PENDING_REVIEW.value:
            return {"error": f"当前状态 {row['status']} 不允许审核"}

        cursor.execute(
            """UPDATE quotations SET status = ?, reviewer = ?, review_comment = ?,
               updated_at = CURRENT_TIMESTAMP WHERE id = ?""",
            (QuotationStatus.APPROVED.value, reviewer, comment, quotation_id)
        )
        conn.commit()
        return {"id": quotation_id, "status": QuotationStatus.APPROVED.value, "message": "审核通过"}

    def reject(self, quotation_id: int, reason: str = "", reviewer: str = "") -> dict:
        """审核驳回"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT status FROM quotations WHERE id = ?", (quotation_id,))
        row = cursor.fetchone()
        if not row:
            return {"error": "报价单不存在"}
        if row["status"] != QuotationStatus.PENDING_REVIEW.value:
            return {"error": f"当前状态 {row['status']} 不允许驳回"}

        cursor.execute(
            """UPDATE quotations SET status = ?, reviewer = ?, review_comment = ?,
               updated_at = CURRENT_TIMESTAMP WHERE id = ?""",
            (QuotationStatus.REJECTED.value, reviewer, reason, quotation_id)
        )
        conn.commit()
        return {"id": quotation_id, "status": QuotationStatus.REJECTED.value, "message": "已驳回"}

    def get_quotation_list(self, status: str = None) -> list:
        """获取报价单列表"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        if status:
            cursor.execute(
                "SELECT * FROM quotations WHERE status = ? ORDER BY updated_at DESC",
                (status,)
            )
        else:
            cursor.execute("SELECT * FROM quotations ORDER BY updated_at DESC")
        rows = cursor.fetchall()
        result = []
        for row in rows:
            d = dict(row)
            try:
                d["data"] = json.loads(d["data"])
            except (json.JSONDecodeError, TypeError):
                pass
            result.append(d)
        return result

    def get_quotation(self, quotation_id: int) -> dict:
        """获取单个报价单"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM quotations WHERE id = ?", (quotation_id,))
        row = cursor.fetchone()
        if row:
            d = dict(row)
            try:
                d["data"] = json.loads(d["data"])
            except (json.JSONDecodeError, TypeError):
                pass
            return d
        return {"error": "报价单不存在"}

    def _generate_quotation_no(self) -> str:
        now = datetime.now()
        return f"BJ-{now.strftime('%Y%m%d')}-{now.strftime('%H%M%S')}"