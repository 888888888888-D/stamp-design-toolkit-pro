#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ReviewManager 单元测试。

覆盖范围（P1 - 审核流程关键模块）:
    - submit_review: 草稿提交审核（状态校验）
    - approve: 待审核通过（状态校验）
    - reject: 待审核驳回（状态校验、驳回原因）
    - get_review_history: 审核历史
    - get_pending_reviews: 待审核列表
"""

from __future__ import annotations

import pytest

from backend.review_manager import ReviewManager


@pytest.fixture
def mgr(fresh_db):
    return ReviewManager()


@pytest.fixture
def seeded_quotations(fresh_db):
    """插入多条不同状态的报价单用于测试。"""
    conn = fresh_db.get_connection()
    cursor = conn.cursor()
    quotations = [
        ("Q-001", "客户A", "项目1", "DRAFT", '{"total": 100, "cost": 60}'),
        ("Q-002", "客户B", "项目2", "DRAFT", '{"total": 200, "cost": 120}'),
        ("Q-003", "客户C", "项目3", "PENDING_REVIEW", '{"total": 300, "cost": 180}'),
        ("Q-004", "客户D", "项目4", "APPROVED", '{"total": 400, "cost": 240}'),
        ("Q-005", "客户E", "项目5", "REJECTED", '{"total": 500, "cost": 300}'),
    ]
    for qno, customer, project, status, data in quotations:
        cursor.execute(
            "INSERT INTO quotations (quotation_no, customer_name, project_name, status, data) "
            "VALUES (?, ?, ?, ?, ?)",
            (qno, customer, project, status, data),
        )
    conn.commit()
    return {qno: cursor.lastrowid for qno, *_ in quotations}  # 简化返回


@pytest.fixture
def seeded_quotations_with_ids(fresh_db):
    """插入报价单并返回 {quotation_no: id} 映射。"""
    conn = fresh_db.get_connection()
    cursor = conn.cursor()
    quotations = [
        ("Q-001", "客户A", "项目1", "DRAFT"),
        ("Q-002", "客户B", "项目2", "DRAFT"),
        ("Q-003", "客户C", "项目3", "PENDING_REVIEW"),
        ("Q-004", "客户D", "项目4", "APPROVED"),
        ("Q-005", "客户E", "项目5", "REJECTED"),
    ]
    ids = {}
    for qno, customer, project, status in quotations:
        cursor.execute(
            "INSERT INTO quotations (quotation_no, customer_name, project_name, status, data) "
            "VALUES (?, ?, ?, ?, ?)",
            (qno, customer, project, status, '{}'),
        )
        ids[qno] = cursor.lastrowid
    conn.commit()
    return ids


# ==================== submit_review ====================

class TestSubmitReview:
    """提交审核。"""

    def test_submit_draft_success(self, mgr, seeded_quotations_with_ids):
        qid = seeded_quotations_with_ids["Q-001"]
        result = mgr.submit_review(qid)
        assert "error" not in result
        assert result["id"] == qid
        assert result["status"] == "PENDING_REVIEW"
        assert result["quotation_no"] == "Q-001"
        assert "submitted_at" in result

    def test_submit_nonexistent_returns_error(self, mgr):
        result = mgr.submit_review(999999)
        assert "error" in result
        assert "不存在" in result["error"]

    def test_submit_non_draft_rejected(self, mgr, seeded_quotations_with_ids):
        """非草稿状态的报价单不应能提交审核。"""
        # PENDING_REVIEW 状态
        qid = seeded_quotations_with_ids["Q-003"]
        result = mgr.submit_review(qid)
        assert "error" in result
        assert "草稿状态" in result["error"]

        # APPROVED 状态
        qid = seeded_quotations_with_ids["Q-004"]
        result = mgr.submit_review(qid)
        assert "error" in result

    def test_submit_updates_status_in_db(self, mgr, seeded_quotations_with_ids, fresh_db):
        qid = seeded_quotations_with_ids["Q-001"]
        mgr.submit_review(qid)
        conn = fresh_db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT status FROM quotations WHERE id = ?", (qid,))
        assert cursor.fetchone()["status"] == "PENDING_REVIEW"


# ==================== approve ====================

class TestApprove:
    """审核通过。"""

    def test_approve_pending_success(self, mgr, seeded_quotations_with_ids):
        qid = seeded_quotations_with_ids["Q-003"]
        result = mgr.approve(qid, reviewer="张三", comment="通过")
        assert "error" not in result
        assert result["status"] == "APPROVED"
        assert result["reviewer"] == "张三"
        assert "approved_at" in result

    def test_approve_nonexistent_returns_error(self, mgr):
        result = mgr.approve(999999)
        assert "error" in result
        assert "不存在" in result["error"]

    def test_approve_draft_rejected(self, mgr, seeded_quotations_with_ids):
        """草稿状态不应能直接审核通过。"""
        qid = seeded_quotations_with_ids["Q-001"]
        result = mgr.approve(qid)
        assert "error" in result
        assert "待审核状态" in result["error"]

    def test_approve_already_approved_rejected(self, mgr, seeded_quotations_with_ids):
        """已通过的报价单不应能再次审核。"""
        qid = seeded_quotations_with_ids["Q-004"]
        result = mgr.approve(qid)
        assert "error" in result

    def test_approve_updates_reviewer_and_comment(self, mgr, seeded_quotations_with_ids, fresh_db):
        qid = seeded_quotations_with_ids["Q-003"]
        mgr.approve(qid, reviewer="李四", comment="质量合格")
        conn = fresh_db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT reviewer, review_comment, status FROM quotations WHERE id = ?", (qid,))
        row = cursor.fetchone()
        assert row["reviewer"] == "李四"
        assert row["review_comment"] == "质量合格"
        assert row["status"] == "APPROVED"

    def test_approve_with_empty_reviewer(self, mgr, seeded_quotations_with_ids):
        """不提供审核人也应能通过。"""
        qid = seeded_quotations_with_ids["Q-003"]
        result = mgr.approve(qid)
        assert "error" not in result
        assert result["reviewer"] == ""


# ==================== reject ====================

class TestReject:
    """审核驳回。"""

    def test_reject_pending_success(self, mgr, seeded_quotations_with_ids):
        qid = seeded_quotations_with_ids["Q-003"]
        result = mgr.reject(qid, reviewer="王五", reason="价格过高")
        assert "error" not in result
        assert result["status"] == "REJECTED"
        assert result["reviewer"] == "王五"
        assert result["reason"] == "价格过高"
        assert "rejected_at" in result

    def test_reject_nonexistent_returns_error(self, mgr):
        result = mgr.reject(999999)
        assert "error" in result
        assert "不存在" in result["error"]

    def test_reject_draft_rejected(self, mgr, seeded_quotations_with_ids):
        """草稿状态不应能驳回。"""
        qid = seeded_quotations_with_ids["Q-001"]
        result = mgr.reject(qid)
        assert "error" in result
        assert "待审核状态" in result["error"]

    def test_reject_already_rejected_rejected(self, mgr, seeded_quotations_with_ids):
        """已驳回的报价单不应能再次驳回。"""
        qid = seeded_quotations_with_ids["Q-005"]
        result = mgr.reject(qid)
        assert "error" in result

    def test_reject_updates_status_and_reason(self, mgr, seeded_quotations_with_ids, fresh_db):
        qid = seeded_quotations_with_ids["Q-003"]
        mgr.reject(qid, reviewer="赵六", reason="材料不符")
        conn = fresh_db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT reviewer, review_comment, status FROM quotations WHERE id = ?", (qid,))
        row = cursor.fetchone()
        assert row["reviewer"] == "赵六"
        assert row["review_comment"] == "材料不符"
        assert row["status"] == "REJECTED"


# ==================== 完整审核流程 ====================

class TestReviewWorkflow:
    """完整审核流程：草稿 → 提交 → 通过/驳回。"""

    def test_full_approve_workflow(self, mgr, seeded_quotations_with_ids):
        """草稿 → 提交审核 → 审核通过。"""
        qid = seeded_quotations_with_ids["Q-001"]

        # 1. 提交
        r1 = mgr.submit_review(qid)
        assert r1["status"] == "PENDING_REVIEW"

        # 2. 通过
        r2 = mgr.approve(qid, reviewer="审核员", comment="通过")
        assert r2["status"] == "APPROVED"

    def test_full_reject_workflow(self, mgr, seeded_quotations_with_ids):
        """草稿 → 提交审核 → 驳回。"""
        qid = seeded_quotations_with_ids["Q-002"]

        # 1. 提交
        r1 = mgr.submit_review(qid)
        assert r1["status"] == "PENDING_REVIEW"

        # 2. 驳回
        r2 = mgr.reject(qid, reviewer="审核员", reason="价格过高")
        assert r2["status"] == "REJECTED"


# ==================== get_review_history ====================

class TestGetReviewHistory:
    """审核历史查询。"""

    def test_returns_history_for_existing(self, mgr, seeded_quotations_with_ids):
        qid = seeded_quotations_with_ids["Q-003"]
        history = mgr.get_review_history(qid)
        assert len(history) == 1
        assert history[0]["id"] == qid
        assert history[0]["status"] == "PENDING_REVIEW"
        assert "reviewer" in history[0]
        assert "review_comment" in history[0]

    def test_returns_empty_for_nonexistent(self, mgr):
        assert mgr.get_review_history(999999) == []

    def test_history_reflects_reviewer_after_approve(self, mgr, seeded_quotations_with_ids):
        """审核通过后历史应反映审核人。"""
        qid = seeded_quotations_with_ids["Q-003"]
        mgr.approve(qid, reviewer="历史审核员", comment="历史测试")
        history = mgr.get_review_history(qid)
        assert history[0]["reviewer"] == "历史审核员"
        assert history[0]["review_comment"] == "历史测试"
        assert history[0]["status"] == "APPROVED"


# ==================== get_pending_reviews ====================

class TestGetPendingReviews:
    """待审核列表。"""

    def test_returns_only_pending(self, mgr, seeded_quotations_with_ids):
        result = mgr.get_pending_reviews()
        assert len(result) == 1  # 只有 Q-003 是 PENDING_REVIEW
        assert result[0]["quotation_no"] == "Q-003"

    def test_empty_when_no_pending(self, mgr):
        """无待审核时应返回空列表。"""
        assert mgr.get_pending_reviews() == []

    def test_returns_dict_rows(self, mgr, seeded_quotations_with_ids):
        result = mgr.get_pending_reviews()
        assert isinstance(result[0], dict)

    def test_pending_count_decreases_after_approve(self, mgr, seeded_quotations_with_ids):
        """审核通过后待审核列表应减少。"""
        before = len(mgr.get_pending_reviews())
        qid = seeded_quotations_with_ids["Q-003"]
        mgr.approve(qid, reviewer="x")
        after = len(mgr.get_pending_reviews())
        assert after == before - 1
