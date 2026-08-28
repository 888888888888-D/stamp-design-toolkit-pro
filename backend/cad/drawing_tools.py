"""
端子模具绘图编辑工具箱 v2.0
提供14+项绘图编辑功能：剖面线、线段连接、倒角、长槽孔、复制、
最大外形框等，全部基于ezdxf引擎，支持批量操作。
"""

import math
from typing import Any, Optional, List, Tuple


class DrawingEditTools:
    """绘图编辑工具集 - 基于ezdxf的DXF图形操作"""

    def __init__(self):
        self._doc = None
        self._msp = None

    def bind_document(self, doc, msp):
        """绑定ezdxf文档和模型空间"""
        self._doc = doc
        self._msp = msp

    # ========================================================================
    # 剖面线操作
    # ========================================================================

    def batch_fill_hatch(self, boundaries: list, pattern: str = "ANSI31",
                         scale: float = 1.0, rotation: float = 0,
                         layer: str = "HATCH") -> int:
        """批量填充剖面线

        Args:
            boundaries: 边界列表，每个元素为 [(x1,y1), (x2,y2), ...] 多段线顶点
            pattern: 填充图案名称
            scale: 填充比例
            rotation: 旋转角度(度)
            layer: 目标图层

        Returns:
            int: 成功填充数量
        """
        if not self._msp:
            return 0

        count = 0
        for boundary in boundaries:
            if len(boundary) < 3:
                continue
            try:
                hatch = self._msp.add_hatch(color=8)
                hatch.set_pattern_fill(pattern, scale=scale, rotation=rotation)
                hatch.paths.add_polyline_path(boundary, is_closed=True)
                hatch.dxf.layer = layer
                count += 1
            except Exception:
                pass
        return count

    def batch_delete_hatch(self, layer: str = "HATCH") -> int:
        """批量删除指定图层的剖面线"""
        if not self._msp:
            return 0
        count = 0
        for entity in list(self._msp.query("HATCH")):
            if entity.dxf.layer == layer:
                self._msp.delete_entity(entity)
                count += 1
        return count

    # ========================================================================
    # 线段操作
    # ========================================================================

    def connect_lines(self, lines: list, tolerance: float = 0.01) -> int:
        """线段一键连接 - 将首尾相接的线段合并为多段线

        Args:
            lines: 线段列表 [(start, end), ...]
            tolerance: 端点判断容差

        Returns:
            int: 合并后的多段线数量
        """
        if not self._msp or not lines:
            return 0

        # 构建端点图
        points = []
        for start, end in lines:
            points.append(start)
            points.append(end)

        # 找首尾相连的链
        def distance(p1, p2):
            return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)

        # 简化：直接按顺序连接
        vertices = [lines[0][0]]
        for start, end in lines:
            if distance(vertices[-1], start) < tolerance:
                vertices.append(end)
            elif distance(vertices[-1], end) < tolerance:
                vertices.append(start)
            else:
                vertices.append(start)
                vertices.append(end)

        if len(vertices) >= 2:
            self._msp.add_lwpolyline(vertices, dxfattribs={"layer": "PART_SHAPE"})
            return 1
        return 0

    def arc_complete_circle(self, center: Tuple[float, float], radius: float,
                            start_angle: float = 0, end_angle: float = 360,
                            layer: str = "PART_SHAPE"):
        """圆弧补圆 - 根据圆心和半径生成完整圆"""
        if not self._msp:
            return None
        return self._msp.add_circle(center, radius, dxfattribs={"layer": layer})

    def corner_cleanup(self, vertices: list, radius: float = 0.5,
                       layer: str = "PART_SHAPE") -> list:
        """清角处理 - 在尖角处添加过渡圆角

        Args:
            vertices: 多段线顶点列表
            radius: 圆角半径
            layer: 图层

        Returns:
            list: 处理后的顶点列表（含圆角弧段）
        """
        if len(vertices) < 3:
            return vertices

        result = []
        n = len(vertices)
        for i in range(n):
            prev = vertices[(i - 1) % n]
            curr = vertices[i]
            next_pt = vertices[(i + 1) % n]

            # 计算夹角
            v1 = (prev[0] - curr[0], prev[1] - curr[1])
            v2 = (next_pt[0] - curr[0], next_pt[1] - curr[1])
            len1 = math.sqrt(v1[0] ** 2 + v1[1] ** 2)
            len2 = math.sqrt(v2[0] ** 2 + v2[1] ** 2)

            if len1 == 0 or len2 == 0:
                result.append(curr)
                continue

            dot = (v1[0] * v2[0] + v1[1] * v2[1]) / (len1 * len2)
            dot = max(-1, min(1, dot))
            angle = math.acos(dot)

            # 只在小于175度的尖角添加圆角
            if angle < math.radians(175) and radius > 0:
                tan_half = math.tan(angle / 2)
                dist = radius / tan_half
                if dist < len1 and dist < len2:
                    # 计算圆角起点和终点
                    unit1 = (v1[0] / len1, v1[1] / len1)
                    unit2 = (v2[0] / len2, v2[1] / len2)
                    start_pt = (curr[0] + unit1[0] * dist, curr[1] + unit1[1] * dist)
                    end_pt = (curr[0] + unit2[0] * dist, curr[1] + unit2[1] * dist)
                    result.append(start_pt)
                    result.append(("arc", curr, radius, start_pt, end_pt))
                    continue

            result.append(curr)

        return result

    def merge_cutting_edges(self, edges: list, gap: float = 0.1,
                            layer: str = "CUTTING_EDGE") -> list:
        """刀口合并 - 将相邻刀口合并为连续刃口线

        Args:
            edges: 刀口线段列表 [(start, end), ...]
            gap: 合并间隙容差
            layer: 图层

        Returns:
            list: 合并后的轮廓
        """
        if not edges:
            return []

        def dist(p1, p2):
            return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)

        # 贪心合并
        merged = list(edges[0])
        used = {0}

        while len(used) < len(edges):
            found = False
            for i, (start, end) in enumerate(edges):
                if i in used:
                    continue
                if dist(merged[-1], start) < gap:
                    merged.append(end)
                    used.add(i)
                    found = True
                    break
                elif dist(merged[-1], end) < gap:
                    merged.append(start)
                    used.add(i)
                    found = True
                    break
                elif dist(merged[0], end) < gap:
                    merged.insert(0, start)
                    used.add(i)
                    found = True
                    break
                elif dist(merged[0], start) < gap:
                    merged.insert(0, end)
                    used.add(i)
                    found = True
                    break
            if not found:
                break

        return merged

    # ========================================================================
    # 倒角与孔操作
    # ========================================================================

    CHAMFER_SIZES = {
        "C1": 1.0, "C2": 2.0, "C3": 3.0, "C4": 4.0, "C5": 5.0,
        "C6": 6.0, "C7": 7.0, "C8": 8.0, "C9": 9.0, "C10": 10.0,
    }

    def add_chamfer(self, vertices: list, chamfer_size: float = 1.0,
                    layer: str = "PART_SHAPE") -> list:
        """一键倒角（C1-C10）- 在尖角处添加倒角

        Args:
            vertices: 多边形顶点
            chamfer_size: 倒角尺寸
            layer: 图层

        Returns:
            list: 倒角后的顶点列表
        """
        if len(vertices) < 3:
            return vertices

        result = []
        n = len(vertices)
        for i in range(n):
            prev = vertices[(i - 1) % n]
            curr = vertices[i]
            next_pt = vertices[(i + 1) % n]

            v1 = (prev[0] - curr[0], prev[1] - curr[1])
            v2 = (next_pt[0] - curr[0], next_pt[1] - curr[1])
            len1 = math.sqrt(v1[0] ** 2 + v1[1] ** 2)
            len2 = math.sqrt(v2[0] ** 2 + v2[1] ** 2)

            if len1 == 0 or len2 == 0:
                result.append(curr)
                continue

            if chamfer_size < len1 and chamfer_size < len2:
                unit1 = (v1[0] / len1, v1[1] / len1)
                unit2 = (v2[0] / len2, v2[1] / len2)
                p1 = (curr[0] + unit1[0] * chamfer_size, curr[1] + unit1[1] * chamfer_size)
                p2 = (curr[0] + unit2[0] * chamfer_size, curr[1] + unit2[1] * chamfer_size)
                result.append(p1)
                result.append(p2)
            else:
                result.append(curr)

        return result

    def generate_slot_hole_dxf(self, length: float, width: float,
                               center: Tuple[float, float] = (0, 0),
                               angle: float = 0, layer: str = "PUNCH_HOLE"):
        """长槽孔参数化生成（DXF实体）"""
        if not self._msp:
            return None

        r = width / 2
        angle_rad = math.radians(angle)
        cos_a, sin_a = math.cos(angle_rad), math.sin(angle_rad)

        def rotate(x, y):
            rx = x * cos_a - y * sin_a + center[0]
            ry = x * sin_a + y * cos_a + center[1]
            return (rx, ry)

        # 绘制两侧半圆 + 直线
        left_center = rotate(0, 0)
        right_center = rotate(length, 0)

        self._msp.add_arc(left_center, r, 90, 270, dxfattribs={"layer": layer})
        self._msp.add_arc(right_center, r, 270, 90, dxfattribs={"layer": layer})
        self._msp.add_line(rotate(0, -r), rotate(length, -r), dxfattribs={"layer": layer})
        self._msp.add_line(rotate(0, r), rotate(length, r), dxfattribs={"layer": layer})

        return {
            "left_center": left_center,
            "right_center": right_center,
            "length": length,
            "width": width,
            "angle": angle,
        }

    def batch_change_hole_diameter(self, holes: list, new_diameter: float,
                                   layer: str = "PUNCH_HOLE") -> int:
        """批量改孔径 - 修改指定图层的圆直径

        Args:
            holes: 孔列表 [(center_x, center_y), ...] 或 None 表示全部
            new_diameter: 新直径
            layer: 目标图层

        Returns:
            int: 修改数量
        """
        if not self._msp:
            return 0

        count = 0
        new_radius = new_diameter / 2

        for entity in list(self._msp.query("CIRCLE")):
            if entity.dxf.layer == layer:
                if holes is None:
                    entity.dxf.radius = new_radius
                    count += 1
                else:
                    center = (entity.dxf.center.x, entity.dxf.center.y)
                    for hx, hy in holes:
                        if abs(center[0] - hx) < 0.01 and abs(center[1] - hy) < 0.01:
                            entity.dxf.radius = new_radius
                            count += 1
                            break

        return count

    # ========================================================================
    # 样条与折断线
    # ========================================================================

    def spline_to_polyline(self, spline_points: list, segments: int = 20,
                           layer: str = "PART_SHAPE") -> list:
        """样条转多段线 - 将控制点转为多段线顶点

        Args:
            spline_points: 样条控制点
            segments: 分段数
            layer: 图层

        Returns:
            list: 多段线顶点
        """
        if len(spline_points) < 2:
            return spline_points

        # Catmull-Rom样条插值
        def catmull_rom(p0, p1, p2, p3, t):
            t2 = t * t
            t3 = t2 * t
            x = 0.5 * ((2 * p1[0]) +
                       (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) +
                       (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            return (x, y)

        n = len(spline_points)
        vertices = []

        for i in range(n - 1):
            p0 = spline_points[max(0, i - 1)]
            p1 = spline_points[i]
            p2 = spline_points[min(n - 1, i + 1)]
            p3 = spline_points[min(n - 1, i + 2)]

            for j in range(segments):
                t = j / segments
                vertices.append(catmull_rom(p0, p1, p2, p3, t))

        vertices.append(spline_points[-1])

        if self._msp and len(vertices) >= 2:
            self._msp.add_lwpolyline(vertices, dxfattribs={"layer": layer})

        return vertices

    def insert_break_line(self, start: Tuple[float, float], end: Tuple[float, float],
                          zigzag_amplitude: float = 2.0, zigzag_periods: int = 3,
                          layer: str = "PART_SHAPE"):
        """折断线插入 - 在两点之间插入Z字形折断线

        Args:
            start: 起点
            end: 终点
            zigzag_amplitude: 锯齿振幅
            zigzag_periods: 锯齿周期数
            layer: 图层
        """
        if not self._msp:
            return None

        dx = end[0] - start[0]
        dy = end[1] - start[1]
        length = math.sqrt(dx * dx + dy * dy)

        if length < 0.001:
            return None

        # 单位方向向量
        ux, uy = dx / length, dy / length
        # 法向量
        nx, ny = -uy, ux

        # 锯齿段占总长的30%
        zigzag_length = length * 0.3
        straight_before = length * 0.35
        straight_after = length * 0.35

        vertices = [start]
        current = start

        # 前半段直线
        current = (start[0] + ux * straight_before, start[1] + uy * straight_before)
        vertices.append(current)

        # 锯齿段
        for i in range(zigzag_periods * 2 + 1):
            t = i / (zigzag_periods * 2)
            pos = (current[0] + ux * zigzag_length * t,
                   current[1] + uy * zigzag_length * t)
            if i % 2 == 1:
                pos = (pos[0] + nx * zigzag_amplitude,
                       pos[1] + ny * zigzag_amplitude)
            else:
                pos = (pos[0] - nx * zigzag_amplitude,
                       pos[1] - ny * zigzag_amplitude)
            vertices.append(pos)

        # 后半段直线
        vertices.append(end)

        self._msp.add_lwpolyline(vertices, dxfattribs={"layer": layer})
        return vertices

    # ========================================================================
    # 复制操作
    # ========================================================================

    def directional_copy(self, targets: list, direction: Tuple[float, float],
                         distance: float, count: int = 1,
                         layer: str = None) -> int:
        """定向复制 - 沿指定方向等距复制实体

        Args:
            targets: 目标实体列表
            direction: 方向向量 (dx, dy)
            distance: 间距
            count: 复制份数
            layer: 目标图层（None=保持原图层）

        Returns:
            int: 复制数量
        """
        if not self._msp or not targets:
            return 0

        dx, dy = direction
        length = math.sqrt(dx * dx + dy * dy)
        if length < 0.001:
            return 0
        ux, uy = dx / length, dy / length

        copied = 0
        for target in targets:
            for i in range(1, count + 1):
                offset_x = ux * distance * i
                offset_y = uy * distance * i
                try:
                    # ezdxf使用copy后translate
                    new_entity = target.copy()
                    new_entity.translate(offset_x, offset_y, 0)
                    if layer:
                        new_entity.dxf.layer = layer
                    copied += 1
                except Exception:
                    pass

        return copied

    def circular_copy(self, targets: list, center: Tuple[float, float],
                      count: int, total_angle: float = 360,
                      layer: str = None) -> int:
        """环形复制 - 绕中心点旋转复制实体

        Args:
            targets: 目标实体列表
            center: 旋转中心
            count: 复制份数
            total_angle: 总角度（默认360度均布）
            layer: 目标图层

        Returns:
            int: 复制数量
        """
        if not self._msp or not targets or count <= 0:
            return 0

        angle_step = total_angle / count
        cx, cy = center

        copied = 0
        for target in targets:
            for i in range(1, count + 1):
                angle_rad = math.radians(angle_step * i)
                cos_a, sin_a = math.cos(angle_rad), math.sin(angle_rad)
                try:
                    new_entity = target.copy()
                    # 平移→旋转→平移回
                    new_entity.translate(-cx, -cy, 0)
                    # 旋转（绕原点）
                    points = []
                    if new_entity.dxftype() == "LWPOLYLINE":
                        pts = new_entity.get_points()
                        new_pts = []
                        for x, y, *rest in pts:
                            rx = x * cos_a - y * sin_a
                            ry = x * sin_a + y * cos_a
                            new_pts.append((rx, ry, *rest))
                        new_entity.set_points(new_pts)
                    elif new_entity.dxftype() == "CIRCLE":
                        c = new_entity.dxf.center
                        new_entity.dxf.center = (
                            c.x * cos_a - c.y * sin_a,
                            c.x * sin_a + c.y * cos_a,
                            c.z
                        )
                    elif new_entity.dxftype() == "LINE":
                        s = new_entity.dxf.start
                        e = new_entity.dxf.end
                        new_entity.dxf.start = (
                            s.x * cos_a - s.y * sin_a,
                            s.x * sin_a + s.y * cos_a,
                            s.z
                        )
                        new_entity.dxf.end = (
                            e.x * cos_a - e.y * sin_a,
                            e.x * sin_a + e.y * cos_a,
                            e.z
                        )
                    new_entity.translate(cx, cy, 0)
                    if layer:
                        new_entity.dxf.layer = layer
                    copied += 1
                except Exception:
                    pass

        return copied

    # ========================================================================
    # 外形框
    # ========================================================================

    def generate_bounding_box(self, entities: list = None,
                              margin: float = 5.0,
                              layer: str = "REFERENCE") -> Optional[dict]:
        """自动生成最大外形框

        Args:
            entities: 实体列表（None=所有实体）
            margin: 边距
            layer: 图层

        Returns:
            dict: 外形框信息 (min_x, min_y, max_x, max_y, width, height)
        """
        if not self._msp:
            return None

        min_x = float("inf")
        min_y = float("inf")
        max_x = float("-inf")
        max_y = float("-inf")

        if entities is None:
            entities = list(self._msp)

        for entity in entities:
            try:
                bbox = entity.get_bbox()
                if bbox and bbox.has_data:
                    exts = bbox.extents
                    min_x = min(min_x, exts[0].x)
                    min_y = min(min_y, exts[0].y)
                    max_x = max(max_x, exts[1].x)
                    max_y = max(max_y, exts[1].y)
            except Exception:
                continue

        if min_x == float("inf"):
            return None

        min_x -= margin
        min_y -= margin
        max_x += margin
        max_y += margin

        # 绘制外形框
        vertices = [
            (min_x, min_y), (max_x, min_y),
            (max_x, max_y), (min_x, max_y),
        ]
        self._msp.add_lwpolyline(vertices, close=True,
                                 dxfattribs={"layer": layer})

        return {
            "min_x": round(min_x, 2),
            "min_y": round(min_y, 2),
            "max_x": round(max_x, 2),
            "max_y": round(max_y, 2),
            "width": round(max_x - min_x, 2),
            "height": round(max_y - min_y, 2),
        }

    # ========================================================================
    # 综合操作
    # ========================================================================

    def get_entity_count_by_layer(self) -> dict:
        """统计各图层实体数量"""
        if not self._msp:
            return {}
        counts = {}
        for entity in self._msp:
            layer = entity.dxf.layer
            counts[layer] = counts.get(layer, 0) + 1
        return counts

    def get_entity_count_by_type(self) -> dict:
        """统计各类型实体数量"""
        if not self._msp:
            return {}
        counts = {}
        for entity in self._msp:
            etype = entity.dxftype()
            counts[etype] = counts.get(etype, 0) + 1
        return counts


# 单例
_drawing_tools = None


def get_drawing_tools() -> DrawingEditTools:
    global _drawing_tools
    if _drawing_tools is None:
        _drawing_tools = DrawingEditTools()
    return _drawing_tools