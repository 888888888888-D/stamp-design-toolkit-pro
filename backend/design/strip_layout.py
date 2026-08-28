"""
端子高速级进模料带排样设计模块
提供端子专用的排样布局、载体导正设计、工序工位排布等功能
支持小家电端子常用排样方式：单排、双排、交错对排、正反排、多列并排
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional

from core.logger import logger


@dataclass
class StripLayoutConfig:
    """排样配置"""
    part_width: float = 0.0
    part_length: float = 0.0
    strip_width: float = 0.0
    material_thickness: float = 0.15
    material_type: str = "C5191"
    press_speed: int = 400
    layout_type: str = "single"  # single, double, staggered, flip, multi_row
    carrier_type: str = "double"  # single, double, middle, reinforced, center
    pilot_type: str = "guide_pin"
    target_utilization: float = 80.0
    max_stations: int = 16
    production_volume: int = 1000000


@dataclass
class LayoutResult:
    """排样结果"""
    success: bool = True
    strip_width: float = 0.0
    step_distance: float = 0.0
    edge_margin: float = 0.0
    bridge_width: float = 0.0
    parts_per_row: int = 1
    utilization_rate: float = 0.0
    carrier_type: str = ""
    pilot_hole_diameter: float = 0.0
    pilot_position: str = ""
    total_stations: int = 0
    total_length: float = 0.0
    warnings: List[str] = field(default_factory=list)
    error: str = ""
    details: dict = field(default_factory=dict)


@dataclass
class StationConfig:
    """工位配置"""
    station: int = 0
    name: str = ""
    type: str = ""  # pilot_hole, idle, cut, bend, form, emboss, pierce, trim, cut_off
    description: str = ""
    operations: List[str] = field(default_factory=list)


class TerminalStripLayout:
    """端子料带排样设计"""

    def __init__(self):
        self._min_edge_margin = {
            0.15: 0.8,
            0.2: 0.9,
            0.25: 1.0,
            0.3: 1.1,
            0.35: 1.2,
            0.4: 1.3,
            0.5: 1.5,
            0.6: 1.6,
            0.7: 1.8,
            0.8: 2.0,
            0.9: 2.2,
            1.0: 2.5,
        }
        self._min_bridge_width = {
            0.15: 0.6,
            0.2: 0.7,
            0.25: 0.8,
            0.3: 0.9,
            0.35: 1.0,
            0.4: 1.1,
            0.5: 1.2,
            0.6: 1.3,
            0.7: 1.5,
            0.8: 1.6,
            0.9: 1.8,
            1.0: 2.0,
        }

    def _get_min_edge_margin(self, thickness: float) -> float:
        """获取最小边缘余量"""
        for t in sorted(self._min_edge_margin.keys()):
            if thickness <= t:
                return self._min_edge_margin[t]
        return self._min_edge_margin[1.0]

    def _get_min_bridge_width(self, thickness: float) -> float:
        """获取最小搭边宽度"""
        for t in sorted(self._min_bridge_width.keys()):
            if thickness <= t:
                return self._min_bridge_width[t]
        return self._min_bridge_width[1.0]

    def _calc_single_layout(self, config: StripLayoutConfig, edge_margin: float,
                           bridge_width: float) -> LayoutResult:
        """单排排样计算"""
        step_distance = config.part_length + bridge_width
        strip_width = config.part_width + 2 * edge_margin

        part_area = config.part_width * config.part_length
        used_area = part_area
        total_area = step_distance * strip_width
        utilization = used_area / total_area * 100 if total_area > 0 else 0

        pilot_diameter = max(2.0, config.material_thickness * 4)

        carrier_type = "双侧载体" if strip_width > 30 else "单侧载体"

        return LayoutResult(
            success=True,
            strip_width=round(strip_width, 2),
            step_distance=round(step_distance, 2),
            edge_margin=round(edge_margin, 2),
            bridge_width=round(bridge_width, 2),
            parts_per_row=1,
            utilization_rate=round(utilization, 2),
            carrier_type=carrier_type,
            pilot_hole_diameter=round(pilot_diameter, 2),
            pilot_position="废料区域",
            total_stations=self._estimate_stations(config),
            total_length=round(self._estimate_total_length(config, step_distance), 2),
            details={
                "part_area": round(part_area, 4),
                "total_area": round(total_area, 4),
                "layout_type": "单排",
                "material_thickness": config.material_thickness,
                "press_speed": config.press_speed,
            }
        )

    def _calc_double_layout(self, config: StripLayoutConfig, edge_margin: float,
                           bridge_width: float) -> LayoutResult:
        """双排排样计算"""
        step_distance = config.part_length + bridge_width
        strip_width = 2 * config.part_width + 3 * edge_margin

        part_area = config.part_width * config.part_length
        used_area = part_area * 2
        total_area = step_distance * strip_width
        utilization = used_area / total_area * 100 if total_area > 0 else 0

        pilot_diameter = max(2.5, config.material_thickness * 4)

        warnings = []
        if config.press_speed > 600:
            warnings.append("高速冲压建议使用单排或交错排样")

        return LayoutResult(
            success=True,
            strip_width=round(strip_width, 2),
            step_distance=round(step_distance, 2),
            edge_margin=round(edge_margin, 2),
            bridge_width=round(bridge_width, 2),
            parts_per_row=2,
            utilization_rate=round(utilization, 2),
            carrier_type="双侧载体",
            pilot_hole_diameter=round(pilot_diameter, 2),
            pilot_position="中间载体区域",
            total_stations=self._estimate_stations(config),
            total_length=round(self._estimate_total_length(config, step_distance), 2),
            warnings=warnings,
            details={
                "part_area": round(part_area, 4),
                "total_area": round(total_area, 4),
                "layout_type": "双排",
                "material_thickness": config.material_thickness,
                "press_speed": config.press_speed,
            }
        )

    def _calc_staggered_layout(self, config: StripLayoutConfig, edge_margin: float,
                              bridge_width: float) -> LayoutResult:
        """交错对排排样计算"""
        step_distance = config.part_length / 2 + bridge_width
        strip_width = config.part_width + 2 * edge_margin

        part_area = config.part_width * config.part_length
        used_area = part_area * 2
        total_area = step_distance * strip_width * 2
        utilization = used_area / total_area * 100 if total_area > 0 else 0

        pilot_diameter = max(2.0, config.material_thickness * 4)

        warnings = []
        if config.material_thickness > 0.5:
            warnings.append("厚料不建议使用交错排样")

        return LayoutResult(
            success=True,
            strip_width=round(strip_width, 2),
            step_distance=round(step_distance, 2),
            edge_margin=round(edge_margin, 2),
            bridge_width=round(bridge_width, 2),
            parts_per_row=2,
            utilization_rate=round(utilization, 2),
            carrier_type="双侧载体",
            pilot_hole_diameter=round(pilot_diameter, 2),
            pilot_position="两侧交替布置",
            total_stations=self._estimate_stations(config),
            total_length=round(self._estimate_total_length(config, step_distance), 2),
            warnings=warnings,
            details={
                "part_area": round(part_area, 4),
                "total_area": round(total_area, 4),
                "layout_type": "交错对排",
                "material_thickness": config.material_thickness,
                "press_speed": config.press_speed,
            }
        )

    def _calc_flip_layout(self, config: StripLayoutConfig, edge_margin: float,
                          bridge_width: float) -> LayoutResult:
        """正反排排样计算"""
        step_distance = config.part_length + bridge_width
        strip_width = config.part_width + 2 * edge_margin

        part_area = config.part_width * config.part_length
        used_area = part_area * 2
        total_area = step_distance * strip_width * 2
        utilization = used_area / total_area * 100 if total_area > 0 else 0

        pilot_diameter = max(2.0, config.material_thickness * 4)

        warnings = []
        if config.material_thickness > 0.4:
            warnings.append("厚料正反排样难度较大")

        return LayoutResult(
            success=True,
            strip_width=round(strip_width, 2),
            step_distance=round(step_distance, 2),
            edge_margin=round(edge_margin, 2),
            bridge_width=round(bridge_width, 2),
            parts_per_row=2,
            utilization_rate=round(utilization, 2),
            carrier_type="双侧载体",
            pilot_hole_diameter=round(pilot_diameter, 2),
            pilot_position="两侧对称布置",
            total_stations=self._estimate_stations(config),
            total_length=round(self._estimate_total_length(config, step_distance), 2),
            warnings=warnings,
            details={
                "part_area": round(part_area, 4),
                "total_area": round(total_area, 4),
                "layout_type": "正反排",
                "material_thickness": config.material_thickness,
                "press_speed": config.press_speed,
            }
        )

    def _estimate_stations(self, config: StripLayoutConfig) -> int:
        """估算工位数量"""
        base_stations = 3  # 冲导正孔 + 空工位 + 切断
        operations = self._estimate_operations(config)
        return base_stations + len(operations)

    def _estimate_operations(self, config: StripLayoutConfig) -> List[str]:
        """估算工序数量"""
        operations = ["冲裁外形"]

        if config.part_width < 10:
            operations.append("预冲孔")

        if config.part_length > 30:
            operations.append("折弯1")
            operations.append("折弯2")

        if config.material_thickness <= 0.3:
            operations.append("成型")

        return operations

    def _estimate_total_length(self, config: StripLayoutConfig, step_distance: float) -> float:
        """估算料带总长度"""
        stations = self._estimate_stations(config)
        return stations * step_distance + 50  # 加上首尾余量

    def generate_multiple_layouts(self, config: StripLayoutConfig) -> List[LayoutResult]:
        """生成多种排样方案对比"""
        layouts = []
        layout_types = ["single", "double", "staggered"]

        if config.part_length / config.part_width > 3:
            layout_types.append("flip")
        
        if config.part_width < 15 and config.press_speed <= 500:
            layout_types.append("multi_row")

        for layout_type in layout_types:
            cfg = StripLayoutConfig(
                part_width=config.part_width,
                part_length=config.part_length,
                strip_width=config.strip_width,
                material_thickness=config.material_thickness,
                material_type=config.material_type,
                press_speed=config.press_speed,
                layout_type=layout_type,
                carrier_type=config.carrier_type,
                pilot_type=config.pilot_type
            )
            result = self.calculate_layout(cfg)
            if result.success:
                layouts.append(result)

        return sorted(layouts, key=lambda x: (-x.utilization_rate, x.total_stations))

    def recommend_best_layout(self, config: StripLayoutConfig) -> dict:
        """推荐最优排样方案"""
        layouts = self.generate_multiple_layouts(config)
        
        if not layouts:
            return {"error": "未找到合适的排样方案"}

        best_by_utilization = layouts[0]
        best_by_complexity = min(layouts, key=lambda x: x.total_stations)
        
        weighted_scores = []
        for layout in layouts:
            utilization_score = layout.utilization_rate / 100
            complexity_score = 1 - (layout.total_stations / 20)
            speed_score = 1 if layout.carrier_type in ["double", "reinforced"] else 0.8
            
            weighted_score = 0.5 * utilization_score + 0.3 * complexity_score + 0.2 * speed_score
            weighted_scores.append({
                "layout": layout,
                "score": weighted_score,
                "utilization_score": utilization_score,
                "complexity_score": complexity_score,
                "speed_score": speed_score
            })

        weighted_scores.sort(key=lambda x: -x["score"])
        best_overall = weighted_scores[0]

        return {
            "best_by_utilization": best_by_utilization,
            "best_by_complexity": best_by_complexity,
            "best_overall": best_overall["layout"],
            "recommendation": best_overall["layout"].layout_type,
            "all_options": layouts,
            "score_details": weighted_scores[0]
        }

    def calculate_layout(self, config: StripLayoutConfig) -> LayoutResult:
        """计算排样方案"""
        try:
            edge_margin = self._get_min_edge_margin(config.material_thickness)
            bridge_width = self._get_min_bridge_width(config.material_thickness)

            if config.layout_type == "single":
                return self._calc_single_layout(config, edge_margin, bridge_width)
            elif config.layout_type == "double":
                return self._calc_double_layout(config, edge_margin, bridge_width)
            elif config.layout_type == "staggered":
                return self._calc_staggered_layout(config, edge_margin, bridge_width)
            elif config.layout_type == "flip":
                return self._calc_flip_layout(config, edge_margin, bridge_width)
            elif config.layout_type == "multi_row":
                return self._calc_multi_row_layout(config, edge_margin, bridge_width)
            else:
                return LayoutResult(success=False, error=f"不支持的排样类型: {config.layout_type}")
        except Exception:
            logger.exception("排样设计失败")
            return LayoutResult(success=False, error="排样设计失败，请稍后重试")

    def _calc_multi_row_layout(self, config: StripLayoutConfig, edge_margin: float,
                              bridge_width: float) -> LayoutResult:
        """多列并排排样计算"""
        rows = 3 if config.part_width < 8 else 2
        step_distance = config.part_length + bridge_width
        strip_width = rows * config.part_width + (rows + 1) * edge_margin

        part_area = config.part_width * config.part_length
        used_area = part_area * rows
        total_area = step_distance * strip_width
        utilization = used_area / total_area * 100 if total_area > 0 else 0

        pilot_diameter = max(2.5, config.material_thickness * 4)

        warnings = []
        if config.press_speed > 400:
            warnings.append("高速冲压建议使用较少列数")
        if rows == 3 and config.part_width < 5:
            warnings.append("三列并排时零件宽度较小，需注意送料精度")

        return LayoutResult(
            success=True,
            strip_width=round(strip_width, 2),
            step_distance=round(step_distance, 2),
            edge_margin=round(edge_margin, 2),
            bridge_width=round(bridge_width, 2),
            parts_per_row=rows,
            utilization_rate=round(utilization, 2),
            carrier_type="双侧加强载体",
            pilot_hole_diameter=round(pilot_diameter, 2),
            pilot_position="两侧交替布置",
            total_stations=self._estimate_stations(config),
            total_length=round(self._estimate_total_length(config, step_distance), 2),
            warnings=warnings,
            details={
                "part_area": round(part_area, 4),
                "total_area": round(total_area, 4),
                "layout_type": "多列并排",
                "material_thickness": config.material_thickness,
                "press_speed": config.press_speed,
                "rows": rows
            }
        )

    def analyze_layout_feasibility(self, config: StripLayoutConfig) -> dict:
        """分析排样可行性"""
        issues = []
        recommendations = []

        if config.part_width < 1:
            issues.append("零件宽度过小，建议增加或调整排样方式")
            recommendations.append("考虑采用多列并排排样")
        
        if config.part_length / config.part_width > 8:
            issues.append("零件长宽比过大，送料稳定性可能受影响")
            recommendations.append("建议采用交错排样或正反排样")
        
        if config.material_thickness <= 0.15 and config.press_speed > 600:
            issues.append("薄料高速冲压存在风险")
            recommendations.append("建议降低冲速或采用加强载体")
        
        if config.press_speed > 600 and config.layout_type == "double":
            issues.append("双排排样在高速冲压时稳定性较差")
            recommendations.append("建议改用单排或交错排样")

        utilization_check = self.generate_multiple_layouts(config)
        if utilization_check:
            max_util = max(l.utilization_rate for l in utilization_check)
            if max_util < 70:
                issues.append(f"材料利用率较低({max_util:.1f}%)")
                recommendations.append("建议调整排样方式或零件布局")

        return {
            "feasible": len(issues) == 0,
            "issues": issues,
            "recommendations": recommendations,
            "max_utilization": max_util if utilization_check else 0
        }

    def calculate_stations(self, operations: List[dict]) -> List[StationConfig]:
        """工位排布计算"""
        stations = []
        station_num = 0

        station_num += 1
        stations.append(StationConfig(
            station=station_num,
            name="冲导正孔",
            type="pilot_hole",
            description="冲出导正销用孔，保证送料精度"
        ))

        station_num += 1
        stations.append(StationConfig(
            station=station_num,
            name="空工位",
            type="idle",
            description="导正定位，确保精度"
        ))

        for op in operations:
            station_num += 1
            stations.append(StationConfig(
                station=station_num,
                name=op.get("name", f"工位{station_num}"),
                type=op.get("type", "processing"),
                description=op.get("description", ""),
                operations=op.get("operations", [])
            ))

            if op.get("needs_idle", False):
                station_num += 1
                stations.append(StationConfig(
                    station=station_num,
                    name="空工位",
                    type="idle",
                    description="成型干涉避让/镶件安装空间"
                ))

        station_num += 1
        stations.append(StationConfig(
            station=station_num,
            name="切断",
            type="cut_off",
            description="切断载体，分离成品"
        ))

        return stations

    def get_carrier_type_options(self) -> List[dict]:
        """获取载体类型选项"""
        return [
            {"value": "double", "label": "双侧载体", "description": "两侧均有载体，强度高，适合高速冲压"},
            {"value": "single", "label": "单侧载体", "description": "仅单侧有载体，材料利用率高"},
            {"value": "middle", "label": "中间载体", "description": "载体位于料带中央，适合双排排样"},
            {"value": "reinforced", "label": "加强载体", "description": "加厚载体，适合薄料高速冲压"}
        ]

    def calculate_carrier_strength(self, config: StripLayoutConfig,
                                   layout_result: LayoutResult) -> dict:
        """计算载体强度"""
        carrier_width = (layout_result.strip_width - config.part_width * layout_result.parts_per_row -
                        2 * layout_result.edge_margin) / 2 if layout_result.parts_per_row > 0 else 0

        min_carrier_width = self._get_min_edge_margin(config.material_thickness) * 1.2

        material_strength = {
            "C5191": 380,
            "C5210": 400,
            "C17200": 550,
            "SUS301": 530,
            "SUS304": 520,
            "C2680": 320
        }

        strength = material_strength.get(config.material_type, 380)
        max_allowable_force = carrier_width * config.material_thickness * strength / 1000

        is_strong_enough = carrier_width >= min_carrier_width

        return {
            "carrier_width": round(carrier_width, 2),
            "min_carrier_width": round(min_carrier_width, 2),
            "max_allowable_force": round(max_allowable_force, 2),
            "is_strong_enough": is_strong_enough,
            "suggestion": "载体强度足够" if is_strong_enough else f"载体宽度不足，建议增加到 {min_carrier_width:.2f}mm"
        }

    def calculate_pilot_hole(self, config: StripLayoutConfig) -> dict:
        """计算导正孔参数"""
        diameter = max(2.0, config.material_thickness * 4)
        tolerance = "+0.005/-0"
        guide_margin = diameter * 0.15
        min_spacing = 25.0

        return {
            "diameter": round(diameter, 2),
            "tolerance": tolerance,
            "guide_margin": round(guide_margin, 3),
            "min_spacing": min_spacing,
            "recommended_pin_material": "硬质合金或高速钢",
            "surface_finish": "Ra0.2",
            "lead_angle": "15-30°"
        }

    def calculate_material_usage(self, config: StripLayoutConfig,
                                 layout_result: LayoutResult,
                                 coil_weight: float = 50.0) -> dict:
        """计算材料利用率"""
        material_density = {
            "C5191": 8.80,
            "C5210": 8.80,
            "C17200": 8.25,
            "SUS301": 7.93,
            "SUS304": 7.93,
            "C2680": 8.50,
            "T2": 8.96
        }

        density = material_density.get(config.material_type, 8.80)

        part_weight = config.part_width * config.part_length * config.material_thickness * density / 1000
        strip_weight_per_step = layout_result.strip_width * layout_result.step_distance * config.material_thickness * density / 1000
        parts_per_kg = 1000 / (strip_weight_per_step / layout_result.parts_per_row)
        total_parts = int(coil_weight * parts_per_kg)

        return {
            "part_weight": round(part_weight, 6),
            "part_weight_unit": "g",
            "strip_weight_per_step": round(strip_weight_per_step, 6),
            "utilization_rate": layout_result.utilization_rate,
            "parts_per_kg": round(parts_per_kg, 1),
            "total_parts": total_parts,
            "scrap_rate": round((1 - layout_result.utilization_rate / 100) * 100, 2),
            "scrap_rate_unit": "%"
        }

    def get_anti_jump_chips_recommendations(self, config: StripLayoutConfig) -> List[dict]:
        """获取防跳屑设计建议"""
        recommendations = []

        if config.material_thickness <= 0.3:
            recommendations.append({
                "type": "凹模漏料",
                "suggestion": "增大凹模漏料锥度至15-20°，便于废料下落",
                "priority": "high"
            })
            recommendations.append({
                "type": "漏料孔设计",
                "suggestion": "漏料孔直径应大于废料最大尺寸的1.5倍",
                "priority": "high"
            })

        if config.press_speed > 400:
            recommendations.append({
                "type": "顶针",
                "suggestion": "增加顶料针，防止废料上浮",
                "priority": "high"
            })
            recommendations.append({
                "type": "弹簧顶针",
                "suggestion": "使用强力弹簧顶针，确保废料稳定下落",
                "priority": "high"
            })

        if config.part_width < 5:
            recommendations.append({
                "type": "吹气装置",
                "suggestion": "设置吹气装置，及时吹走小废料",
                "priority": "high"
            })

        if config.part_length < 8:
            recommendations.append({
                "type": "废料收集",
                "suggestion": "小尺寸废料建议使用真空吸附收集",
                "priority": "medium"
            })

        recommendations.append({
            "type": "负压吸附",
            "suggestion": "考虑使用负压吸附装置收集废料",
            "priority": "medium"
        })

        recommendations.append({
            "type": "废料检测",
            "suggestion": "安装废料堵塞检测传感器，及时发现异常",
            "priority": "medium"
        })

        if config.material_type in ["SUS301", "SUS304"]:
            recommendations.append({
                "type": "润滑",
                "suggestion": "不锈钢材料建议增加润滑，减少废料粘连",
                "priority": "high"
            })

        return recommendations

    def optimize_station_load_balance(self, operations: List[dict], 
                                     punch_forces: List[float]) -> dict:
        """工位负荷平衡优化"""
        if not operations or not punch_forces:
            return {"error": "缺少操作或冲压力数据"}

        total_force = sum(punch_forces)
        avg_force = total_force / len(punch_forces)
        max_force = max(punch_forces)
        min_force = min(punch_forces)

        balance_ratio = min_force / max_force if max_force > 0 else 0
        is_balanced = balance_ratio > 0.7

        suggestions = []
        if not is_balanced:
            max_idx = punch_forces.index(max_force)
            suggestions.append(f"工位{max_idx + 1}载荷过大，建议拆分或转移部分操作")
            
            if max_force > avg_force * 1.5:
                suggestions.append("考虑将复杂成型操作分散到多个工位")

        return {
            "total_force": round(total_force, 2),
            "average_force": round(avg_force, 2),
            "max_force": round(max_force, 2),
            "min_force": round(min_force, 2),
            "balance_ratio": round(balance_ratio, 2),
            "is_balanced": is_balanced,
            "suggestions": suggestions,
            "force_distribution": [round(f, 2) for f in punch_forces]
        }

    def calculate_coil_usage(self, config: StripLayoutConfig, 
                            layout_result: LayoutResult,
                            coil_width: float = 400,
                            coil_weight: float = 50.0) -> dict:
        """计算卷料使用情况"""
        material_density = {
            "C5191": 8.80,
            "C5210": 8.80,
            "C17200": 8.25,
            "SUS301": 7.93,
            "SUS304": 7.93,
            "C2680": 8.50,
            "T2": 8.96,
            "H62": 8.43,
            "H65": 8.40,
            "SPTE": 7.85
        }

        density = material_density.get(config.material_type, 8.80)
        
        strip_length_per_part = layout_result.step_distance / layout_result.parts_per_row
        part_weight = config.part_width * config.part_length * config.material_thickness * density / 1000
        
        parts_per_coil = int((coil_width / layout_result.strip_width) * 
                           (coil_weight * 1000 / (layout_result.strip_width * strip_length_per_part * config.material_thickness * density / 1000)))
        
        scrap_weight = coil_weight * (1 - layout_result.utilization_rate / 100)

        return {
            "parts_per_coil": parts_per_coil,
            "coils_for_100k": int(100000 / parts_per_coil) + 1,
            "scrap_weight_per_coil": round(scrap_weight, 2),
            "part_weight": round(part_weight, 6),
            "material_cost_per_100k": round(100000 * part_weight * 0.085, 2),
            "utilization_rate": layout_result.utilization_rate,
            "recommended_coil_width": coil_width
        }

    def get_layout_templates(self) -> List[dict]:
        """获取排样模板库"""
        return [
            {
                "name": "单排端子",
                "layout_type": "single",
                "description": "适用于中等尺寸端子，通用性强",
                "best_for": ["通用端子", "中等尺寸", "高速冲压"]
            },
            {
                "name": "双排端子",
                "layout_type": "double",
                "description": "材料利用率高，适合大批量生产",
                "best_for": ["大批量", "对称零件", "低速冲压"]
            },
            {
                "name": "交错对排",
                "layout_type": "staggered",
                "description": "适合细长端子，提高材料利用率",
                "best_for": ["细长零件", "高利用率要求"]
            },
            {
                "name": "正反排",
                "layout_type": "flip",
                "description": "适合长宽比大的端子",
                "best_for": ["长宽比>3", "节省材料"]
            },
            {
                "name": "多列并排",
                "layout_type": "multi_row",
                "description": "适合微小端子，提高生产效率",
                "best_for": ["微小端子", "多列生产"]
            }
        ]