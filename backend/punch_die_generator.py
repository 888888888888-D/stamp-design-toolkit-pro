"""
冲裁模具设计生成器
根据零件参数自动生成冲裁模具组件设计
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class DieComponent:
    name: str
    component_type: str
    dimensions: dict
    material: str
    quantity: int = 1
    hardness: str = ""
    notes: str = ""


class PunchDieGenerator:
    """冲裁模具设计生成器"""

    def generate_die_set(self, part_thickness: float, part_material: str,
                         production_volume: str = "medium") -> list:
        """生成完整模具设计

        Args:
            part_thickness: 零件厚度 (mm)
            part_material: 零件材料
            production_volume: 生产批量 (low/medium/high)

        Returns:
            DieComponent列表
        """
        components = []

        is_high_volume = production_volume == "high"
        die_material = "SKD11" if is_high_volume else "Cr12MoV"
        punch_material = "SKH51" if is_high_volume else "Cr12MoV"

        plate_thickness = max(20, 25 + part_thickness * 3)
        die_thickness = max(25, 30 + part_thickness * 4)
        punch_plate_thickness = max(18, plate_thickness * 0.8)
        stripper_thickness = max(15, part_thickness * 8)
        base_plate_thickness = max(30, die_thickness * 0.8)

        # 上模座
        components.append(DieComponent(
            name="上模座",
            component_type="模座",
            dimensions={"length": 250, "width": 200, "thickness": base_plate_thickness},
            material="HT250",
            quantity=1
        ))

        # 上垫板
        components.append(DieComponent(
            name="上垫板",
            component_type="垫板",
            dimensions={"length": 200, "width": 160, "thickness": 10},
            material="45钢",
            hardness="HRC40-45",
            quantity=1
        ))

        # 凸模固定板
        components.append(DieComponent(
            name="凸模固定板",
            component_type="固定板",
            dimensions={"length": 200, "width": 160, "thickness": punch_plate_thickness},
            material="45钢",
            hardness="HRC38-42",
            quantity=1
        ))

        # 卸料板
        components.append(DieComponent(
            name="卸料板",
            component_type="卸料板",
            dimensions={"length": 200, "width": 160, "thickness": stripper_thickness},
            material="45钢",
            hardness="HRC40-45",
            quantity=1
        ))

        # 凸模
        components.append(DieComponent(
            name="凸模",
            component_type="凸模",
            dimensions={"diameter": 10, "length": 60},
            material=punch_material,
            hardness="HRC58-62",
            quantity=1,
            notes=f"适用于{part_material}, 厚度{part_thickness}mm"
        ))

        # 凹模
        components.append(DieComponent(
            name="凹模",
            component_type="凹模",
            dimensions={"length": 200, "width": 160, "thickness": die_thickness},
            material=die_material,
            hardness="HRC58-62",
            quantity=1
        ))

        # 凹模垫板
        components.append(DieComponent(
            name="凹模垫板",
            component_type="垫板",
            dimensions={"length": 200, "width": 160, "thickness": 10},
            material="45钢",
            hardness="HRC40-45",
            quantity=1
        ))

        # 下模座
        components.append(DieComponent(
            name="下模座",
            component_type="模座",
            dimensions={"length": 250, "width": 200, "thickness": base_plate_thickness + 10},
            material="HT250",
            quantity=1
        ))

        # 导柱
        components.append(DieComponent(
            name="导柱",
            component_type="导向件",
            dimensions={"diameter": 25, "length": 150},
            material="GCr15",
            hardness="HRC58-62",
            quantity=2
        ))

        # 导套
        components.append(DieComponent(
            name="导套",
            component_type="导向件",
            dimensions={"outer_diameter": 38, "inner_diameter": 25, "length": 80},
            material="GCr15",
            hardness="HRC58-62",
            quantity=2
        ))

        # 弹簧
        components.append(DieComponent(
            name="矩形弹簧",
            component_type="弹性元件",
            dimensions={"wire_dia": 3.0, "outer_dia": 25, "free_len": 100},
            material="60Si2Mn",
            quantity=4
        ))

        # 定位销
        components.append(DieComponent(
            name="圆柱销",
            component_type="定位件",
            dimensions={"diameter": 8, "length": 40},
            material="45钢",
            hardness="HRC50-55",
            quantity=4
        ))

        # 螺钉
        components.append(DieComponent(
            name="内六角螺钉",
            component_type="紧固件",
            dimensions={"size": "M8", "length": 40},
            material="12.9级",
            quantity=8
        ))

        return components

    def _calculate_die_wall_thickness(self, thickness: float) -> float:
        """计算凹模壁厚"""
        return max(20, 30 + thickness * 5)

    def _calculate_stripper_thickness(self, thickness: float) -> float:
        """计算卸料板厚度"""
        return max(15, thickness * 8)

    def _select_material_for_volume(self, volume: str) -> dict:
        """根据批量选择材料"""
        if volume == "high":
            return {"die": "SKD11", "punch": "SKH51", "stripper": "SKD11"}
        elif volume == "medium":
            return {"die": "Cr12MoV", "punch": "Cr12MoV", "stripper": "Cr12MoV"}
        else:
            return {"die": "Cr12", "punch": "Cr12", "stripper": "45钢"}