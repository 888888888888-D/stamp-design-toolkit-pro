"""
端子模具CAD全能工具箱引擎 v2.0
提供线转特征、样式管理、批量处理、标注符号、冲压计算等核心功能。
对接现有计算引擎、排样引擎、CAD绘图模块。
"""

import json
import math
from typing import Any, Optional

from backend.database import get_db


class TerminalToolboxEngine:
    """端子模具CAD全能工具箱核心引擎"""

    def __init__(self):
        self._db = get_db()

    # ========================================================================
    # 样式规范管理
    # ========================================================================

    def get_all_line_styles(self, category: str = None) -> list:
        """获取所有线条样式配置"""
        return self._db.get_line_styles(category)

    def update_line_style(self, style_id: int, data: dict) -> bool:
        """更新单个线条样式"""
        return self._db.update_line_style(style_id, data)

    def batch_update_line_styles(self, styles: list) -> int:
        """批量更新线条样式"""
        return self._db.save_line_styles_batch(styles)

    def get_style_categories(self) -> list:
        """获取样式分类列表"""
        styles = self._db.get_line_styles()
        categories = list(dict.fromkeys(s["category"] for s in styles))
        return categories

    def export_line_styles(self, filepath: str) -> bool:
        """导出线条样式配置为JSON"""
        styles = self._db.get_line_styles()
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(styles, f, ensure_ascii=False, indent=2)
        return True

    def import_line_styles(self, filepath: str) -> int:
        """从JSON导入线条样式配置"""
        with open(filepath, "r", encoding="utf-8") as f:
            styles = json.load(f)
        return self._db.save_line_styles_batch(styles)

    # ========================================================================
    # 标注符号库
    # ========================================================================

    def get_symbols(self, category: str = None) -> list:
        """获取标注符号列表"""
        return self._db.get_cad_symbols(category)

    # ========================================================================
    # CAD块库
    # ========================================================================

    def get_blocks(self, category: str = None) -> list:
        """获取CAD块列表"""
        return self._db.get_cad_blocks(category)

    def add_block(self, block_data: dict) -> int:
        """添加CAD块"""
        return self._db.add_cad_block(block_data)

    # ========================================================================
    # 冲压专属计算（对接现有引擎）
    # ========================================================================

    def calc_punch_force(self, material_shear: float, thickness: float,
                         perimeter: float, safety_factor: float = 1.3) -> dict:
        """端子冲裁力一键计算"""
        from backend.calculation_engine import CalculationEngine
        engine = CalculationEngine()
        return engine.calc_punch_force(material_shear, thickness, perimeter, safety_factor)

    def calc_springback(self, material_type: str, thickness: float,
                        inner_radius: float, bend_angle: float) -> dict:
        """回弹补偿计算"""
        from backend.calculation_engine import CalculationEngine
        engine = CalculationEngine()
        return engine.calc_springback(material_type, thickness, inner_radius, bend_angle)

    def calc_unfold_length(self, material_type: str, thickness: float,
                           bend_angle: float, inner_radius: float, k_factor: float = None) -> dict:
        """端子折弯自动展开计算

        展开长度 = 直线段长度 + 中性层弧长
        中性层弧长 = (π × α / 180) × (R + K × t)
        """
        if k_factor is None:
            default_k = {"碳钢": 0.33, "不锈钢": 0.35, "铝合金": 0.33, "铜合金": 0.35, "钛合金": 0.30}
            k_factor = default_k.get(material_type, 0.33)

        bend_rad = math.radians(bend_angle)
        neutral_radius = inner_radius + k_factor * thickness
        arc_length = bend_rad * neutral_radius
        # 假设直线段为材料厚度的3倍（简化模型）
        straight_length = thickness * 3 * 2
        unfold_length = straight_length + arc_length

        return {
            "unfold_length": round(unfold_length, 2),
            "neutral_radius": round(neutral_radius, 3),
            "arc_length": round(arc_length, 3),
            "k_factor": k_factor,
            "unit": "mm",
            "formula": "L = 2×3t + (π×α/180)×(R+K×t)",
            "bend_allowance": round(arc_length, 3),
            "parameters": {
                "material_type": material_type,
                "thickness": thickness,
                "bend_angle": bend_angle,
                "inner_radius": inner_radius,
                "k_factor": k_factor,
            }
        }

    def calc_material_utilization(self, part_width: float, part_length: float,
                                  strip_width: float, edge_margin: float,
                                  bridge_width: float) -> dict:
        """统计材料利用率"""
        from backend.calculation_engine import CalculationEngine
        engine = CalculationEngine()
        result = engine.calc_layout(part_width, part_length, strip_width, edge_margin, bridge_width)
        # 增加单颗重量和卷料出件数
        density = 7.85  # 默认钢材密度 g/cm³
        part_area = part_width * part_length
        thickness = 1.0  # 默认料厚
        single_weight = part_area * thickness * density / 1000  # g
        result["single_weight_g"] = round(single_weight, 2)
        result["single_weight_kg"] = round(single_weight / 1000, 4)
        result["parts_per_coil"] = int(1000000 / (result["step_distance"] * strip_width)) if result["step_distance"] > 0 else 0
        return result

    def generate_springback_compensation(self, material_type: str, thickness: float,
                                         inner_radius: float, bend_angle: float) -> dict:
        """回弹补偿一键生成"""
        springback = self.calc_springback(material_type, thickness, inner_radius, bend_angle)
        compensation_angle = bend_angle + springback["springback_angle"]
        return {
            "original_angle": bend_angle,
            "springback_angle": springback["springback_angle"],
            "compensation_angle": round(compensation_angle, 2),
            "punch_angle": round(compensation_angle, 2),
            "die_clearance": round(thickness * 0.08, 3),
            "material_type": material_type,
            "thickness": thickness,
            "inner_radius": inner_radius,
            "recommendation": f"凸模角度设为 {compensation_angle:.1f}°，凹模间隙 {thickness * 0.08:.3f}mm"
        }

    def calc_flange_hole(self, material_type: str, thickness: float,
                         hole_diameter: float, flange_height: float) -> dict:
        """翻边抽芽自动计算（预冲孔尺寸）"""
        k_factor = 0.35 if "铜" in material_type else 0.33
        # 预冲孔直径 = 翻边孔直径 - 2 × (翻边高度 - 0.43 × R - 0.72 × t)
        pre_hole = hole_diameter - 2 * (flange_height - 0.43 * thickness - 0.72 * thickness)
        pre_hole = max(pre_hole, hole_diameter * 0.3)
        return {
            "pre_hole_diameter": round(pre_hole, 2),
            "flange_diameter": hole_diameter,
            "flange_height": flange_height,
            "thickness": thickness,
            "k_factor": k_factor,
            "unit": "mm",
            "recommendation": f"预冲孔直径 φ{pre_hole:.2f}mm"
        }

    def generate_die_checklist(self, die_config: dict = None) -> dict:
        """模具设计审核清单"""
        checklist = {
            "设计输入": [
                {"item": "产品图纸确认", "status": "待检查", "standard": "图纸版本、尺寸、公差完整"},
                {"item": "材料规格确认", "status": "待检查", "standard": "材质、硬度、料厚、表面处理"},
                {"item": "冲压设备确认", "status": "待检查", "standard": "吨位、行程、闭合高度、SPM"},
                {"item": "产量要求确认", "status": "待检查", "standard": "年产量、模具寿命要求"},
            ],
            "排样设计": [
                {"item": "料带宽度", "status": "待检查", "standard": "满足最小搭边值要求"},
                {"item": "步距", "status": "待检查", "standard": "步距≥零件长度×1.1"},
                {"item": "材料利用率", "status": "待检查", "standard": "≥60%"},
                {"item": "导正孔布局", "status": "待检查", "standard": "φ≥2mm，首工位必设"},
                {"item": "载体设计", "status": "待检查", "standard": "强度足够，不干涉成型"},
            ],
            "模具结构": [
                {"item": "模架选型", "status": "待检查", "standard": "导柱数量≥4，配合H7/h6"},
                {"item": "模板厚度", "status": "待检查", "standard": "满足强度和刚度要求"},
                {"item": "冲裁间隙", "status": "待检查", "standard": "单边间隙=料厚×6%~10%"},
                {"item": "卸料板行程", "status": "待检查", "standard": "≥料厚×3+2mm"},
                {"item": "弹簧选型", "status": "待检查", "standard": "预压力≥卸料力×1.3"},
            ],
            "零件设计": [
                {"item": "凸模强度", "status": "待检查", "standard": "压应力≤许用应力，长径比≤10"},
                {"item": "凹模壁厚", "status": "待检查", "standard": "≥30mm"},
                {"item": "镶件固定", "status": "待检查", "standard": "螺丝+销钉双重固定"},
                {"item": "导正针", "status": "待检查", "standard": "头部R角，长度≥料厚×3"},
            ],
            "图纸标注": [
                {"item": "图层规范", "status": "待检查", "standard": "图层命名、颜色、线型符合标准"},
                {"item": "尺寸标注", "status": "待检查", "standard": "关键尺寸公差标注完整"},
                {"item": "技术要求", "status": "待检查", "standard": "热处理、表面处理、精度要求"},
                {"item": "BOM清单", "status": "待检查", "standard": "零件号、名称、规格、材质、数量"},
            ],
        }
        return checklist

    def generate_wire_cut_instruction(self, plate_type: str = "凹模板",
                                      material: str = "SKD11",
                                      thickness: float = 30) -> str:
        """线切割工艺说明一键生成"""
        instructions = f"""线切割加工技术要求

1. 加工零件：{plate_type}
2. 材料：{material}
3. 厚度：{thickness}mm

【加工要求】
4. 线切割采用慢走丝，电极丝直径φ0.2mm
5. 切割速度：粗加工≤2mm/min，精加工≤0.5mm/min
6. 表面粗糙度：Ra≤0.8μm（精加工面）
7. 切割面垂直度：≤0.005mm/10mm

【工艺要求】
8. 切割前进行去应力处理（如需要）
9. 切割路径从工艺孔起刀，避免从外形直接切入
10. 预留0.02~0.05mm研磨余量
11. 尖角处加R0.2~0.3mm过渡圆弧
12. 切割完成后检查尺寸精度，关键尺寸公差±0.005mm

【后续处理】
13. 切割面研磨至Ra≤0.4μm
14. 刃口部分热处理HRC60-62（{material}）
15. 去磁处理
"""
        return instructions

    # ========================================================================
    # 端子排样设计
    # ========================================================================

    def generate_strip_layout(self, config: dict) -> dict:
        """料带排样自动生成"""
        from backend.design.strip_layout import TerminalStripLayout
        layout_engine = TerminalStripLayout()
        return layout_engine.calculate_layout(config)

    def generate_station_diagram(self, layout_data: dict, station_index: int) -> dict:
        """级进模工序图生成（单工位）"""
        stations = layout_data.get("stations", [])
        if station_index < 0 or station_index >= len(stations):
            return {"error": "工位索引超出范围"}
        station = stations[station_index]
        return {
            "station_index": station_index + 1,
            "station_name": station.get("name", f"工位{station_index + 1}"),
            "operations": station.get("operations", []),
            "punch_diameter": station.get("punch_diameter", 0),
            "hole_positions": station.get("hole_positions", []),
            "strip_width": layout_data.get("strip_width", 0),
            "step_distance": layout_data.get("step_distance", 0),
        }

    # ========================================================================
    # 辅助工具
    # ========================================================================

    def calc_contour_length(self, contour_points: list) -> float:
        """计算轮廓总长"""
        if len(contour_points) < 2:
            return 0.0
        total = 0.0
        for i in range(len(contour_points) - 1):
            x1, y1 = contour_points[i]
            x2, y2 = contour_points[i + 1]
            total += math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
        return round(total, 2)

    def calc_contour_area(self, contour_points: list) -> float:
        """计算轮廓面积（多边形面积公式）"""
        if len(contour_points) < 3:
            return 0.0
        area = 0.0
        n = len(contour_points)
        for i in range(n):
            x1, y1 = contour_points[i]
            x2, y2 = contour_points[(i + 1) % n]
            area += x1 * y2 - x2 * y1
        return round(abs(area) / 2, 2)

    def mirror_points(self, points: list, axis: str = "horizontal", center: float = 0) -> list:
        """特征镜像/翻转"""
        mirrored = []
        for x, y in points:
            if axis == "horizontal":
                mirrored.append((x, 2 * center - y))
            elif axis == "vertical":
                mirrored.append((2 * center - x, y))
            else:
                mirrored.append((x, y))
        return mirrored

    def generate_slot_hole(self, length: float, width: float, angle: float = 0) -> list:
        """长槽孔参数化生成"""
        r = width / 2
        angle_rad = math.radians(angle)
        points = [
            (0, -r), (length, -r), (length, r), (0, r)
        ]
        # 旋转
        rotated = []
        cos_a, sin_a = math.cos(angle_rad), math.sin(angle_rad)
        for x, y in points:
            rx = x * cos_a - y * sin_a
            ry = x * sin_a + y * cos_a
            rotated.append((round(rx, 3), round(ry, 3)))
        return rotated

    # ========================================================================
    # 操作历史
    # ========================================================================

    def log_operation(self, operation_type: str, params: dict = None, result: dict = None):
        """记录操作历史"""
        self._db.save_cad_tool_history(operation_type, params, result)

    def get_operation_history(self, limit: int = 50) -> list:
        """获取操作历史"""
        return self._db.get_cad_tool_history(limit)

    # ========================================================================
    # 设计会话
    # ========================================================================

    def save_session(self, name: str, context: dict) -> int:
        """保存设计会话"""
        return self._db.save_design_session(name, context)

    def get_sessions(self, limit: int = 20) -> list:
        """获取设计会话列表"""
        return self._db.get_design_sessions(limit)


# 单例
_engine_instance = None


def get_toolbox_engine() -> TerminalToolboxEngine:
    global _engine_instance
    if _engine_instance is None:
        _engine_instance = TerminalToolboxEngine()
    return _engine_instance