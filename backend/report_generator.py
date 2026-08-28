"""
报告生成器模块
提供计算报告、报价报告和项目报告的生成功能
"""

from datetime import datetime
from typing import Optional


class ReportGenerator:
    """报告生成器"""

    def generate_calculation_report(self, calc_results: dict) -> dict:
        """生成计算报告

        Args:
            calc_results: 计算结果字典

        Returns:
            报告数据
        """
        report = {
            "title": "模具冲压计算报告",
            "generated_at": datetime.now().isoformat(),
            "type": "calculation",
            "sections": []
        }

        # 基本信息
        report["sections"].append({
            "title": "基本信息",
            "content": {
                "计算类型": calc_results.get("calc_type", "未知"),
                "计算时间": calc_results.get("created_at", datetime.now().isoformat()),
            }
        })

        # 输入参数
        if "input_params" in calc_results:
            report["sections"].append({
                "title": "输入参数",
                "content": calc_results["input_params"]
            })

        # 计算结果
        if "results" in calc_results:
            report["sections"].append({
                "title": "计算结果",
                "content": calc_results["results"]
            })

        # 公式说明
        if "formulas" in calc_results:
            report["sections"].append({
                "title": "计算公式",
                "content": calc_results["formulas"]
            })

        return report

    def generate_quotation_report(self, quotation_data: dict) -> dict:
        """生成报价报告

        Args:
            quotation_data: 报价数据

        Returns:
            报告数据
        """
        report = {
            "title": "模具报价报告",
            "generated_at": datetime.now().isoformat(),
            "type": "quotation",
            "sections": []
        }

        # 报价单基本信息
        report["sections"].append({
            "title": "报价单信息",
            "content": {
                "报价单号": quotation_data.get("quotation_no", ""),
                "客户名称": quotation_data.get("customer_name", ""),
                "项目名称": quotation_data.get("project_name", ""),
                "报价日期": quotation_data.get("created_at", ""),
                "状态": quotation_data.get("status", "")
            }
        })

        # 费用明细
        data = quotation_data.get("data", {})
        if isinstance(data, str):
            import json
            try:
                data = json.loads(data)
            except json.JSONDecodeError:
                data = {}

        report["sections"].append({
            "title": "费用明细",
            "content": {
                "材料费": data.get("material_cost", 0),
                "加工费": data.get("processing_cost", 0),
                "管理费": data.get("overhead", 0),
                "利润": data.get("profit", 0),
                "总价": data.get("total", 0),
            }
        })

        # 审核信息
        report["sections"].append({
            "title": "审核信息",
            "content": {
                "审核人": quotation_data.get("reviewer", "未审核"),
                "审核意见": quotation_data.get("review_comment", ""),
                "审核状态": quotation_data.get("status", "")
            }
        })

        return report

    def generate_project_report(self, project_data: dict) -> dict:
        """生成项目报告

        Args:
            project_data: 项目数据

        Returns:
            报告数据
        """
        report = {
            "title": "项目报告",
            "generated_at": datetime.now().isoformat(),
            "type": "project",
            "sections": []
        }

        report["sections"].append({
            "title": "项目信息",
            "content": {
                "项目名称": project_data.get("name", ""),
                "项目描述": project_data.get("description", ""),
                "客户": project_data.get("customer", ""),
                "状态": project_data.get("status", ""),
                "创建时间": project_data.get("created_at", ""),
                "更新时间": project_data.get("updated_at", "")
            }
        })

        return report

    def generate_summary_report(self, statistics: dict) -> dict:
        """生成汇总报告"""
        return {
            "title": "汇总统计报告",
            "generated_at": datetime.now().isoformat(),
            "type": "summary",
            "sections": [
                {
                    "title": "统计概览",
                    "content": statistics
                }
            ]
        }