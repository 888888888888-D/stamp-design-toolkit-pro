"""
高速级进模设计模块
提供料带排样、工位计算和高速冲压参数配置
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class ProgressiveDieConfig:
    strip_width: float = 0.0
    step_distance: float = 0.0
    num_stations: int = 1
    pitch: float = 0.0
    material_thickness: float = 1.0
    material_type: str = "碳钢"
    press_speed: int = 200
    lubrication: str = "油雾"
    strip_guide: str = "双侧导料"
    pilot_type: str = "导正销"
    strip_carrier: str = "双侧载体"


class HighSpeedProgressiveDie:
    """高速级进模设计"""

    def generate_strip_layout(self, part_data: dict, strip_width: float,
                              material: dict) -> dict:
        """料带排样

        Args:
            part_data: 零件数据 {width, length, shape}
            strip_width: 条料宽度
            material: 材料属性

        Returns:
            排样结果
        """
        part_width = part_data.get("width", 50)
        part_length = part_data.get("length", 100)
        thickness = material.get("thickness", 1.0)

        edge_margin = self._calc_edge_margin(thickness)
        bridge_width = self._calc_bridge_width(thickness)
        step_distance = part_length + bridge_width

        parts_per_row = int((strip_width - 2 * edge_margin + bridge_width) /
                            (part_width + bridge_width))
        if parts_per_row < 1:
            parts_per_row = 1

        utilization = (part_width * part_length * parts_per_row) / (step_distance * strip_width) * 100

        return {
            "strip_width": strip_width,
            "step_distance": round(step_distance, 2),
            "edge_margin": edge_margin,
            "bridge_width": bridge_width,
            "parts_per_row": parts_per_row,
            "utilization_rate": round(utilization, 2),
            "layout_type": "单排" if parts_per_row == 1 else "多排",
            "carrier_type": "双侧载体" if strip_width > 50 else "单侧载体",
            "pilot_hole_diameter": round(max(3, thickness * 2), 1),
            "pilot_position": "废料区域"
        }

    def calculate_stations(self, operations: list) -> dict:
        """工位计算

        Args:
            operations: 工序列表，每项包含 {type, description}

        Returns:
            工位安排
        """
        stations = []
        station_num = 0

        station_num += 1
        stations.append({
            "station": station_num,
            "name": "冲导正孔",
            "type": "pilot_hole",
            "description": "冲出导正销用孔"
        })

        station_num += 1
        stations.append({
            "station": station_num,
            "name": "空工位",
            "type": "idle",
            "description": "导正定位"
        })

        for op in operations:
            station_num += 1
            stations.append({
                "station": station_num,
                "name": op.get("name", f"工位{station_num}"),
                "type": op.get("type", "processing"),
                "description": op.get("description", "")
            })

        total_stations = len(stations)
        total_pitch = total_stations * 50

        return {
            "stations": stations,
            "total_stations": total_stations,
            "total_pitch": total_pitch,
            "estimated_die_length": total_pitch + 100
        }

    def get_high_speed_params(self) -> dict:
        """获取高速冲压专属参数"""
        return {
            "press_speed_range": "200-1200 SPM",
            "recommended_stroke": "20-40mm",
            "lubrication": {
                "type": "油雾润滑",
                "flow_rate": "0.5-2.0 ml/min",
                "nozzle_count": "每2-3工位1个"
            },
            "strip_guide": {
                "type": "滚轮导料",
                "clearance": "0.05-0.1mm",
                "material": "硬质合金"
            },
            "pilot_requirements": {
                "diameter_tolerance": "+0.005/-0",
                "surface_finish": "Ra0.2",
                "material": "硬质合金或高速钢",
                "lead_angle": "15-30°"
            },
            "die_plate_requirements": {
                "material": "硬质合金或粉末高速钢",
                "hardness": "HRC62-65",
                "surface_finish": "Ra0.1-0.2",
                "coating": "TiN或TiCN"
            },
            "safety_features": [
                "误送检测装置",
                "材料末端检测",
                "废料堵塞检测",
                "双料检测",
                "模具保护装置"
            ]
        }

    def _calc_edge_margin(self, thickness: float) -> float:
        """计算搭边值"""
        if thickness <= 0.5:
            return 1.5
        elif thickness <= 1.0:
            return 2.0
        elif thickness <= 2.0:
            return 2.5
        elif thickness <= 3.0:
            return 3.0
        else:
            return 3.5

    def _calc_bridge_width(self, thickness: float) -> float:
        """计算搭桥宽度"""
        return self._calc_edge_margin(thickness) * 0.8