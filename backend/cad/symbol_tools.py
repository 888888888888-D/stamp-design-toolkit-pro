"""
端子模具标注符号工具 v2.0
提供直径符号、度数符号、公差标注、坐标标注、粗糙度符号、
基准符号、球形序号、箭头大小、研磨符号等标注功能。
"""

import math
from typing import Any, Optional, List, Dict, Tuple


class SymbolAnnotationTools:
    """标注符号工具集 - 基于ezdxf的标注操作"""

    # IT公差等级数值表（部分常用）
    IT_TOLERANCES = {
        6: {1: 0.006, 3: 0.008, 6: 0.009, 10: 0.009, 18: 0.011, 30: 0.013, 50: 0.016, 80: 0.019, 120: 0.022},
        7: {1: 0.010, 3: 0.012, 6: 0.015, 10: 0.015, 18: 0.018, 30: 0.021, 50: 0.025, 80: 0.030, 120: 0.035},
        8: {1: 0.014, 3: 0.018, 6: 0.022, 10: 0.022, 18: 0.027, 30: 0.033, 50: 0.039, 80: 0.046, 120: 0.054},
        9: {1: 0.025, 3: 0.030, 6: 0.036, 10: 0.036, 18: 0.043, 30: 0.052, 50: 0.062, 80: 0.074, 120: 0.087},
        10: {1: 0.040, 3: 0.048, 6: 0.058, 10: 0.058, 18: 0.070, 30: 0.084, 50: 0.100, 80: 0.120, 120: 0.140},
        11: {1: 0.060, 3: 0.075, 6: 0.090, 10: 0.090, 18: 0.110, 30: 0.130, 50: 0.160, 80: 0.190, 120: 0.220},
        12: {1: 0.100, 3: 0.120, 6: 0.150, 10: 0.150, 18: 0.180, 30: 0.210, 50: 0.250, 80: 0.300, 120: 0.350},
    }

    ROUGHNESS_VALUES = ["Ra 0.4", "Ra 0.8", "Ra 1.6", "Ra 3.2", "Ra 6.3", "Ra 12.5", "Ra 25"]

    def __init__(self):
        self._doc = None
        self._msp = None

    def bind_document(self, doc, msp):
        """绑定ezdxf文档和模型空间"""
        self._doc = doc
        self._msp = msp

    # ========================================================================
    # 直径/度数符号
    # ========================================================================

    def add_diameter_symbol(self, texts: list, prefix: str = "φ") -> int:
        """一键加直径符号 - 在文字前添加φ前缀

        Args:
            texts: 文字实体列表
            prefix: 前缀符号（默认φ）

        Returns:
            int: 修改数量
        """
        if not self._msp:
            return 0
        count = 0
        for text in texts:
            try:
                content = text.dxf.text.strip()
                if not content.startswith(prefix):
                    text.dxf.text = f"{prefix}{content}"
                    count += 1
            except Exception:
                pass
        return count

    def add_degree_symbol(self, texts: list) -> int:
        """一键加度数符号 - 在角度文字后添加°符号"""
        if not self._msp:
            return 0
        count = 0
        for text in texts:
            try:
                content = text.dxf.text.strip()
                if not content.endswith("°"):
                    text.dxf.text = f"{content}°"
                    count += 1
            except Exception:
                pass
        return count

    def add_diameter_prefix_all(self, layer: str = "DIMENSIONS") -> int:
        """批量给标注图层的所有文字添加直径符号"""
        if not self._msp:
            return 0
        count = 0
        for text in list(self._msp.query("TEXT")) + list(self._msp.query("MTEXT")):
            if text.dxf.layer != layer:
                continue
            try:
                content = text.dxf.text.strip()
                if content.replace(".", "").replace("-", "").isdigit() and not content.startswith("φ"):
                    text.dxf.text = f"φ{content}"
                    count += 1
            except Exception:
                pass
        return count

    # ========================================================================
    # 公差标注
    # ========================================================================

    def add_tolerance_annotation(self, position: Tuple[float, float],
                                  base_dim: float, it_grade: int = 7,
                                  is_hole: bool = True, layer: str = "TOLERANCE") -> dict:
        """一键标注尺寸公差

        Args:
            position: 标注位置
            base_dim: 基本尺寸
            it_grade: IT公差等级（6-12）
            is_hole: True=孔(H), False=轴(h)
            layer: 图层

        Returns:
            dict: 公差信息
        """
        if not self._msp:
            return {"success": False, "error": "未绑定文档"}

        # 查IT公差表
        if it_grade not in self.IT_TOLERANCES:
            it_grade = 7

        dim_ranges = self.IT_TOLERANCES[it_grade]
        tolerance = 0
        for max_dim, tol in sorted(dim_ranges.items()):
            if base_dim <= max_dim:
                tolerance = tol
                break
        if tolerance == 0:
            tolerance = list(dim_ranges.values())[-1]

        if is_hole:
            upper = tolerance
            lower = 0
            fit_code = f"H{it_grade}"
        else:
            upper = 0
            lower = -tolerance
            fit_code = f"h{it_grade}"

        # 绘制公差标注
        text_str = f"φ{base_dim:.1f}({upper:+.3f}/{lower:+.3f})"

        self._msp.add_text(text_str, dxfattribs={
            "height": 3.5,
            "insert": position,
            "layer": layer,
        })

        return {
            "success": True,
            "base_dim": base_dim,
            "it_grade": it_grade,
            "upper_tolerance": round(upper, 3),
            "lower_tolerance": round(lower, 3),
            "fit_code": fit_code,
            "text": text_str,
        }

    def add_tolerance_by_fit(self, position: Tuple[float, float],
                              base_dim: float, fit_type: str = "H7/h6",
                              layer: str = "TOLERANCE") -> dict:
        """按配合类型标注公差

        Args:
            position: 标注位置
            base_dim: 基本尺寸
            fit_type: 配合类型 (H7/h6, H7/g6, H8/f7等)
            layer: 图层

        Returns:
            dict: 公差信息
        """
        # 常用配合公差查询
        common_fits = {
            "H7/h6": (0.021, 0, 0, -0.013),
            "H7/g6": (0.021, 0, -0.007, -0.020),
            "H7/f7": (0.021, 0, -0.020, -0.041),
            "H8/f7": (0.033, 0, -0.020, -0.041),
            "H8/h7": (0.033, 0, 0, -0.015),
        }

        hole_upper, hole_lower, shaft_upper, shaft_lower = common_fits.get(
            fit_type, (0.021, 0, 0, -0.013)
        )

        if not self._msp:
            return {"success": False, "error": "未绑定文档"}

        x, y = position
        self._msp.add_text(
            f"孔 φ{base_dim:.1f}({hole_upper:+.3f}/{hole_lower:+.3f})",
            dxfattribs={"height": 3.5, "insert": (x, y), "layer": layer}
        )
        self._msp.add_text(
            f"轴 φ{base_dim:.1f}({shaft_upper:+.3f}/{shaft_lower:+.3f})",
            dxfattribs={"height": 3.5, "insert": (x, y - 6), "layer": layer}
        )
        self._msp.add_text(
            f"配合: {fit_type}",
            dxfattribs={"height": 3.5, "insert": (x, y - 12), "layer": layer}
        )

        return {
            "success": True,
            "base_dim": base_dim,
            "fit_type": fit_type,
            "hole_tolerance": (hole_upper, hole_lower),
            "shaft_tolerance": (shaft_upper, shaft_lower),
        }

    # ========================================================================
    # 外形尺寸速标
    # ========================================================================

    def quick_dimension_outline(self, entities: list = None,
                                 offset: float = 8.0,
                                 layer: str = "DIMENSIONS") -> dict:
        """外形尺寸速标 - 快速标注实体组的外形尺寸

        Args:
            entities: 实体列表（None=全部）
            offset: 标注偏移距离
            layer: 图层

        Returns:
            dict: 标注信息
        """
        if not self._msp:
            return {"success": False, "error": "未绑定文档"}

        if entities is None:
            entities = list(self._msp)

        min_x = float("inf")
        min_y = float("inf")
        max_x = float("-inf")
        max_y = float("-inf")

        for entity in entities:
            try:
                bbox = entity.get_bbox()
                if bbox and bbox.has_data:
                    min_x = min(min_x, bbox.extmin.x)
                    min_y = min(min_y, bbox.extmin.y)
                    max_x = max(max_x, bbox.extmax.x)
                    max_y = max(max_y, bbox.extmax.y)
            except Exception:
                continue

        if min_x == float("inf"):
            return {"success": False, "error": "无法计算外形"}

        width = max_x - min_x
        height = max_y - min_y

        # 水平标注
        self._msp.add_linear_dim(
            base=(min_x, min_y - offset),
            p1=(min_x, min_y - offset - 5),
            p2=(max_x, min_y - offset - 5),
            dxfattribs={"layer": layer}
        )
        # 垂直标注
        self._msp.add_linear_dim(
            base=(max_x + offset, min_y),
            p1=(max_x + offset + 5, min_y),
            p2=(max_x + offset + 5, max_y),
            dxfattribs={"layer": layer}
        )

        return {
            "success": True,
            "width": round(width, 2),
            "height": round(height, 2),
            "min_point": (round(min_x, 2), round(min_y, 2)),
            "max_point": (round(max_x, 2), round(max_y, 2)),
        }

    # ========================================================================
    # 坐标标注
    # ========================================================================

    def coordinate_dimension(self, points: List[Tuple[float, float]],
                              origin: Tuple[float, float] = (0, 0),
                              prefix: str = "",
                              layer: str = "DIMENSIONS") -> int:
        """连续坐标标注

        Args:
            points: 标注点列表 [(x1,y1), ...]
            origin: 坐标原点
            prefix: 前缀（如 "X", "Y"）
            layer: 图层

        Returns:
            int: 标注数量
        """
        if not self._msp:
            return 0

        count = 0
        for i, (px, py) in enumerate(points):
            # 坐标值
            coord_x = px - origin[0]
            coord_y = py - origin[1]

            # 绘制标注引导线
            self._msp.add_line(
                (px, py), (px, py - 8 - i * 4),
                dxfattribs={"layer": layer, "color": 8}
            )

            # 标注文字
            text = f"{prefix}X={coord_x:.2f}, Y={coord_y:.2f}" if prefix else \
                   f"X={coord_x:.2f}, Y={coord_y:.2f}"
            self._msp.add_text(text, dxfattribs={
                "height": 2.5,
                "insert": (px + 3, py - 10 - i * 4),
                "layer": layer,
            })
            count += 1

        return count

    def hole_coordinate_dimension(self, hole_entities: list = None,
                                   origin: Tuple[float, float] = None,
                                   layer: str = "DIMENSIONS") -> dict:
        """孔位坐标标注 - 自动标注所有孔位坐标

        Args:
            hole_entities: 孔实体列表（None=自动查找CIRCLE）
            origin: 坐标原点（None=自动计算左下角）
            layer: 图层

        Returns:
            dict: 标注结果
        """
        if not self._msp:
            return {"success": False, "error": "未绑定文档"}

        if hole_entities is None:
            hole_entities = list(self._msp.query("CIRCLE"))

        if origin is None:
            # 自动计算原点为所有孔的最小X,Y
            min_x = min((e.dxf.center.x for e in hole_entities), default=0)
            min_y = min((e.dxf.center.y for e in hole_entities), default=0)
            origin = (min_x - 5, min_y - 5)

        points = []
        for i, circle in enumerate(hole_entities):
            try:
                cx = circle.dxf.center.x
                cy = circle.dxf.center.y
                points.append((cx, cy))

                # 标注序号
                self._msp.add_text(str(i + 1), dxfattribs={
                    "height": 2.5,
                    "insert": (cx + 2, cy + 2),
                    "layer": "TEXT",
                })

                # 标注坐标
                coord_x = cx - origin[0]
                coord_y = cy - origin[1]
                self._msp.add_text(
                    f"({coord_x:.1f},{coord_y:.1f})",
                    dxfattribs={
                        "height": 2.0,
                        "insert": (cx + 2, cy - 3),
                        "layer": layer,
                        "color": 8,
                    }
                )
            except Exception:
                pass

        self.coordinate_dimension(points, origin, layer=layer)

        return {
            "success": True,
            "hole_count": len(points),
            "origin": origin,
            "coordinates": [(round(p[0], 2), round(p[1], 2)) for p in points],
        }

    # ========================================================================
    # 粗糙度符号
    # ========================================================================

    def insert_roughness_symbol(self, position: Tuple[float, float],
                                 roughness_value: str = "Ra 3.2",
                                 rotation: float = 0,
                                 layer: str = "DIMENSIONS") -> dict:
        """粗糙度符号一键插入

        Args:
            position: 插入位置
            roughness_value: 粗糙度值
            rotation: 旋转角度
            layer: 图层

        Returns:
            dict: 插入结果
        """
        if not self._msp:
            return {"success": False, "error": "未绑定文档"}

        x, y = position
        size = 5.0  # 符号大小

        # 绘制粗糙度符号（三角形+延长线）
        # 顶点
        p1 = (x, y + size * 1.4)
        p2 = (x + size * 0.7, y)
        p3 = (x - size * 0.7, y)
        p4 = (x + size * 0.7, y + size * 0.8)

        # 三角形
        self._msp.add_line(p1, p2, dxfattribs={"layer": layer})
        self._msp.add_line(p1, p3, dxfattribs={"layer": layer})
        # 延长线
        self._msp.add_line(p2, p4, dxfattribs={"layer": layer})

        # 粗糙度值文字
        text_pos = (x + size * 0.9, y + size * 0.9)
        self._msp.add_text(roughness_value, dxfattribs={
            "height": 2.5,
            "insert": text_pos,
            "layer": layer,
        })

        return {
            "success": True,
            "position": position,
            "roughness": roughness_value,
            "rotation": rotation,
        }

    def insert_roughness_batch(self, positions: List[Tuple[float, float]],
                                roughness_value: str = "Ra 3.2",
                                layer: str = "DIMENSIONS") -> int:
        """批量插入粗糙度符号"""
        count = 0
        for pos in positions:
            result = self.insert_roughness_symbol(pos, roughness_value, layer=layer)
            if result["success"]:
                count += 1
        return count

    # ========================================================================
    # 基准符号
    # ========================================================================

    def insert_datum_symbol(self, position: Tuple[float, float],
                             datum_letter: str = "A",
                             layer: str = "DIMENSIONS") -> dict:
        """基准符号一键插入

        Args:
            position: 插入位置
            datum_letter: 基准字母
            layer: 图层

        Returns:
            dict: 插入结果
        """
        if not self._msp:
            return {"success": False, "error": "未绑定文档"}

        x, y = position
        size = 4.0

        # 绘制基准符号 - 填充三角形 + 方框
        # 三角形顶点
        tri = [
            (x, y + size * 2),
            (x - size, y),
            (x + size, y),
        ]
        self._msp.add_lwpolyline(tri, close=True, dxfattribs={
            "layer": layer, "color": 1
        })

        # 方框（上方）
        box_w = size * 1.2
        box_h = size * 0.8
        box = [
            (x - box_w / 2, y + size * 2),
            (x + box_w / 2, y + size * 2),
            (x + box_w / 2, y + size * 2 + box_h),
            (x - box_w / 2, y + size * 2 + box_h),
        ]
        self._msp.add_lwpolyline(box, close=True, dxfattribs={
            "layer": layer
        })

        # 基准字母
        self._msp.add_text(datum_letter, dxfattribs={
            "height": size * 0.6,
            "insert": (x - size * 0.2, y + size * 2 + box_h * 0.15),
            "layer": layer,
        })

        return {
            "success": True,
            "position": position,
            "datum_letter": datum_letter,
        }

    # ========================================================================
    # 研磨符号
    # ========================================================================

    def insert_grinding_symbol(self, position: Tuple[float, float],
                                text: str = "研磨",
                                layer: str = "DIMENSIONS") -> dict:
        """研磨符号一键插入

        Args:
            position: 插入位置
            text: 文字标注
            layer: 图层

        Returns:
            dict: 插入结果
        """
        if not self._msp:
            return {"success": False, "error": "未绑定文档"}

        x, y = position
        size = 4.0

        # 研磨符号：等边三角形 + 文字
        vertices = [
            (x, y + size),
            (x - size * 0.6, y - size * 0.3),
            (x + size * 0.6, y - size * 0.3),
        ]
        self._msp.add_lwpolyline(vertices, close=True, dxfattribs={
            "layer": layer
        })

        self._msp.add_text(text, dxfattribs={
            "height": 2.5,
            "insert": (x + size * 1.0, y),
            "layer": layer,
        })

        return {"success": True, "position": position, "text": text}

    # ========================================================================
    # 球形零件序号标注
    # ========================================================================

    def insert_balloon_number(self, position: Tuple[float, float],
                               number: int, balloon_diameter: float = 8.0,
                               arrow_angle: float = 45,
                               layer: str = "DIMENSIONS") -> dict:
        """球形零件序号标注

        Args:
            position: 标注目标位置
            number: 序号
            balloon_diameter: 球直径
            arrow_angle: 箭头方向角度
            layer: 图层

        Returns:
            dict: 插入结果
        """
        if not self._msp:
            return {"success": False, "error": "未绑定文档"}

        x, y = position
        r = balloon_diameter / 2

        # 气泡位置（偏移到外侧）
        angle_rad = math.radians(arrow_angle)
        balloon_x = x + balloon_diameter * 2 * math.cos(angle_rad)
        balloon_y = y + balloon_diameter * 2 * math.sin(angle_rad)

        # 绘制箭头引线
        self._msp.add_line(
            (x, y), (balloon_x, balloon_y),
            dxfattribs={"layer": layer}
        )

        # 绘制气泡圆
        self._msp.add_circle(
            (balloon_x, balloon_y), r,
            dxfattribs={"layer": layer}
        )

        # 序号文字
        self._msp.add_text(str(number), dxfattribs={
            "height": r * 0.7,
            "insert": (balloon_x - r * 0.3, balloon_y - r * 0.3),
            "layer": layer,
        })

        return {
            "success": True,
            "position": position,
            "balloon_center": (round(balloon_x, 2), round(balloon_y, 2)),
            "number": number,
        }

    def batch_balloon_numbering(self, positions: List[Tuple[float, float]],
                                 start_number: int = 1,
                                 balloon_diameter: float = 8.0,
                                 layer: str = "DIMENSIONS") -> int:
        """批量球形序号标注 - 自动排序

        Args:
            positions: 标注位置列表
            start_number: 起始序号
            balloon_diameter: 球直径
            layer: 图层

        Returns:
            int: 标注数量
        """
        # 自动排序（从左到右，从上到下）
        sorted_positions = sorted(positions, key=lambda p: (-p[1], p[0]))

        count = 0
        for i, pos in enumerate(sorted_positions):
            result = self.insert_balloon_number(
                pos, start_number + i, balloon_diameter,
                arrow_angle=135 + (i % 4) * 25,  # 不同角度避免重叠
                layer=layer
            )
            if result["success"]:
                count += 1

        return count

    def renumber_balloons(self, new_numbers: List[int]) -> int:
        """重新编号球形序号"""
        if not self._msp:
            return 0
        count = 0
        texts = list(self._msp.query("TEXT"))
        # 查找气泡内的数字文字并重新编号
        for i, text in enumerate(texts):
            if i >= len(new_numbers):
                break
            try:
                content = text.dxf.text.strip()
                if content.isdigit():
                    text.dxf.text = str(new_numbers[i])
                    count += 1
            except Exception:
                pass
        return count

    # ========================================================================
    # 批量改箭头大小
    # ========================================================================

    def change_arrow_size(self, new_size: float = 3.0,
                          layer: str = "DIMENSIONS") -> int:
        """批量改箭头大小 - 修改所有标注的箭头大小

        Args:
            new_size: 新箭头大小（mm）
            layer: 限定图层

        Returns:
            int: 修改数量
        """
        if not self._msp:
            return 0

        count = 0
        for dim in list(self._msp.query("DIMENSION")):
            if layer and dim.dxf.layer != layer:
                continue
            try:
                # 修改箭头大小
                dim.dxf.dimasz = new_size
                # 也修改其他相关尺寸
                dim.dxf.dimtxt = new_size * 2.5  # 文字高度为箭头的2.5倍
                dim.dxf.dimexe = new_size * 0.5  # 延伸线超出
                dim.dxf.dimexo = new_size * 0.3  # 延伸线偏移
                count += 1
            except Exception:
                pass

        return count

    # ========================================================================
    # 焊接符号
    # ========================================================================

    def insert_weld_symbol(self, position: Tuple[float, float],
                            weld_type: str = "角焊",
                            weld_size: float = 3.0,
                            layer: str = "DIMENSIONS") -> dict:
        """焊接符号插入

        Args:
            position: 插入位置
            weld_type: 焊接类型（角焊/点焊/缝焊/V形焊）
            weld_size: 焊脚尺寸
            layer: 图层

        Returns:
            dict: 插入结果
        """
        if not self._msp:
            return {"success": False, "error": "未绑定文档"}

        x, y = position
        size = 5.0

        # 绘制参考线
        self._msp.add_line((x, y), (x + size * 3, y), dxfattribs={"layer": layer})
        # 虚线参考线
        self._msp.add_line((x, y - size * 0.5), (x + size * 3, y - size * 0.5),
                           dxfattribs={"layer": layer, "linetype": "DASHED"})

        # 焊接符号图形
        if weld_type == "角焊":
            # 三角形
            tri = [
                (x + size * 0.5, y + size * 0.8),
                (x + size * 0.5, y - size * 0.8),
                (x + size * 1.5, y),
            ]
            self._msp.add_lwpolyline(tri, close=True, dxfattribs={"layer": layer})
        elif weld_type == "点焊":
            self._msp.add_circle((x + size, y), size * 0.3, dxfattribs={"layer": layer})
        elif weld_type == "缝焊":
            for i in range(3):
                self._msp.add_circle(
                    (x + size * 0.5 + i * size * 0.8, y), size * 0.25,
                    dxfattribs={"layer": layer}
                )

        # 焊脚尺寸标注
        self._msp.add_text(f"{weld_size}", dxfattribs={
            "height": 2.5,
            "insert": (x + size * 2, y + size * 0.5),
            "layer": layer,
        })

        return {"success": True, "position": position, "weld_type": weld_type, "size": weld_size}

    # ========================================================================
    # 锥度符号
    # ========================================================================

    def insert_taper_symbol(self, position: Tuple[float, float],
                             taper_ratio: str = "1:10",
                             layer: str = "DIMENSIONS") -> dict:
        """锥度符号插入

        Args:
            position: 插入位置
            taper_ratio: 锥度比例
            layer: 图层
        """
        if not self._msp:
            return {"success": False, "error": "未绑定文档"}

        x, y = position
        size = 4.0

        # 绘制锥度符号 ▷
        vertices = [
            (x, y + size * 0.5),
            (x + size, y),
            (x, y - size * 0.5),
        ]
        self._msp.add_lwpolyline(vertices, dxfattribs={"layer": layer})

        # 锥度值
        self._msp.add_text(taper_ratio, dxfattribs={
            "height": 2.5,
            "insert": (x + size + 1, y + size * 0.4),
            "layer": layer,
        })

        return {"success": True, "position": position, "taper_ratio": taper_ratio}


# 单例
_symbol_tools = None


def get_symbol_tools() -> SymbolAnnotationTools:
    global _symbol_tools
    if _symbol_tools is None:
        _symbol_tools = SymbolAnnotationTools()
    return _symbol_tools