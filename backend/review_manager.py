"""
审核管理模块
提供报价单的提交审核、审核通过和审核驳回功能
"""

from datetime import datetime
from typing import Optional


class ReviewManager:
    """审核管理器"""

    def __init__(self):
        from backend.database import get_db
        self._db = get_db()

    def submit_review(self, quotation_id: int) -> dict:
        """提交审核"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT status, quotation_no FROM quotations WHERE id = ?", (quotation_id,))
        row = cursor.fetchone()
        if not row:
            return {"error": "报价单不存在"}
        if row["status"] != "DRAFT":
            return {"error": f"只有草稿状态的报价单可以提交审核，当前状态: {row['status']}"}

        cursor.execute(
            "UPDATE quotations SET status = 'PENDING_REVIEW', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (quotation_id,)
        )
        conn.commit()
        return {
            "id": quotation_id,
            "quotation_no": row["quotation_no"],
            "status": "PENDING_REVIEW",
            "message": "已提交审核",
            "submitted_at": datetime.now().isoformat()
        }

    def approve(self, quotation_id: int, reviewer: str = "",
                comment: str = "") -> dict:
        """审核通过"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT status, quotation_no FROM quotations WHERE id = ?", (quotation_id,))
        row = cursor.fetchone()
        if not row:
            return {"error": "报价单不存在"}
        if row["status"] != "PENDING_REVIEW":
            return {"error": f"只有待审核状态的报价单可以审核通过，当前状态: {row['status']}"}

        cursor.execute(
            """UPDATE quotations SET status = 'APPROVED', reviewer = ?, review_comment = ?,
               updated_at = CURRENT_TIMESTAMP WHERE id = ?""",
            (reviewer, comment, quotation_id)
        )
        conn.commit()
        return {
            "id": quotation_id,
            "quotation_no": row["quotation_no"],
            "status": "APPROVED",
            "reviewer": reviewer,
            "message": "审核通过",
            "approved_at": datetime.now().isoformat()
        }

    def reject(self, quotation_id: int, reviewer: str = "",
               reason: str = "") -> dict:
        """审核驳回"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT status, quotation_no FROM quotations WHERE id = ?", (quotation_id,))
        row = cursor.fetchone()
        if not row:
            return {"error": "报价单不存在"}
        if row["status"] != "PENDING_REVIEW":
            return {"error": f"只有待审核状态的报价单可以驳回，当前状态: {row['status']}"}

        cursor.execute(
            """UPDATE quotations SET status = 'REJECTED', reviewer = ?, review_comment = ?,
               updated_at = CURRENT_TIMESTAMP WHERE id = ?""",
            (reviewer, reason, quotation_id)
        )
        conn.commit()
        return {
            "id": quotation_id,
            "quotation_no": row["quotation_no"],
            "status": "REJECTED",
            "reviewer": reviewer,
            "reason": reason,
            "message": "已驳回",
            "rejected_at": datetime.now().isoformat()
        }

    def get_review_history(self, quotation_id: int) -> list:
        """获取审核历史"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM quotations WHERE id = ?",
            (quotation_id,)
        )
        row = cursor.fetchone()
        if not row:
            return []

        return [{
            "id": row["id"],
            "quotation_no": row["quotation_no"],
            "status": row["status"],
            "reviewer": row["reviewer"],
            "review_comment": row["review_comment"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"]
        }]

    def get_pending_reviews(self) -> list:
        """获取待审核列表"""
        conn = self._db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM quotations WHERE status = 'PENDING_REVIEW' ORDER BY created_at DESC"
        )
        return [dict(row) for row in cursor.fetchall()]