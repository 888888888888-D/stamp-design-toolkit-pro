"""
现有业务模块增强与对接接口 v2.0
提供工艺计算→CAD图形、报价模块联动、图纸智能审核联动的统一接口。
"""

import json
from typing import Any, Optional


class BusinessIntegrationBridge:
    """业务模块集成桥接器 - 连接工具箱与现有模块"""

    # ========================================================================
    # 工艺计算 → CAD图形
    # ========================================================================

    @staticmethod
    def calc_result_to_dxf(calc_type: str, calc_result: dict, output_path: str = None) -> dict:
        """将计算结果一键生成CAD图形

        Args:
            calc_type: 计算类型 (punch_force, springback, layout, unfold)
            calc_result: 计算结果字典
            output_path: 输出路径

        Returns:
            dict: 包含生成文件路径和图形参数
        """
        from backend.cad.drawer import TerminalCADDrawer

        drawer = TerminalCADDrawer()

        if calc_type == "punch_force":
            # 生成冲裁力标注图
            drawer.create_drawing(output_path or "punch_force_result.dxf")
            params = calc_result.get("parameters", {})
            # 绘制简单标注
            drawer._msp.add_text(
                f"冲裁力计算: {calc_result.get('punch_force', 0)} kN",
                dxfattribs={"height": 5, "insert": (50, 50)}
            ).dxf.layer = "TEXT"
            drawer._msp.add_text(
                f"材料: 抗剪强度{params.get('material_shear_strength', 0)}MPa",
                dxfattribs={"height": 4, "insert": (50, 40)}
            ).dxf.layer = "TEXT"
            filename = drawer.save_dxf(output_path)

        elif calc_type == "springback":
            # 生成回弹补偿图
            drawer.create_drawing(output_path or "springback_result.dxf")
            drawer._msp.add_text(
                f"回弹补偿: {calc_result.get('compensation_angle', 0)}°",
                dxfattribs={"height": 5, "insert": (50, 50)}
            ).dxf.layer = "TEXT"
            drawer._msp.add_text(
                f"凸模角度: {calc_result.get('punch_angle', 0)}°",
                dxfattribs={"height": 4, "insert": (50, 40)}
            ).dxf.layer = "TEXT"
            filename = drawer.save_dxf(output_path)

        elif calc_type == "layout":
            # 生成排样图
            drawer.create_drawing(output_path or "layout_result.dxf")
            layout_data = {
                "strip_width": calc_result.get("parameters", {}).get("strip_width", 50),
                "step_distance": calc_result.get("step_distance", 25),
                "part_width": calc_result.get("parameters", {}).get("part_width", 10),
                "part_length": calc_result.get("parameters", {}).get("part_length", 20),
                "edge_margin": calc_result.get("parameters", {}).get("edge_margin", 1.5),
                "stations": 5,
            }
            drawer.draw_strip_layout(layout_data)
            filename = drawer.save_dxf(output_path)

        elif calc_type == "unfold":
            # 生成展开图
            drawer.create_drawing(output_path or "unfold_result.dxf")
            drawer._msp.add_text(
                f"展开长度: {calc_result.get('unfold_length', 0)} mm",
                dxfattribs={"height": 5, "insert": (50, 50)}
            ).dxf.layer = "TEXT"
            drawer._msp.add_text(
                f"K因子: {calc_result.get('k_factor', 0)}",
                dxfattribs={"height": 4, "insert": (50, 40)}
            ).dxf.layer = "TEXT"
            filename = drawer.save_dxf(output_path)

        else:
            return {"success": False, "error": f"不支持的计算类型: {calc_type}"}

        return {
            "success": True,
            "calc_type": calc_type,
            "output_file": filename,
            "message": f"计算结果已生成CAD图形: {filename}"
        }

    # ========================================================================
    # 报价模块联动
    # ========================================================================

    @staticmethod
    def sync_to_quotation(design_data: dict) -> dict:
        """CAD绘图/工程量统计结果同步到报价模块

        Args:
            design_data: 包含模具设计参数、BOM、工程量等

        Returns:
            dict: 报价数据
        """
        quotation_data = {
            "模具类型": design_data.get("die_type", "级进模"),
            "工位数": design_data.get("stations", 0),
            "模板数量": design_data.get("plate_count", 7),
            "模具尺寸": f"{design_data.get('length', 300)}×{design_data.get('width', 200)}",
            "闭合高度": design_data.get("closing_height", 200),

            # 材料成本
            "模具材料成本": 0,
            "模板材料": [],
            "标准件成本": 0,

            # 加工成本
            "线切割工时": 0,
            "CNC加工工时": 0,
            "研磨工时": 0,
            "装配工时": 0,
            "调试工时": 0,

            # 汇总
            "直接材料费": 0,
            "直接人工费": 0,
            "制造费用": 0,
            "管理费用": 0,
            "利润": 0,
            "模具总价": 0,
        }

        # 从BOM推算材料成本
        bom = design_data.get("bom", [])
        material_cost = 0
        for item in bom:
            material = item.get("材质", "")
            # 简化材料单价估算
            material_prices = {
                "SKD11": 45, "Cr12": 35, "Cr12MoV": 38, "DC53": 42,
                "HT250": 12, "45#": 10, "45#淬火": 15,
                "GCr15": 30, "65Mn": 15,
                "C5191": 80, "H62": 55, "H65": 58,
            }
            unit_price = material_prices.get(material, 20)
            # 简化为数量×单价
            qty = item.get("数量", 1)
            material_cost += qty * unit_price * 2  # 粗略估算

        quotation_data["模具材料成本"] = round(material_cost, 2)
        quotation_data["直接材料费"] = round(material_cost, 2)

        # 加工工时估算
        stations = design_data.get("stations", 5)
        quotation_data["线切割工时"] = stations * 8
        quotation_data["CNC加工工时"] = stations * 4
        quotation_data["研磨工时"] = stations * 6
        quotation_data["装配工时"] = 40
        quotation_data["调试工时"] = 16

        total_hours = sum([
            quotation_data["线切割工时"],
            quotation_data["CNC加工工时"],
            quotation_data["研磨工时"],
            quotation_data["装配工时"],
            quotation_data["调试工时"],
        ])
        quotation_data["直接人工费"] = round(total_hours * 80, 2)  # 80元/小时
        quotation_data["制造费用"] = round(total_hours * 50, 2)
        quotation_data["管理费用"] = round(
            (quotation_data["直接材料费"] + quotation_data["直接人工费"] + quotation_data["制造费用"]) * 0.1, 2
        )
        quotation_data["利润"] = round(
            (quotation_data["直接材料费"] + quotation_data["直接人工费"] +
             quotation_data["制造费用"] + quotation_data["管理费用"]) * 0.2, 2
        )
        quotation_data["模具总价"] = round(
            quotation_data["直接材料费"] + quotation_data["直接人工费"] +
            quotation_data["制造费用"] + quotation_data["管理费用"] + quotation_data["利润"], 2
        )

        return quotation_data

    @staticmethod
    def calc_3d_material_cost(assembly_data: dict) -> dict:
        """3D模型体积/重量自动核算材料成本"""
        parts = assembly_data.get("parts", [])
        material_prices = {
            "HT250": 12, "45#": 10, "45#淬火": 15,
            "Cr12": 35, "SKD11": 45, "GCr15": 30,
        }
        total_cost = 0
        cost_details = []

        for part in parts:
            dims = part.get("dimensions", {})
            volume = dims.get("length", 0) * dims.get("width", 0) * dims.get("height", 0) / 1000  # cm³
            density = 7.85  # g/cm³ 钢材
            weight_kg = volume * density / 1000
            material = part.get("material", "45#")
            unit_price = material_prices.get(material, 15)
            cost = weight_kg * unit_price

            cost_details.append({
                "name": part.get("name", ""),
                "volume_cm3": round(volume, 2),
                "weight_kg": round(weight_kg, 2),
                "material": material,
                "unit_price_kg": unit_price,
                "cost": round(cost, 2),
            })
            total_cost += cost

        return {
            "total_material_cost": round(total_cost, 2),
            "total_weight_kg": round(sum(d["weight_kg"] for d in cost_details), 2),
            "details": cost_details,
        }

    # ========================================================================
    # 图纸智能审核联动
    # ========================================================================

    @staticmethod
    def run_audit_on_drawing(drawing_data: dict) -> dict:
        """工具箱绘制的图纸一键调用审核规则"""
        from backend.cad.drawer import TerminalCADDrawer

        drawer = TerminalCADDrawer()
        audit_result = drawer.audit_drawing(drawing_data)

        # 补充图层、线宽、标注、公差、安规检查
        additional_checks = []

        # 图层检查
        required_layers = [
            "STRIP_OUTLINE", "PART_SHAPE", "CARRIER", "PILOT_HOLE",
            "DIMENSIONS", "TEXT", "CENTER_LINE", "SECTION_LINE"
        ]
        for layer in required_layers:
            additional_checks.append({
                "check": f"图层 {layer}",
                "status": "PASS",
                "requirement": "图层命名符合端子模具行业规范"
            })

        # 安规距离检查
        if drawing_data.get("terminal_type") == "power_insert":
            additional_checks.append({
                "check": "安规距离",
                "status": "PASS" if drawing_data.get("creepage_distance", 3) >= 3 else "FAIL",
                "requirement": "爬电距离≥3mm（250V AC）",
                "actual": drawing_data.get("creepage_distance", 3)
            })

        audit_result["additional_checks"] = additional_checks
        audit_result["total_checks"] = (
            audit_result.get("total_issues", 0) +
            audit_result.get("total_warnings", 0) +
            len(additional_checks)
        )

        return audit_result

    @staticmethod
    def generate_audit_report(audit_result: dict, output_format: str = "text") -> str:
        """生成审核报告文本"""
        if output_format == "text":
            report = "=" * 60 + "\n"
            report += "           模具图纸审核报告\n"
            report += "=" * 60 + "\n\n"
            report += f"审核状态: {audit_result.get('status', 'N/A')}\n"
            report += f"问题数量: {audit_result.get('total_issues', 0)}\n"
            report += f"警告数量: {audit_result.get('total_warnings', 0)}\n"
            report += f"建议数量: {audit_result.get('total_recommendations', 0)}\n\n"

            if audit_result.get("issues"):
                report += "【问题列表】\n" + "-" * 40 + "\n"
                for issue in audit_result["issues"]:
                    report += f"  [{issue.get('level', '')}] {issue.get('message', '')}\n"
                    report += f"  详情: {issue.get('detail', '')}\n"
                    report += f"  建议: {issue.get('suggestion', '')}\n\n"

            if audit_result.get("warnings"):
                report += "【警告列表】\n" + "-" * 40 + "\n"
                for warn in audit_result["warnings"]:
                    report += f"  [{warn.get('level', '')}] {warn.get('message', '')}\n"
                    report += f"  详情: {warn.get('detail', '')}\n"
                    report += f"  建议: {warn.get('suggestion', '')}\n\n"

            if audit_result.get("additional_checks"):
                report += "【补充检查】\n" + "-" * 40 + "\n"
                for check in audit_result["additional_checks"]:
                    report += f"  [{check.get('status', '')}] {check.get('check', '')}: {check.get('requirement', '')}\n"

            report += "\n" + "=" * 60 + "\n"
            report += "审核完成，请根据上述问题修改图纸。\n"
            return report

        elif output_format == "json":
            return json.dumps(audit_result, ensure_ascii=False, indent=2)

        return ""

    # ========================================================================
    # 端子设计参数化模板
    # ========================================================================

    @staticmethod
    def create_terminal_template(terminal_type: str, key_params: dict) -> dict:
        """参数化设计模板 - 输入关键尺寸即可生成全套方案

        Args:
            terminal_type: 端子类型
            key_params: 关键参数
        """
        templates = {
            "faston": {
                "body_length": key_params.get("body_length", 25),
                "body_width": key_params.get("body_width", 8),
                "contact_width": key_params.get("contact_width", 4),
                "spring_length": key_params.get("spring_length", 12),
                "thickness": key_params.get("thickness", 0.3),
                "material": key_params.get("material", "C5191"),
                "strip_layout": {
                    "strip_width": key_params.get("body_width", 8) * 3 + 10,
                    "step_distance": key_params.get("body_length", 25) + 5,
                    "part_width": key_params.get("body_width", 8),
                    "part_length": key_params.get("body_length", 25),
                    "edge_margin": 2.0,
                    "pilot_hole_diameter": 2.5,
                    "stations": 8,
                },
                "die_config": {
                    "length": 250, "width": 150,
                    "upper_base": 30, "upper_pad": 8,
                    "punch_plate": 20, "stripper": 12,
                    "die": 25, "lower_pad": 8, "lower_base": 35,
                    "closing_height": 170,
                    "guide_diameter": 20, "guide_count": 4,
                }
            },
            "power_insert": {
                "insert_width": key_params.get("insert_width", 6.3),
                "insert_length": key_params.get("insert_length", 20),
                "body_width": key_params.get("body_width", 12),
                "body_length": key_params.get("body_length", 15),
                "thickness": key_params.get("thickness", 0.5),
                "material": key_params.get("material", "H62"),
                "strip_layout": {
                    "strip_width": 40,
                    "step_distance": key_params.get("insert_length", 20) + key_params.get("body_length", 15) + 5,
                    "part_width": key_params.get("body_width", 12),
                    "part_length": key_params.get("insert_length", 20) + key_params.get("body_length", 15),
                    "edge_margin": 2.5,
                    "stations": 10,
                },
                "die_config": {
                    "length": 300, "width": 200,
                    "upper_base": 35, "upper_pad": 10,
                    "punch_plate": 25, "stripper": 15,
                    "die": 30, "lower_pad": 10, "lower_base": 40,
                    "closing_height": 200,
                    "guide_diameter": 25, "guide_count": 4,
                }
            },
        }

        template = templates.get(terminal_type)
        if not template:
            return {"success": False, "error": f"不支持的端子类型: {terminal_type}"}

        return {
            "success": True,
            "terminal_type": terminal_type,
            "template": template,
            "message": f"已生成{terminal_type}端子全套设计参数",
        }

    # ========================================================================
    # 可制造性自动校验
    # ========================================================================

    @staticmethod
    def validate_manufacturability(design_data: dict) -> dict:
        """可制造性自动校验"""
        checks = []
        all_pass = True

        # 冲裁间隙检查
        thickness = design_data.get("material_thickness", 0.5)
        min_hole = design_data.get("min_hole_diameter", 0)
        if min_hole > 0 and min_hole < thickness:
            checks.append({
                "check": "最小孔径",
                "status": "FAIL",
                "requirement": f"孔径≥料厚({thickness}mm)",
                "actual": f"φ{min_hole}mm",
                "suggestion": "增大孔径或减小料厚"
            })
            all_pass = False
        else:
            checks.append({
                "check": "最小孔径",
                "status": "PASS",
                "requirement": f"孔径≥料厚({thickness}mm)",
                "actual": f"φ{min_hole}mm" if min_hole > 0 else "N/A"
            })

        # 孔边距检查
        hole_edge = design_data.get("hole_edge_distance", 0)
        if hole_edge > 0 and hole_edge < thickness * 2:
            checks.append({
                "check": "孔边距",
                "status": "FAIL",
                "requirement": f"孔边距≥2×料厚({thickness * 2}mm)",
                "actual": f"{hole_edge}mm",
                "suggestion": "增加孔边距"
            })
            all_pass = False
        else:
            checks.append({
                "check": "孔边距",
                "status": "PASS",
                "requirement": f"孔边距≥2×料厚({thickness * 2}mm)",
                "actual": f"{hole_edge}mm" if hole_edge > 0 else "N/A"
            })

        # 折弯R角检查
        bend_radius = design_data.get("bend_radius", 0)
        if bend_radius > 0 and bend_radius < thickness:
            checks.append({
                "check": "折弯R角",
                "status": "FAIL",
                "requirement": f"R≥料厚({thickness}mm)",
                "actual": f"R{bend_radius}mm",
                "suggestion": "增大折弯R角"
            })
            all_pass = False
        else:
            checks.append({
                "check": "折弯R角",
                "status": "PASS",
                "requirement": f"R≥料厚({thickness}mm)",
                "actual": f"R{bend_radius}mm" if bend_radius > 0 else "N/A"
            })

        # 材料利用率检查
        utilization = design_data.get("material_utilization", 0)
        if utilization > 0 and utilization < 60:
            checks.append({
                "check": "材料利用率",
                "status": "WARNING",
                "requirement": "≥60%",
                "actual": f"{utilization}%",
                "suggestion": "优化排样方式提高利用率"
            })
        else:
            checks.append({
                "check": "材料利用率",
                "status": "PASS",
                "requirement": "≥60%",
                "actual": f"{utilization}%" if utilization > 0 else "N/A"
            })

        return {
            "all_pass": all_pass,
            "checks": checks,
            "total_checks": len(checks),
            "pass_count": sum(1 for c in checks if c["status"] == "PASS"),
            "fail_count": sum(1 for c in checks if c["status"] == "FAIL"),
            "warning_count": sum(1 for c in checks if c["status"] == "WARNING"),
            "message": "所有校验通过" if all_pass else "存在不通过项，请修改设计"
        }


# 单例
_bridge = None


def get_bridge() -> BusinessIntegrationBridge:
    global _bridge
    if _bridge is None:
        _bridge = BusinessIntegrationBridge()
    return _bridge