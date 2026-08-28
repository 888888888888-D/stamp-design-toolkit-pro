"""参数化 3D 模具模型构建器

根据冲压工艺参数（板厚、材料、批量、模具类型）生成完整的模具装配数据，
包含上模座、上垫板、凸模固定板、卸料板、凸模、凹模、下垫板、下模座、
导柱、导套、弹簧、螺钉、销钉等全部组件，并标注孔位、槽位等加工特征。

输出数据结构可直接被前端 Three.js 渲染，也可被 exporter 转为 STL/OBJ。
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class DieType(str, Enum):
    """模具类型"""
    BLANKING = "blanking"          # 冲裁模
    BENDING = "bending"            # 弯曲模
    DRAWING = "drawing"            # 拉深模
    PROGRESSIVE = "progressive"    # 级进模
    COMPOUND = "compound"          # 复合模


# 组件颜色映射（与前端 COMPONENT_COLORS 保持一致并扩展）
COMPONENT_COLORS: dict[str, int] = {
    "上模座": 0x3a7bd5,
    "上垫板": 0x5a9cf5,
    "凸模固定板": 0x4a8ce5,
    "卸料板": 0x6aacff,
    "卸料板垫板": 0x7ab5ff,
    "凸模": 0xff6b6b,
    "凹模": 0x845ef7,
    "凹模镶件": 0x9775fa,
    "凹模垫板": 0x7a6af7,
    "下模座": 0x2a6bc5,
    "导柱": 0x95a5a6,
    "导套": 0xbdc3c7,
    "矩形弹簧": 0xf39c12,
    "氮气弹簧": 0xe67e22,
    "圆柱销": 0x95a5a6,
    "内六角螺钉": 0x7f8c8d,
    "卸料螺钉": 0x95a5a6,
    "顶料销": 0xe74c3c,
    "弯曲凸模": 0xff8787,
    "弯曲凹模": 0xa29bfe,
    "拉深凸模": 0xffa94d,
    "拉深凹模": 0xb197fc,
    "压边圈": 0xffd43b,
    "定位销": 0x74b9ff,
    "侧刃": 0xfd79a8,
    "导正销": 0x55efc4,
}

# 材料密度 (g/cm³)
MATERIAL_DENSITY: dict[str, float] = {
    "HT250": 7.2, "HT300": 7.3,
    "45钢": 7.85, "45#": 7.85, "45#淬火": 7.85,
    "Cr12": 7.87, "Cr12MoV": 7.85, "SKD11": 7.85,
    "SKH51": 8.1, "SKH9": 8.1, "W6Mo5Cr4V2": 8.1,
    "GCr15": 7.81,
    "60Si2Mn": 7.85,
    "Q235": 7.85, "SPCC": 7.85,
    "C5191": 8.8, "C5210": 8.8, "C2680": 8.5, "C17200": 8.25,
    "SUS301": 7.93, "SUS304": 7.93,
    "12.9级": 7.85,
}


def get_default_config() -> dict:
    """获取默认模具配置"""
    return {
        "die_type": DieType.BLANKING.value,
        "part_thickness": 0.5,
        "part_material": "C5191",
        "production_volume": "medium",  # low / medium / high
        "die_length": 250,
        "die_width": 200,
        "punch_diameter": 10,
        "punch_length": 60,
        "guide_pillar_diameter": 25,
        "guide_pillar_count": 4,
        "spring_count": 4,
        "closing_height": 220,
        "stripper_stroke": 12,
        "spm": 200,  # 每分钟冲程数
        "bend_angle": 90,
        "bend_radius": 2.0,
        "draw_diameter": 30,
        "draw_depth": 15,
        "stations": 4,
    }


@dataclass
class Component3D:
    """3D 组件数据结构"""
    id: str
    name: str
    comp_type: str  # plate / cylinder / punch / die / spring / bolt / pin / ring
    shape: str  # box / cylinder / tube / torus / custom
    width: float = 0.0   # X 方向
    depth: float = 0.0   # Z 方向
    height: float = 0.0  # Y 方向
    diameter: float = 0.0
    inner_diameter: float = 0.0
    position: dict = field(default_factory=lambda: {"x": 0, "y": 0, "z": 0})
    rotation: dict = field(default_factory=lambda: {"x": 0, "y": 0, "z": 0})
    material: str = ""
    hardness: str = ""
    color: int = 0x888888
    quantity: int = 1
    weight: float = 0.0
    features: list = field(default_factory=list)
    notes: str = ""
    group: str = "upper"  # upper / lower / fastener / elastic / guide

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "component_type": self.comp_type,
            "shape": self.shape,
            "dimensions": {
                "width": round(self.width, 2),
                "depth": round(self.depth, 2),
                "height": round(self.height, 2),
                "thickness": round(self.height, 2),
                "diameter": round(self.diameter, 2),
                "inner_diameter": round(self.inner_diameter, 2),
                "length": round(max(self.height, self.diameter), 2),
            },
            "position": {k: round(v, 2) for k, v in self.position.items()},
            "rotation": self.rotation,
            "material": self.material,
            "hardness": self.hardness,
            "color": self.color,
            "quantity": self.quantity,
            "weight": round(self.weight, 3),
            "features": self.features,
            "notes": self.notes,
            "group": self.group,
        }


class Stamping3DBuilder:
    """参数化 3D 模具构建器"""

    def __init__(self, config: dict | None = None):
        self.config = get_default_config()
        if config:
            self.config.update(config)
        self.components: list[Component3D] = []

    # ------------------------------------------------------------------
    # 主入口
    # ------------------------------------------------------------------
    def build(self) -> dict:
        """构建完整模具 3D 装配"""
        self.components = []
        die_type = self.config.get("die_type", DieType.BLANKING.value)

        if die_type == DieType.BENDING.value:
            self._build_bending_die()
        elif die_type == DieType.DRAWING.value:
            self._build_drawing_die()
        elif die_type == DieType.PROGRESSIVE.value:
            self._build_progressive_die()
        elif die_type == DieType.COMPOUND.value:
            self._build_compound_die()
        else:
            self._build_blanking_die()

        assembly = self._assemble()
        return assembly

    # ------------------------------------------------------------------
    # 冲裁模
    # ------------------------------------------------------------------
    def _build_blanking_die(self) -> None:
        t = float(self.config["part_thickness"])
        volume = self.config.get("production_volume", "medium")
        L = float(self.config["die_length"])
        W = float(self.config["die_width"])
        pd = float(self.config["punch_diameter"])
        is_high = volume == "high"

        die_mat = "SKD11" if is_high else "Cr12MoV"
        punch_mat = "SKH51" if is_high else "Cr12MoV"
        base_mat = "HT300" if is_high else "HT250"

        # 板厚经验公式
        plate_thick = max(20, 25 + t * 3)
        die_thick = max(25, 30 + t * 4)
        punch_plate_thick = max(18, plate_thick * 0.8)
        stripper_thick = max(15, t * 8)
        pad_thick = 10
        upper_base_thick = max(30, die_thick * 0.9)
        lower_base_thick = max(35, die_thick * 1.0)

        # 导柱
        gp_d = float(self.config["guide_pillar_diameter"])
        gp_count = int(self.config["guide_pillar_count"])

        # ---- 上模部分（从上到下，Y 递增方向）----
        y = 0.0

        # 上模座
        upper_base = self._make_plate(
            "upper_base", "上模座", L, W, upper_base_thick, y,
            base_mat, "", "upper",
            holes=self._guide_holes(L, W, gp_d, gp_count, "upper"),
        )
        y += upper_base_thick

        # 上垫板
        upper_pad = self._make_plate(
            "upper_pad", "上垫板", L * 0.8, W * 0.8, pad_thick, y,
            "45#淬火", "HRC40-45", "upper",
        )
        y += pad_thick

        # 凸模固定板
        punch_plate = self._make_plate(
            "punch_plate", "凸模固定板", L * 0.8, W * 0.8, punch_plate_thick, y,
            "45#淬火", "HRC38-42", "upper",
            holes=[{"type": "hole", "x": 0, "z": 0, "diameter": pd + 0.02, "through": True, "name": "凸模安装孔"}],
        )
        y += punch_plate_thick

        # 卸料板垫板（高批量时增加）
        if is_high:
            stripper_pad = self._make_plate(
                "stripper_pad", "卸料板垫板", L * 0.8, W * 0.8, pad_thick, y,
                "45#淬火", "HRC40-45", "upper",
            )
            y += pad_thick

        # 卸料板
        stripper = self._make_plate(
            "stripper", "卸料板", L * 0.8, W * 0.8, stripper_thick, y,
            "Cr12", "HRC52-56", "upper",
            holes=[{"type": "hole", "x": 0, "z": 0, "diameter": pd + 0.5, "through": True, "name": "卸料过孔"}],
        )
        stripper_y = y
        y += stripper_thick

        # 凸模
        punch_len = float(self.config["punch_length"])
        punch = Component3D(
            id="punch", name="凸模", comp_type="punch", shape="cylinder",
            diameter=pd, height=punch_len,
            position={"x": 0, "y": y - punch_len / 2 + 5, "z": 0},
            material=punch_mat, hardness="HRC58-62",
            color=COMPONENT_COLORS["凸模"], quantity=1, group="upper",
            notes=f"冲裁直径 {pd}mm，适用于 {self.config['part_material']} 厚度 {t}mm",
        )
        self._calc_weight(punch)
        self.components.append(punch)

        # 工作区域间隙
        y += 2  # 模具间隙空间

        # ---- 下模部分 ----
        # 凹模
        die = self._make_plate(
            "die", "凹模", L * 0.8, W * 0.8, die_thick, y,
            die_mat, "HRC58-62", "lower",
            holes=[{"type": "hole", "x": 0, "z": 0, "diameter": pd + 2 * t * 0.05, "through": True, "name": "凹模刃口"}],
        )
        y += die_thick

        # 凹模垫板
        lower_pad = self._make_plate(
            "lower_pad", "凹模垫板", L * 0.8, W * 0.8, pad_thick, y,
            "45#淬火", "HRC40-45", "lower",
        )
        y += pad_thick

        # 下模座
        lower_base = self._make_plate(
            "lower_base", "下模座", L, W, lower_base_thick, y,
            base_mat, "", "lower",
            holes=self._guide_holes(L, W, gp_d, gp_count, "lower"),
        )
        y += lower_base_thick

        # ---- 导向件 ----
        total_height = y
        gp_len = total_height * 0.7
        gp_positions = self._guide_positions(L, W, gp_count)
        for i, pos in enumerate(gp_positions):
            pillar = Component3D(
                id=f"guide_pillar_{i}", name="导柱", comp_type="guide", shape="cylinder",
                diameter=gp_d, height=gp_len,
                position={"x": pos["x"], "y": total_height - gp_len / 2, "z": pos["z"]},
                material="GCr15", hardness="HRC58-62",
                color=COMPONENT_COLORS["导柱"], quantity=1, group="guide",
            )
            self._calc_weight(pillar)
            self.components.append(pillar)

            # 导套（安装在上模座）
            bush = Component3D(
                id=f"guide_bush_{i}", name="导套", comp_type="guide", shape="tube",
                diameter=gp_d + 13, inner_diameter=gp_d + 0.02, height=upper_base_thick + 10,
                position={"x": pos["x"], "y": upper_base_thick / 2, "z": pos["z"]},
                material="GCr15", hardness="HRC58-62",
                color=COMPONENT_COLORS["导套"], quantity=1, group="guide",
            )
            self._calc_weight(bush)
            self.components.append(bush)

        # ---- 弹性元件 ----
        spring_count = int(self.config["spring_count"])
        spring_positions = self._spring_positions(L, W, spring_count)
        for i, pos in enumerate(spring_positions):
            spring = Component3D(
                id=f"spring_{i}", name="矩形弹簧", comp_type="elastic", shape="custom",
                diameter=25, height=80,
                position={"x": pos["x"], "y": stripper_y - 40, "z": pos["z"]},
                material="60Si2Mn", hardness="HRC45-50",
                color=COMPONENT_COLORS["矩形弹簧"], quantity=1, group="elastic",
                notes="卸料弹簧，预压 10mm",
            )
            self._calc_weight(spring)
            self.components.append(spring)

        # ---- 紧固件 ----
        self._add_fasteners(L, W, upper_base_thick, lower_base_thick, total_height)

    # ------------------------------------------------------------------
    # 弯曲模
    # ------------------------------------------------------------------
    def _build_bending_die(self) -> None:
        t = float(self.config["part_thickness"])
        L = float(self.config["die_length"])
        W = float(self.config["die_width"])
        bend_angle = float(self.config.get("bend_angle", 90))
        bend_r = float(self.config.get("bend_radius", 2.0))
        volume = self.config.get("production_volume", "medium")
        is_high = volume == "high"

        die_mat = "SKD11" if is_high else "Cr12MoV"
        punch_mat = "SKH51" if is_high else "Cr12MoV"

        plate_thick = max(20, 25 + t * 3)
        die_thick = max(30, 35 + t * 4)
        punch_plate_thick = max(20, plate_thick * 0.85)
        pad_thick = 10
        upper_base_thick = max(30, die_thick * 0.9)
        lower_base_thick = max(35, die_thick * 1.0)
        gp_d = float(self.config["guide_pillar_diameter"])
        gp_count = int(self.config["guide_pillar_count"])

        y = 0.0
        # 上模座
        self._make_plate("upper_base", "上模座", L, W, upper_base_thick, y, "HT250", "", "upper",
                         holes=self._guide_holes(L, W, gp_d, gp_count, "upper"))
        y += upper_base_thick
        # 上垫板
        self._make_plate("upper_pad", "上垫板", L * 0.8, W * 0.8, pad_thick, y, "45#淬火", "HRC40-45", "upper")
        y += pad_thick
        # 凸模固定板
        self._make_plate("punch_plate", "凸模固定板", L * 0.8, W * 0.8, punch_plate_thick, y, "45#淬火", "HRC38-42", "upper")
        y += punch_plate_thick

        # 弯曲凸模（带圆角的长方体）
        bend_punch_w = W * 0.4
        bend_punch_h = 50
        bend_punch = Component3D(
            id="bend_punch", name="弯曲凸模", comp_type="punch", shape="box",
            width=bend_punch_w, depth=W * 0.6, height=bend_punch_h,
            position={"x": 0, "y": y + bend_punch_h / 2, "z": 0},
            material=punch_mat, hardness="HRC56-60",
            color=COMPONENT_COLORS["弯曲凸模"], quantity=1, group="upper",
            features=[{"type": "fillet", "edge": "bottom", "radius": bend_r}],
            notes=f"V形弯曲，角度 {bend_angle}°，圆角 R{bend_r}",
        )
        self._calc_weight(bend_punch)
        self.components.append(bend_punch)
        y += bend_punch_h + 5

        # 压料板
        pressure_thick = max(15, t * 6)
        pressure = self._make_plate(
            "pressure_plate", "压料板", L * 0.7, W * 0.7, pressure_thick, y,
            "45#淬火", "HRC40-45", "upper",
            holes=[{"type": "slot", "x": 0, "z": 0, "width": bend_punch_w + 2, "depth": W * 0.6 + 2, "through": True}],
        )
        y += pressure_thick + 3

        # 弯曲凹模（V形槽）
        bend_die = self._make_plate(
            "bend_die", "弯曲凹模", L * 0.8, W * 0.8, die_thick, y,
            die_mat, "HRC56-60", "lower",
            features=[{"type": "v_groove", "angle": bend_angle, "width": bend_punch_w + 2 * t + 2, "depth": die_thick * 0.6, "radius": bend_r + t}],
        )
        y += die_thick
        # 下垫板
        self._make_plate("lower_pad", "凹模垫板", L * 0.8, W * 0.8, pad_thick, y, "45#淬火", "HRC40-45", "lower")
        y += pad_thick
        # 下模座
        self._make_plate("lower_base", "下模座", L, W, lower_base_thick, y, "HT250", "", "lower",
                         holes=self._guide_holes(L, W, gp_d, gp_count, "lower"))
        total_height = y + lower_base_thick

        # 导柱导套
        self._add_guide_pillars(L, W, gp_d, gp_count, total_height, upper_base_thick)
        # 弹簧
        self._add_springs(L, W, 4, y - die_thick - pressure_thick)
        # 紧固件
        self._add_fasteners(L, W, upper_base_thick, lower_base_thick, total_height)

    # ------------------------------------------------------------------
    # 拉深模
    # ------------------------------------------------------------------
    def _build_drawing_die(self) -> None:
        t = float(self.config["part_thickness"])
        L = float(self.config["die_length"])
        W = float(self.config["die_width"])
        draw_d = float(self.config.get("draw_diameter", 30))
        draw_depth = float(self.config.get("draw_depth", 15))

        die_mat = "SKD11"
        punch_mat = "SKD11"
        plate_thick = max(25, 30 + t * 4)
        die_thick = max(35, 40 + draw_depth * 0.5)
        pad_thick = 12
        upper_base_thick = max(35, die_thick * 0.9)
        lower_base_thick = max(40, die_thick)
        gp_d = float(self.config["guide_pillar_diameter"])
        gp_count = 4

        y = 0.0
        self._make_plate("upper_base", "上模座", L, W, upper_base_thick, y, "HT300", "", "upper",
                         holes=self._guide_holes(L, W, gp_d, gp_count, "upper"))
        y += upper_base_thick
        self._make_plate("upper_pad", "上垫板", L * 0.8, W * 0.8, pad_thick, y, "45#淬火", "HRC40-45", "upper")
        y += pad_thick

        # 拉深凸模（圆柱形，顶部圆角）
        draw_punch_len = draw_depth + 30
        draw_punch = Component3D(
            id="draw_punch", name="拉深凸模", comp_type="punch", shape="cylinder",
            diameter=draw_d, height=draw_punch_len,
            position={"x": 0, "y": y + draw_punch_len / 2, "z": 0},
            material=punch_mat, hardness="HRC58-62",
            color=COMPONENT_COLORS["拉深凸模"], quantity=1, group="upper",
            features=[{"type": "fillet", "edge": "bottom", "radius": max(t * 4, 2)}],
            notes=f"拉深直径 {draw_d}mm，深度 {draw_depth}mm",
        )
        self._calc_weight(draw_punch)
        self.components.append(draw_punch)
        y += draw_punch_len + 5

        # 压边圈
        binder_d = draw_d + 2 * (t + 2)
        binder = Component3D(
            id="binder", name="压边圈", comp_type="ring", shape="tube",
            diameter=binder_d + 30, inner_diameter=draw_d + 0.5, height=25,
            position={"x": 0, "y": y + 12.5, "z": 0},
            material="Cr12MoV", hardness="HRC52-56",
            color=COMPONENT_COLORS["压边圈"], quantity=1, group="upper",
            notes="压边力由氮气弹簧提供",
        )
        self._calc_weight(binder)
        self.components.append(binder)
        y += 30

        # 拉深凹模（带拉深圆角）
        draw_die = self._make_plate(
            "draw_die", "拉深凹模", L * 0.8, W * 0.8, die_thick, y,
            die_mat, "HRC58-62", "lower",
            holes=[{"type": "hole", "x": 0, "z": 0, "diameter": draw_d + 2 * t + 0.02, "through": True, "name": "拉深凹模孔"}],
            features=[{"type": "fillet", "edge": "top_hole", "radius": max(t * 5, 3)}],
        )
        y += die_thick
        self._make_plate("lower_pad", "凹模垫板", L * 0.8, W * 0.8, pad_thick, y, "45#淬火", "HRC40-45", "lower")
        y += pad_thick
        self._make_plate("lower_base", "下模座", L, W, lower_base_thick, y, "HT300", "", "lower",
                         holes=self._guide_holes(L, W, gp_d, gp_count, "lower"))
        total_height = y + lower_base_thick

        self._add_guide_pillars(L, W, gp_d, gp_count, total_height, upper_base_thick)
        # 氮气弹簧（拉深模用）
        self._add_gas_springs(L, W, 4, y - die_thick - 30)
        self._add_fasteners(L, W, upper_base_thick, lower_base_thick, total_height)

    # ------------------------------------------------------------------
    # 级进模
    # ------------------------------------------------------------------
    def _build_progressive_die(self) -> None:
        t = float(self.config["part_thickness"])
        L = float(self.config["die_length"]) * 1.3  # 级进模更长
        W = float(self.config["die_width"])
        stations = int(self.config.get("stations", 4))
        pitch = (L * 0.7) / max(stations, 1)

        die_mat = "SKD11"
        punch_mat = "SKH51"
        plate_thick = max(22, 25 + t * 3)
        die_thick = max(28, 32 + t * 4)
        punch_plate_thick = max(20, plate_thick * 0.85)
        stripper_thick = max(18, t * 9)
        pad_thick = 10
        upper_base_thick = max(32, die_thick * 0.9)
        lower_base_thick = max(38, die_thick * 1.05)
        gp_d = float(self.config["guide_pillar_diameter"])
        gp_count = 4

        y = 0.0
        self._make_plate("upper_base", "上模座", L, W, upper_base_thick, y, "HT300", "", "upper",
                         holes=self._guide_holes(L, W, gp_d, gp_count, "upper"))
        y += upper_base_thick
        self._make_plate("upper_pad", "上垫板", L * 0.85, W * 0.8, pad_thick, y, "45#淬火", "HRC40-45", "upper")
        y += pad_thick
        self._make_plate("punch_plate", "凸模固定板", L * 0.85, W * 0.8, punch_plate_thick, y, "45#淬火", "HRC38-42", "upper")
        y += punch_plate_thick
        self._make_plate("stripper", "卸料板", L * 0.85, W * 0.8, stripper_thick, y, "Cr12", "HRC52-56", "upper")
        stripper_y = y
        y += stripper_thick + 2

        # 多工位凸模
        station_names = ["冲导正孔", "冲外形", "弯曲", "落料"]
        for i in range(stations):
            sx = (i - (stations - 1) / 2) * pitch
            p_d = max(3, 8 - i * 1.5)
            punch = Component3D(
                id=f"station_punch_{i}", name=f"{station_names[i % len(station_names)]}凸模",
                comp_type="punch", shape="cylinder",
                diameter=p_d, height=55,
                position={"x": sx, "y": y - 55 / 2 + 3, "z": 0},
                material=punch_mat, hardness="HRC58-62",
                color=COMPONENT_COLORS["凸模"], quantity=1, group="upper",
                notes=f"工位 {i + 1}",
            )
            self._calc_weight(punch)
            self.components.append(punch)

        # 侧刃（级进模定位）
        side_cut = Component3D(
            id="side_cut", name="侧刃", comp_type="punch", shape="box",
            width=4, depth=W * 0.3, height=50,
            position={"x": -L * 0.35, "y": y - 25, "z": 0},
            material="SKH51", hardness="HRC60-63",
            color=COMPONENT_COLORS["侧刃"], quantity=1, group="upper",
            notes="条料定距侧刃",
        )
        self._calc_weight(side_cut)
        self.components.append(side_cut)

        # 导正销
        for i in range(stations - 1):
            sx = (i - (stations - 1) / 2 + 0.5) * pitch
            pilot = Component3D(
                id=f"pilot_{i}", name="导正销", comp_type="pin", shape="cylinder",
                diameter=3, height=20,
                position={"x": sx, "y": y - 10, "z": 0},
                material="SKH51", hardness="HRC58-62",
                color=COMPONENT_COLORS["导正销"], quantity=1, group="upper",
            )
            self._calc_weight(pilot)
            self.components.append(pilot)

        y += 2

        # 凹模（多工位）
        die_holes = []
        for i in range(stations):
            sx = (i - (stations - 1) / 2) * pitch
            p_d = max(3, 8 - i * 1.5)
            die_holes.append({"type": "hole", "x": sx, "z": 0, "diameter": p_d + 2 * t * 0.05, "through": True})
        self._make_plate("die", "凹模", L * 0.85, W * 0.8, die_thick, y, die_mat, "HRC58-62", "lower", holes=die_holes)
        y += die_thick
        self._make_plate("lower_pad", "凹模垫板", L * 0.85, W * 0.8, pad_thick, y, "45#淬火", "HRC40-45", "lower")
        y += pad_thick
        self._make_plate("lower_base", "下模座", L, W, lower_base_thick, y, "HT300", "", "lower",
                         holes=self._guide_holes(L, W, gp_d, gp_count, "lower"))
        total_height = y + lower_base_thick

        self._add_guide_pillars(L, W, gp_d, gp_count, total_height, upper_base_thick)
        self._add_springs(L, W, 6, stripper_y - 40)
        self._add_fasteners(L, W, upper_base_thick, lower_base_thick, total_height)

    # ------------------------------------------------------------------
    # 复合模
    # ------------------------------------------------------------------
    def _build_compound_die(self) -> None:
        """复合模：冲孔落料同时进行"""
        t = float(self.config["part_thickness"])
        L = float(self.config["die_length"])
        W = float(self.config["die_width"])
        pd = float(self.config["punch_diameter"])

        die_mat = "SKD11"
        punch_mat = "SKH51"
        plate_thick = max(22, 28 + t * 3)
        die_thick = max(30, 35 + t * 4)
        pad_thick = 10
        upper_base_thick = max(32, die_thick * 0.9)
        lower_base_thick = max(38, die_thick * 1.0)
        gp_d = float(self.config["guide_pillar_diameter"])

        y = 0.0
        self._make_plate("upper_base", "上模座", L, W, upper_base_thick, y, "HT300", "", "upper",
                         holes=self._guide_holes(L, W, gp_d, 4, "upper"))
        y += upper_base_thick
        self._make_plate("upper_pad", "上垫板", L * 0.8, W * 0.8, pad_thick, y, "45#淬火", "HRC40-45", "upper")
        y += pad_thick

        # 凸凹模（复合模核心：外圆落料+内孔冲孔）
        punch_die = Component3D(
            id="punch_die", name="凸凹模", comp_type="punch", shape="tube",
            diameter=pd + 10, inner_diameter=pd * 0.4, height=55,
            position={"x": 0, "y": y + 27.5, "z": 0},
            material=punch_mat, hardness="HRC58-62",
            color=0xff6b6b, quantity=1, group="upper",
            notes="复合模凸凹模：外缘落料，内孔冲孔",
        )
        self._calc_weight(punch_die)
        self.components.append(punch_die)
        y += 55 + 5

        # 卸料板
        self._make_plate("stripper", "卸料板", L * 0.8, W * 0.8, 18, y, "Cr12", "HRC52-56", "upper")
        y += 18 + 3

        # 落料凹模
        self._make_plate("blanking_die", "落料凹模", L * 0.8, W * 0.8, die_thick, y,
                         die_mat, "HRC58-62", "lower",
                         holes=[{"type": "hole", "x": 0, "z": 0, "diameter": pd + 10 + 2 * t * 0.05, "through": True}])
        y += die_thick

        # 冲孔凸模（安装在下模）
        pierce_punch = Component3D(
            id="pierce_punch", name="冲孔凸模", comp_type="punch", shape="cylinder",
            diameter=pd * 0.4, height=45,
            position={"x": 0, "y": y - 22.5, "z": 0},
            material=punch_mat, hardness="HRC58-62",
            color=0xff8787, quantity=1, group="lower",
        )
        self._calc_weight(pierce_punch)
        self.components.append(pierce_punch)

        self._make_plate("lower_pad", "下垫板", L * 0.8, W * 0.8, pad_thick, y, "45#淬火", "HRC40-45", "lower")
        y += pad_thick
        self._make_plate("lower_base", "下模座", L, W, lower_base_thick, y, "HT300", "", "lower",
                         holes=self._guide_holes(L, W, gp_d, 4, "lower"))
        total_height = y + lower_base_thick

        self._add_guide_pillars(L, W, gp_d, 4, total_height, upper_base_thick)
        self._add_springs(L, W, 4, y - die_thick - 18 - 40)
        self._add_fasteners(L, W, upper_base_thick, lower_base_thick, total_height)

    # ------------------------------------------------------------------
    # 辅助构建方法
    # ------------------------------------------------------------------
    def _make_plate(self, comp_id: str, name: str, width: float, depth: float,
                    height: float, y: float, material: str, hardness: str,
                    group: str, holes: list | None = None,
                    features: list | None = None) -> Component3D:
        comp = Component3D(
            id=comp_id, name=name, comp_type="plate", shape="box",
            width=width, depth=depth, height=height,
            position={"x": 0, "y": y + height / 2, "z": 0},
            material=material, hardness=hardness,
            color=COMPONENT_COLORS.get(name, 0x888888),
            quantity=1, group=group,
            features=features or [],
        )
        if holes:
            comp.features.extend(holes)
        self._calc_weight(comp)
        self.components.append(comp)
        return comp

    def _guide_holes(self, L: float, W: float, d: float, count: int, side: str) -> list:
        positions = self._guide_positions(L, W, count)
        return [
            {"type": "hole", "x": p["x"], "z": p["z"], "diameter": d + 0.03, "through": True, "name": f"导柱孔{i}"}
            for i, p in enumerate(positions)
        ]

    def _guide_positions(self, L: float, W: float, count: int) -> list:
        margin = 30
        if count == 2:
            return [{"x": -L / 2 + margin, "z": 0}, {"x": L / 2 - margin, "z": 0}]
        if count == 3:
            return [
                {"x": -L / 2 + margin, "z": -W / 2 + margin},
                {"x": L / 2 - margin, "z": -W / 2 + margin},
                {"x": 0, "z": W / 2 - margin},
            ]
        # 默认 4 角
        return [
            {"x": -L / 2 + margin, "z": -W / 2 + margin},
            {"x": L / 2 - margin, "z": -W / 2 + margin},
            {"x": -L / 2 + margin, "z": W / 2 - margin},
            {"x": L / 2 - margin, "z": W / 2 - margin},
        ]

    def _spring_positions(self, L: float, W: float, count: int) -> list:
        margin = 50
        if count <= 2:
            return [{"x": -L / 4, "z": 0}, {"x": L / 4, "z": 0}][:count]
        if count == 3:
            return [{"x": -L / 4, "z": -W / 4}, {"x": L / 4, "z": -W / 4}, {"x": 0, "z": W / 4}]
        return [
            {"x": -L / 4, "z": -W / 4},
            {"x": L / 4, "z": -W / 4},
            {"x": -L / 4, "z": W / 4},
            {"x": L / 4, "z": W / 4},
        ][:count]

    def _add_guide_pillars(self, L: float, W: float, d: float, count: int,
                           total_height: float, upper_base_thick: float) -> None:
        gp_len = total_height * 0.7
        for i, pos in enumerate(self._guide_positions(L, W, count)):
            pillar = Component3D(
                id=f"guide_pillar_{i}", name="导柱", comp_type="guide", shape="cylinder",
                diameter=d, height=gp_len,
                position={"x": pos["x"], "y": total_height - gp_len / 2, "z": pos["z"]},
                material="GCr15", hardness="HRC58-62",
                color=COMPONENT_COLORS["导柱"], quantity=1, group="guide",
            )
            self._calc_weight(pillar)
            self.components.append(pillar)

            bush = Component3D(
                id=f"guide_bush_{i}", name="导套", comp_type="guide", shape="tube",
                diameter=d + 13, inner_diameter=d + 0.02, height=upper_base_thick + 10,
                position={"x": pos["x"], "y": upper_base_thick / 2, "z": pos["z"]},
                material="GCr15", hardness="HRC58-62",
                color=COMPONENT_COLORS["导套"], quantity=1, group="guide",
            )
            self._calc_weight(bush)
            self.components.append(bush)

    def _add_springs(self, L: float, W: float, count: int, y_center: float) -> None:
        for i, pos in enumerate(self._spring_positions(L, W, count)):
            spring = Component3D(
                id=f"spring_{i}", name="矩形弹簧", comp_type="elastic", shape="custom",
                diameter=25, height=80,
                position={"x": pos["x"], "y": y_center, "z": pos["z"]},
                material="60Si2Mn", hardness="HRC45-50",
                color=COMPONENT_COLORS["矩形弹簧"], quantity=1, group="elastic",
                notes="卸料弹簧",
            )
            self._calc_weight(spring)
            self.components.append(spring)

    def _add_gas_springs(self, L: float, W: float, count: int, y_center: float) -> None:
        for i, pos in enumerate(self._spring_positions(L, W, count)):
            spring = Component3D(
                id=f"gas_spring_{i}", name="氮气弹簧", comp_type="elastic", shape="cylinder",
                diameter=32, height=90,
                position={"x": pos["x"], "y": y_center, "z": pos["z"]},
                material="合金钢", hardness="HRC45-50",
                color=COMPONENT_COLORS["氮气弹簧"], quantity=1, group="elastic",
                notes="压边氮气弹簧，额定压力 5000N",
            )
            self._calc_weight(spring)
            self.components.append(spring)

    def _add_fasteners(self, L: float, W: float, upper_base_thick: float,
                       lower_base_thick: float, total_height: float) -> None:
        # 内六角螺钉（上模紧固）
        bolt_positions = [
            {"x": -L / 3, "z": -W / 3}, {"x": L / 3, "z": -W / 3},
            {"x": -L / 3, "z": W / 3}, {"x": L / 3, "z": W / 3},
        ]
        for i, pos in enumerate(bolt_positions):
            bolt = Component3D(
                id=f"bolt_upper_{i}", name="内六角螺钉", comp_type="fastener", shape="cylinder",
                diameter=8, height=40,
                position={"x": pos["x"], "y": upper_base_thick / 2, "z": pos["z"]},
                material="12.9级", hardness="HRC39-44",
                color=COMPONENT_COLORS["内六角螺钉"], quantity=1, group="fastener",
                notes="M8 内六角圆柱头螺钉",
            )
            self._calc_weight(bolt)
            self.components.append(bolt)

        # 圆柱销（定位）
        for i, pos in enumerate(bolt_positions[:2]):
            pin = Component3D(
                id=f"pin_{i}", name="圆柱销", comp_type="fastener", shape="cylinder",
                diameter=6, height=35,
                position={"x": pos["x"] + 15, "y": total_height / 2, "z": pos["z"]},
                material="45钢", hardness="HRC50-55",
                color=COMPONENT_COLORS["圆柱销"], quantity=1, group="fastener",
            )
            self._calc_weight(pin)
            self.components.append(pin)

    def _calc_weight(self, comp: Component3D) -> None:
        """计算组件重量（g）"""
        density = MATERIAL_DENSITY.get(comp.material, 7.85)
        volume_mm3 = 0.0
        if comp.shape == "box":
            volume_mm3 = comp.width * comp.depth * comp.height
        elif comp.shape == "cylinder":
            volume_mm3 = math.pi * (comp.diameter / 2) ** 2 * comp.height
        elif comp.shape == "tube":
            outer = math.pi * (comp.diameter / 2) ** 2 * comp.height
            inner = math.pi * (comp.inner_diameter / 2) ** 2 * comp.height
            volume_mm3 = outer - inner
        elif comp.shape == "custom":
            # 弹簧近似
            volume_mm3 = math.pi * (comp.diameter / 2) ** 2 * comp.height * 0.3
        # mm³ → cm³ (÷1000) × density(g/cm³)
        comp.weight = round(volume_mm3 / 1000 * density, 3)

    # ------------------------------------------------------------------
    # 装配输出
    # ------------------------------------------------------------------
    def _assemble(self) -> dict:
        """组装最终输出"""
        # 计算整体包围盒
        all_y = [c.position["y"] + c.height / 2 for c in self.components]
        all_y_low = [c.position["y"] - c.height / 2 for c in self.components]
        max_y = max(all_y) if all_y else 0
        min_y = min(all_y_low) if all_y_low else 0

        total_weight = sum(c.weight * c.quantity for c in self.components)

        # 按组分
        groups = {}
        for c in self.components:
            groups.setdefault(c.group, []).append(c.to_dict())

        # 统计
        stats = {
            "total_components": len(self.components),
            "total_weight_g": round(total_weight, 2),
            "total_height_mm": round(max_y - min_y, 2),
            "closing_height_mm": round(max_y - min_y, 2),
            "groups": {k: len(v) for k, v in groups.items()},
        }

        return {
            "success": True,
            "config": self.config,
            "components": [c.to_dict() for c in self.components],
            "groups": groups,
            "stats": stats,
            "bounding_box": {
                "width": float(self.config.get("die_length", 250)),
                "depth": float(self.config.get("die_width", 200)),
                "height": round(max_y - min_y, 2),
            },
            "message": f"已生成 {len(self.components)} 个组件，总重 {total_weight:.1f}g",
        }
