"""3D 几何分析工具

包围盒计算、干涉检查、质量属性分析、最小距离计算等。
不依赖第三方库，纯 Python 实现。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any


@dataclass
class BoundingBox:
    """轴对齐包围盒"""
    min_x: float = 0.0
    max_x: float = 0.0
    min_y: float = 0.0
    max_y: float = 0.0
    min_z: float = 0.0
    max_z: float = 0.0

    @property
    def width(self) -> float:
        return self.max_x - self.min_x

    @property
    def height(self) -> float:
        return self.max_y - self.min_y

    @property
    def depth(self) -> float:
        return self.max_z - self.min_z

    @property
    def center(self) -> dict:
        return {
            "x": (self.min_x + self.max_x) / 2,
            "y": (self.min_y + self.max_y) / 2,
            "z": (self.min_z + self.max_z) / 2,
        }

    @property
    def volume(self) -> float:
        return self.width * self.height * self.depth

    def intersects(self, other: "BoundingBox", tolerance: float = 0.0) -> bool:
        """判断两个包围盒是否相交"""
        return (
            self.min_x <= other.max_x + tolerance and
            self.max_x >= other.min_x - tolerance and
            self.min_y <= other.max_y + tolerance and
            self.max_y >= other.min_y - tolerance and
            self.min_z <= other.max_z + tolerance and
            self.max_z >= other.min_z - tolerance
        )

    def to_dict(self) -> dict:
        return {
            "min": {"x": self.min_x, "y": self.min_y, "z": self.min_z},
            "max": {"x": self.max_x, "y": self.max_y, "z": self.max_z},
            "size": {"width": self.width, "height": self.height, "depth": self.depth},
            "center": self.center,
            "volume": self.volume,
        }


class GeometryAnalyzer:
    """几何分析器"""

    def __init__(self, components: list[dict] | None = None):
        self.components = components or []

    # ------------------------------------------------------------------
    # 包围盒
    # ------------------------------------------------------------------
    def component_bbox(self, comp: dict) -> BoundingBox:
        """计算单个组件的包围盒"""
        pos = comp.get("position", {"x": 0, "y": 0, "z": 0})
        dims = comp.get("dimensions", {})
        shape = comp.get("shape", "box")

        if shape == "box":
            w = dims.get("width", dims.get("length", 0)) / 2
            h = dims.get("height", dims.get("thickness", 0)) / 2
            d = dims.get("depth", 0) / 2
            return BoundingBox(
                min_x=pos["x"] - w, max_x=pos["x"] + w,
                min_y=pos["y"] - h, max_y=pos["y"] + h,
                min_z=pos["z"] - d, max_z=pos["z"] + d,
            )
        elif shape in ("cylinder", "tube"):
            r = dims.get("diameter", 0) / 2
            h = dims.get("height", dims.get("length", 0)) / 2
            return BoundingBox(
                min_x=pos["x"] - r, max_x=pos["x"] + r,
                min_y=pos["y"] - h, max_y=pos["y"] + h,
                min_z=pos["z"] - r, max_z=pos["z"] + r,
            )
        elif shape == "custom":
            r = dims.get("diameter", 25) / 2
            h = dims.get("height", 80) / 2
            return BoundingBox(
                min_x=pos["x"] - r, max_x=pos["x"] + r,
                min_y=pos["y"] - h, max_y=pos["y"] + h,
                min_z=pos["z"] - r, max_z=pos["z"] + r,
            )
        return BoundingBox()

    def assembly_bbox(self) -> BoundingBox:
        """计算整个装配的包围盒"""
        if not self.components:
            return BoundingBox()
        bboxes = [self.component_bbox(c) for c in self.components]
        return BoundingBox(
            min_x=min(b.min_x for b in bboxes),
            max_x=max(b.max_x for b in bboxes),
            min_y=min(b.min_y for b in bboxes),
            max_y=max(b.max_y for b in bboxes),
            min_z=min(b.min_z for b in bboxes),
            max_z=max(b.max_z for b in bboxes),
        )

    # ------------------------------------------------------------------
    # 干涉检查
    # ------------------------------------------------------------------
    def check_interference(self, tolerance: float = 0.01) -> dict:
        """检查组件间干涉

        Args:
            tolerance: 允许的最小间隙 (mm)，小于此值视为干涉

        Returns:
            干涉检查报告
        """
        interferences = []
        warnings = []
        n = len(self.components)

        for i in range(n):
            for j in range(i + 1, n):
                c1 = self.components[i]
                c2 = self.components[j]
                b1 = self.component_bbox(c1)
                b2 = self.component_bbox(c2)

                # 跳过同组紧固件之间的检查
                if c1.get("group") == "fastener" and c2.get("group") == "fastener":
                    continue

                if b1.intersects(b2, tolerance):
                    # 计算重叠量
                    overlap_x = min(b1.max_x, b2.max_x) - max(b1.min_x, b2.min_x)
                    overlap_y = min(b1.max_y, b2.max_y) - max(b1.min_y, b2.min_y)
                    overlap_z = min(b1.max_z, b2.max_z) - max(b1.min_z, b2.min_z)
                    overlap_vol = max(0, overlap_x) * max(0, overlap_y) * max(0, overlap_z)

                    # 判断严重程度
                    if overlap_vol < 1:
                        severity = "minor"
                        suggestion = "轻微接触，建议检查配合公差"
                    elif overlap_vol < 50:
                        severity = "moderate"
                        suggestion = "存在干涉，需调整组件位置或尺寸"
                    else:
                        severity = "severe"
                        suggestion = "严重干涉，必须重新设计布局"

                    # 导柱与导套的配合是预期的，降级为提示
                    is_guide_pair = (
                        ("导柱" in c1.get("name", "") and "导套" in c2.get("name", "")) or
                        ("导套" in c1.get("name", "") and "导柱" in c2.get("name", ""))
                    )
                    # 凸模与卸料板的过孔是预期的
                    is_punch_stripper = (
                        ("凸模" in c1.get("name", "") and "卸料板" in c2.get("name", "")) or
                        ("卸料板" in c1.get("name", "") and "凸模" in c2.get("name", ""))
                    )

                    if is_guide_pair or is_punch_stripper:
                        warnings.append({
                            "part1": c1.get("name"),
                            "part2": c2.get("name"),
                            "type": "expected_fit",
                            "overlap_volume_mm3": round(overlap_vol, 3),
                            "note": "预期配合关系",
                        })
                    else:
                        interferences.append({
                            "part1": c1.get("name"),
                            "part1_id": c1.get("id"),
                            "part2": c2.get("name"),
                            "part2_id": c2.get("id"),
                            "type": "bounding_box_overlap",
                            "severity": severity,
                            "overlap_x": round(overlap_x, 3),
                            "overlap_y": round(overlap_y, 3),
                            "overlap_z": round(overlap_z, 3),
                            "overlap_volume_mm3": round(overlap_vol, 3),
                            "suggestion": suggestion,
                        })

        # 按严重程度排序
        severity_order = {"severe": 0, "moderate": 1, "minor": 2}
        interferences.sort(key=lambda x: severity_order.get(x["severity"], 3))

        passed = len(interferences) == 0
        return {
            "passed": passed,
            "total_checked": n * (n - 1) // 2,
            "interference_count": len(interferences),
            "warning_count": len(warnings),
            "interferences": interferences,
            "warnings": warnings,
            "summary": (
                f"检查通过，无干涉" if passed
                else f"发现 {len(interferences)} 处干涉（{sum(1 for i in interferences if i['severity']=='severe')} 处严重）"
            ),
        }

    # ------------------------------------------------------------------
    # 质量属性
    # ------------------------------------------------------------------
    def calculate_mass_properties(self) -> dict:
        """计算装配质量属性"""
        total_mass = 0.0
        total_volume = 0.0
        com_x = com_y = com_z = 0.0

        for comp in self.components:
            mass = comp.get("weight", 0) * comp.get("quantity", 1)
            pos = comp.get("position", {"x": 0, "y": 0, "z": 0})
            bbox = self.component_bbox(comp)
            vol = bbox.volume

            total_mass += mass
            total_volume += vol
            com_x += pos["x"] * mass
            com_y += pos["y"] * mass
            com_z += pos["z"] * mass

        if total_mass > 0:
            com_x /= total_mass
            com_y /= total_mass
            com_z /= total_mass

        # 分组统计
        group_mass = {}
        for comp in self.components:
            g = comp.get("group", "other")
            group_mass[g] = group_mass.get(g, 0) + comp.get("weight", 0) * comp.get("quantity", 1)

        return {
            "total_mass_g": round(total_mass, 2),
            "total_mass_kg": round(total_mass / 1000, 4),
            "total_volume_mm3": round(total_volume, 2),
            "center_of_mass": {"x": round(com_x, 3), "y": round(com_y, 3), "z": round(com_z, 3)},
            "group_mass_g": {k: round(v, 2) for k, v in group_mass.items()},
            "component_count": len(self.components),
        }

    # ------------------------------------------------------------------
    # 间隙分析
    # ------------------------------------------------------------------
    def analyze_clearances(self) -> dict:
        """分析关键配合间隙"""
        clearances = []

        # 找凸模和凹模
        punch = None
        die = None
        for comp in self.components:
            name = comp.get("name", "")
            if "凸模" in name and "凹模" not in name and "凸凹模" not in name:
                punch = comp
            if "凹模" in name and "凸凹模" not in name and "垫板" not in name:
                die = comp

        if punch and die:
            punch_d = punch.get("dimensions", {}).get("diameter", 0)
            # 找凹模孔
            die_hole = None
            for feat in die.get("features", []):
                if feat.get("type") == "hole":
                    die_hole = feat
                    break
            if die_hole and punch_d > 0:
                die_d = die_hole.get("diameter", 0)
                radial_clearance = (die_d - punch_d) / 2
                t = float(self.components[0].get("notes", "").split("厚度")[-1].split("mm")[0]) if "厚度" in self.components[0].get("notes", "") else 0.5
                # 合理间隙：5-10% 板厚（双面）
                reasonable_min = t * 0.05
                reasonable_max = t * 0.12
                status = "ok" if reasonable_min <= radial_clearance * 2 <= reasonable_max else "warning"
                clearances.append({
                    "pair": "凸模-凹模",
                    "punch_diameter": punch_d,
                    "die_hole_diameter": die_d,
                    "radial_clearance_per_side": round(radial_clearance, 4),
                    "total_clearance": round(die_d - punch_d, 4),
                    "recommended_range": f"{reasonable_min:.3f} ~ {reasonable_max:.3f}",
                    "status": status,
                })

        # 导柱导套间隙
        pillars = [c for c in self.components if "导柱" in c.get("name", "")]
        bushes = [c for c in self.components if "导套" in c.get("name", "")]
        if pillars and bushes:
            p_d = pillars[0].get("dimensions", {}).get("diameter", 0)
            b_id = bushes[0].get("dimensions", {}).get("inner_diameter", 0)
            if p_d > 0 and b_id > 0:
                clearance = (b_id - p_d) / 2
                clearances.append({
                    "pair": "导柱-导套",
                    "pillar_diameter": p_d,
                    "bush_inner_diameter": b_id,
                    "radial_clearance": round(clearance, 4),
                    "recommended_range": "0.005 ~ 0.015",
                    "status": "ok" if 0.005 <= clearance <= 0.02 else "warning",
                })

        return {
            "clearances": clearances,
            "count": len(clearances),
            "all_ok": all(c.get("status") == "ok" for c in clearances),
        }

    # ------------------------------------------------------------------
    # 完整分析报告
    # ------------------------------------------------------------------
    def full_analysis(self) -> dict:
        """生成完整几何分析报告"""
        bbox = self.assembly_bbox()
        interference = self.check_interference()
        mass = self.calculate_mass_properties()
        clearances = self.analyze_clearances()

        return {
            "bounding_box": bbox.to_dict(),
            "interference": interference,
            "mass_properties": mass,
            "clearances": clearances,
            "overall_status": "pass" if interference["passed"] and clearances["all_ok"] else "warning",
            "summary": (
                f"装配尺寸 {bbox.width:.1f}×{bbox.height:.1f}×{bbox.depth:.1f}mm，"
                f"总重 {mass['total_mass_g']:.1f}g，"
                + ("无干涉" if interference["passed"] else f"{interference['interference_count']}处干涉")
            ),
        }
