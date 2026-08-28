#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""StatisticsManager 单元测试。

覆盖范围:
    - get_sales_report: 销售报表（按状态分组/日期范围过滤）
    - get_profit_analysis: 利润分析（收入/成本/利润率）
    - get_statistics_by_customer: 按客户统计
    - get_statistics_by_product: 按产品统计
    - get_calculation_statistics: 计算统计（委托 Database）
"""

from __future__ import annotations

import json

import pytest

from backend.statistics_manager import StatisticsManager


@pytest.fixture
def mgr(fresh_db):
    return StatisticsManager()


@pytest.fixture
def seeded_quotations(fresh_db):
    """插入多条报价单用于统计测试。"""
    conn = fresh_db.get_connection()
    cursor = conn.cursor()
    quotations = [
        # (quotation_no, customer, project, status, data)
        ("Q-001", "客户A", "产品X", "DRAFT", '{"total": 100, "cost": 60}'),
        ("Q-002", "客户A", "产品Y", "APPROVED", '{"total": 200, "cost": 120}'),
        ("Q-003", "客户B", "产品X", "APPROVED", '{"total": 300, "cost": 180}'),
        ("Q-004", "客户C", "产品Z", "CONFIRMED", '{"total": 400, "cost": 200}'),
        ("Q-005", "客户B", "产品Y", "REJECTED", '{"total": 500, "cost": 300}'),
    ]
    for qno, customer, project, status, data in quotations:
        cursor.execute(
            "INSERT INTO quotations (quotation_no, customer_name, project_name, status, data) "
            "VALUES (?, ?, ?, ?, ?)",
            (qno, customer, project, status, data),
        )
    conn.commit()
    return quotations


# ==================== get_sales_report ====================

class TestGetSalesReport:
    """销售报表。"""

    def test_empty_returns_zero(self, mgr):
        result = mgr.get_sales_report()
        assert result["total_quotations"] == 0
        assert result["by_status"] == {}
        assert "generated_at" in result

    def test_total_count(self, mgr, seeded_quotations):
        result = mgr.get_sales_report()
        assert result["total_quotations"] == 5

    def test_grouped_by_status(self, mgr, seeded_quotations):
        result = mgr.get_sales_report()
        by_status = result["by_status"]
        assert by_status.get("DRAFT") == 1
        assert by_status.get("APPROVED") == 2
        assert by_status.get("CONFIRMED") == 1
        assert by_status.get("REJECTED") == 1

    def test_period_in_result(self, mgr):
        result = mgr.get_sales_report(start_date="2025-01-01", end_date="2025-12-31")
        assert result["period"] == {"start": "2025-01-01", "end": "2025-12-31"}

    def test_returns_generated_at_timestamp(self, mgr):
        result = mgr.get_sales_report()
        assert "generated_at" in result
        assert result["generated_at"] is not None


# ==================== get_profit_analysis ====================

class TestGetProfitAnalysis:
    """利润分析。"""

    def test_empty_returns_zeros(self, mgr):
        result = mgr.get_profit_analysis()
        assert result["total_orders"] == 0
        assert result["total_revenue"] == 0
        assert result["total_cost"] == 0
        assert result["total_profit"] == 0
        assert result["profit_margin"] == 0

    def test_only_counts_approved_status(self, mgr, seeded_quotations):
        """只统计 APPROVED/SENT/CONFIRMED 状态的报价单。"""
        result = mgr.get_profit_analysis()
        # Q-002 (APPROVED, 200), Q-003 (APPROVED, 300), Q-004 (CONFIRMED, 400)
        assert result["total_orders"] == 3

    def test_revenue_sum(self, mgr, seeded_quotations):
        result = mgr.get_profit_analysis()
        # 200 + 300 + 400 = 900
        assert result["total_revenue"] == 900.0

    def test_cost_sum(self, mgr, seeded_quotations):
        result = mgr.get_profit_analysis()
        # 120 + 180 + 200 = 500
        assert result["total_cost"] == 500.0

    def test_profit_calculation(self, mgr, seeded_quotations):
        result = mgr.get_profit_analysis()
        # profit = 900 - 500 = 400
        assert result["total_profit"] == 400.0

    def test_profit_margin_calculation(self, mgr, seeded_quotations):
        result = mgr.get_profit_analysis()
        # margin = 400 / 900 * 100 = 44.44%
        assert result["profit_margin"] == pytest.approx(44.44, abs=0.1)
        assert result["profit_margin_unit"] == "%"

    def test_zero_revenue_margin_is_zero(self, mgr):
        """收入为 0 时利润率应为 0（避免除零）。"""
        result = mgr.get_profit_analysis()
        assert result["profit_margin"] == 0

    def test_corrupted_data_skipped(self, mgr, fresh_db):
        """损坏的 data JSON 应被跳过（不抛异常）。"""
        conn = fresh_db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO quotations (quotation_no, customer_name, project_name, status, data) "
            "VALUES (?, ?, ?, ?, ?)",
            ("Q-BAD", "客户", "产品", "APPROVED", "not a valid json {{{"),
        )
        conn.commit()
        result = mgr.get_profit_analysis()
        # 应跳过损坏的记录，不抛异常
        assert "total_orders" in result
        assert result["total_revenue"] == 0

    def test_returns_period_metadata(self, mgr):
        result = mgr.get_profit_analysis(start_date="2025-01-01", end_date="2025-12-31")
        assert result["period"] == {"start": "2025-01-01", "end": "2025-12-31"}


# ==================== get_statistics_by_customer ====================

class TestGetStatisticsByCustomer:
    """按客户统计。"""

    def test_empty_returns_empty_list(self, mgr):
        assert mgr.get_statistics_by_customer() == []

    def test_grouped_by_customer(self, mgr, seeded_quotations):
        result = mgr.get_statistics_by_customer()
        customers = {r["customer_name"]: r["order_count"] for r in result}
        assert customers.get("客户A") == 2
        assert customers.get("客户B") == 2
        assert customers.get("客户C") == 1

    def test_sorted_by_count_descending(self, mgr, seeded_quotations):
        """应按订单数倒序排列。"""
        result = mgr.get_statistics_by_customer()
        counts = [r["order_count"] for r in result]
        assert counts == sorted(counts, reverse=True)

    def test_excludes_empty_customer(self, mgr, fresh_db):
        """customer_name 为空的报价单应被排除。"""
        conn = fresh_db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO quotations (quotation_no, customer_name, project_name, status, data) "
            "VALUES (?, ?, ?, ?, ?)",
            ("Q-NOCUST", "", "产品", "DRAFT", "{}"),
        )
        conn.commit()
        result = mgr.get_statistics_by_customer()
        # 不应包含空客户名
        assert all(r["customer_name"] != "" for r in result)


# ==================== get_statistics_by_product ====================

class TestGetStatisticsByProduct:
    """按产品统计。"""

    def test_empty_returns_empty_list(self, mgr):
        assert mgr.get_statistics_by_product() == []

    def test_grouped_by_product(self, mgr, seeded_quotations):
        result = mgr.get_statistics_by_product()
        products = {r["project_name"]: r["quotation_count"] for r in result}
        assert products.get("产品X") == 2
        assert products.get("产品Y") == 2
        assert products.get("产品Z") == 1

    def test_sorted_by_count_descending(self, mgr, seeded_quotations):
        result = mgr.get_statistics_by_product()
        counts = [r["quotation_count"] for r in result]
        assert counts == sorted(counts, reverse=True)

    def test_excludes_empty_project(self, mgr, fresh_db):
        """project_name 为空的报价单应被排除。"""
        conn = fresh_db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO quotations (quotation_no, customer_name, project_name, status, data) "
            "VALUES (?, ?, ?, ?, ?)",
            ("Q-NOPROJ", "客户", "", "DRAFT", "{}"),
        )
        conn.commit()
        result = mgr.get_statistics_by_product()
        assert all(r["project_name"] != "" for r in result)


# ==================== get_calculation_statistics ====================

class TestGetCalculationStatistics:
    """计算统计（委托 Database.get_calc_statistics）。"""

    def test_empty_returns_dict(self, mgr):
        """无计算历史时应返回 dict（结构由 Database 决定）。"""
        result = mgr.get_calculation_statistics()
        assert isinstance(result, dict)

    def test_with_calc_history(self, mgr, fresh_db):
        """有计算历史时应返回统计信息。"""
        conn = fresh_db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO calculation_history (calc_type, input_params, results) VALUES (?, ?, ?)",
            ("punching_force", '{"t": 1}', '{"force": 100}'),
        )
        conn.commit()
        result = mgr.get_calculation_statistics()
        assert isinstance(result, dict)
