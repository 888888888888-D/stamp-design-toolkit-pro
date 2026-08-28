"""
端子CAD自动化绘图模块 v3.0 - 专业级工程图纸生成引擎
基于ezdxf，生成符合工程制图标准的端子模具图纸：
- 标准A3/A4图框带完整标题栏
- 专业尺寸标注线（含延伸线、箭头、公差）
- 料带排样图、模具装配图、零件图、端子图
- 剖面线、技术要求、BOM表、图纸审核
"""

import math
import os
from datetime import datetime
from typing import Any, Optional, List, Dict, Tuple

import ezdxf
from ezdxf.enums import TextEntityAlignment


# ==============================================================================
# 图纸尺寸常量
# ==============================================================================
PAPER_SIZES = {
    "A4": (297, 210),
    "A3": (420, 297),
    "A2": (594, 420),
}

# 图框边距
FRAME_MARGIN = {"A4": (25, 5, 5, 5), "A3": (25, 5, 5, 5), "A2": (25, 10, 10, 10)}


class TerminalCADDrawer:
    """端子CAD绘图引擎 v3.0（基于ezdxf）—— 专业级工程图纸"""

    def __init__(self):
        self._doc = None
        self._msp = None
        self._current_file = None
        self._paper_size = "A3"
        self._frame_origin = (0, 0)  # 图框内左下角
        self._frame_width = 0
        self._frame_height = 0
        self._drawing_origin = (0, 0)  # 绘图区域基准点

        # 图层定义
        self._layers = {
            "FRAME":       {"color": 7, "linetype": "CONTINUOUS", "desc": "图框"},
            "TITLE_BLOCK": {"color": 7, "linetype": "CONTINUOUS", "desc": "标题栏"},
            "STRIP_OUTLINE": {"color": 7, "linetype": "CONTINUOUS", "desc": "料带外轮廓"},
            "STATION_LINE":  {"color": 2, "linetype": "CENTER", "desc": "工位线"},
            "PART_SHAPE":    {"color": 1, "linetype": "CONTINUOUS", "desc": "零件轮廓"},
            "PUNCH_OUTLINE": {"color": 1, "linetype": "CONTINUOUS", "desc": "冲裁轮廓"},
            "PUNCH_HOLE":    {"color": 2, "linetype": "CONTINUOUS", "desc": "冲孔"},
            "CARRIER":       {"color": 3, "linetype": "CONTINUOUS", "desc": "载体"},
            "PILOT_HOLE":    {"color": 4, "linetype": "CONTINUOUS", "desc": "导正孔"},
            "SCRAP":         {"color": 8, "linetype": "DASHED", "desc": "废料"},
            "DIMENSIONS":    {"color": 6, "linetype": "CONTINUOUS", "desc": "尺寸标注"},
            "TEXT":          {"color": 7, "linetype": "CONTINUOUS", "desc": "文字"},
            "CENTER_LINE":   {"color": 2, "linetype": "CENTER", "desc": "中心线"},
            "SECTION_LINE":  {"color": 9, "linetype": "DASHED", "desc": "剖面线"},
            "HATCH":         {"color": 8, "linetype": "CONTINUOUS", "desc": "剖面填充"},
            "HIDDEN":        {"color": 8, "linetype": "DASHED", "desc": "隐藏线"},
            "BEND_LINE":     {"color": 1, "linetype": "DASHED", "desc": "折弯线"},
            "TOLERANCE":     {"color": 6, "linetype": "CONTINUOUS", "desc": "公差"},
            "REFERENCE":     {"color": 7, "linetype": "CENTER", "desc": "参考基准"},
            "PLATE_OUTLINE": {"color": 7, "linetype": "CONTINUOUS", "desc": "模板边框"},
            "SCREW_HOLE":    {"color": 4, "linetype": "CONTINUOUS", "desc": "螺丝孔"},
            "DOWEL_HOLE":    {"color": 4, "linetype": "CONTINUOUS", "desc": "销钉孔"},
            "GUIDE_HOLE":    {"color": 5, "linetype": "CONTINUOUS", "desc": "导柱孔"},
            "SPRING_HOLE":   {"color": 3, "linetype": "CONTINUOUS", "desc": "弹簧孔"},
            "FEED_DIRECTION": {"color": 2, "linetype": "CENTER", "desc": "送料方向"},
            "MARKING":       {"color": 7, "linetype": "CONTINUOUS", "desc": "刻字"},
            "BARB":          {"color": 1, "linetype": "CONTINUOUS", "desc": "倒刺"},
            "WELD_LINE":     {"color": 1, "linetype": "CONTINUOUS", "desc": "焊接"},
            "CUTTING_EDGE":  {"color": 4, "linetype": "CONTINUOUS", "desc": "刃口"},
        }

    # ========================================================================
    # 图纸初始化
    # ========================================================================
    def create_drawing(self, filename: str = None, template: str = "A3") -> Any:
        """创建新图纸，含标准图框和标题栏"""
        self._doc = ezdxf.new(dxfversion='R2010')
        self._msp = self._doc.modelspace()
        self._current_file = filename
        self._paper_size = template if template in PAPER_SIZES else "A3"

        self._setup_layers()
        self._setup_styles()
        self._add_drawing_frame()
        self._add_title_block()

        return self._doc

    def _setup_layers(self) -> None:
        for name, props in self._layers.items():
            if name not in self._doc.layers:
                self._doc.layers.new(name=name, dxfattribs={
                    'color': props['color'],
                    'linetype': props['linetype'],
                })

    def _setup_styles(self) -> None:
        """加载标准字体和标注样式"""
        # 字体样式
        for style_name, font_name in [("STANDARD", "仿宋"), ("DIM", "仿宋"), ("TITLE", "黑体")]:
            if style_name not in self._doc.styles:
                try:
                    self._doc.styles.new(style_name, dxfattribs={"font": font_name, "width": 0.7})
                except Exception:
                    pass

        # 标注样式
        if "STANDARD" not in self._doc.dimstyles:
            try:
                ds = self._doc.dimstyles.new("STANDARD")
                ds.dxf.dimtxt = 3.5
                ds.dxf.dimasz = 3.0
                ds.dxf.dimexo = 1.0
                ds.dxf.dimexe = 2.0
                ds.dxf.dimdli = 8.0
                ds.dxf.dimtad = 1
                ds.dxf.dimdec = 2
                ds.dxf.dimdsep = ord('.')
                ds.dxf.dimzin = 4
            except Exception:
                pass

    def _add_drawing_frame(self) -> None:
        """绘制标准图框"""
        pw, ph = PAPER_SIZES[self._paper_size]
        ml, mr, mt, mb = FRAME_MARGIN.get(self._paper_size, (25, 5, 5, 5))

        # 外框(纸张边界)
        outer = [(0, 0), (pw, 0), (pw, ph), (0, ph)]
        self._msp.add_lwpolyline(outer, close=True, dxfattribs={"layer": "FRAME", "lineweight": 18})

        # 内框(绘图区域)
        fx, fy = ml, mb
        fw = pw - ml - mr
        fh = ph - mt - mb
        inner = [(fx, fy), (fx + fw, fy), (fx + fw, fy + fh), (fx, fy + fh)]
        self._msp.add_lwpolyline(inner, close=True, dxfattribs={"layer": "FRAME", "lineweight": 35})

        self._frame_origin = (fx, fy)
        self._frame_width = fw
        self._frame_height = fh
        self._drawing_origin = (fx + 10, fy + 10)

    def _add_title_block(self) -> None:
        """绘制标题栏（右下角）"""
        fx, fy = self._frame_origin
        fw = self._frame_width
        tb_w = 140
        tb_h = 40
        tx = fx + fw - tb_w
        ty = fy

        # 标题栏外框
        tb = [(tx, ty), (tx + tb_w, ty), (tx + tb_w, ty + tb_h), (tx, ty + tb_h)]
        self._msp.add_lwpolyline(tb, close=True, dxfattribs={"layer": "TITLE_BLOCK"})

        # 水平分隔线
        for i in range(1, 4):
            y = ty + tb_h * i / 4
            self._msp.add_line((tx, y), (tx + tb_w, y), dxfattribs={"layer": "TITLE_BLOCK"})

        # 垂直分隔线
        for x_pos in [tx + tb_w * 0.5, tx + tb_w * 0.7]:
            self._msp.add_line((x_pos, ty), (x_pos, ty + tb_h), dxfattribs={"layer": "TITLE_BLOCK"})

        # 标题栏文字
        texts = [
            ("图纸名称", tx + 2, ty + tb_h * 0.875, 3.5),
            ("端子精密冲压模具图纸", tx + tb_w * 0.5 + 2, ty + tb_h * 0.875, 4.0),
            ("比例", tx + 2, ty + tb_h * 0.625, 3.0),
            ("1:1", tx + tb_w * 0.5 + 2, ty + tb_h * 0.625, 3.0),
            ("材质", tx + 2, ty + tb_h * 0.375, 3.0),
            ("SKD11", tx + tb_w * 0.5 + 2, ty + tb_h * 0.375, 3.0),
            ("版本", tx + 2, ty + tb_h * 0.125, 3.0),
            ("V1.0", tx + tb_w * 0.5 + 2, ty + tb_h * 0.125, 3.0),
            ("设计", tx + tb_w * 0.7 + 2, ty + tb_h * 0.75, 2.5),
            ("审核", tx + tb_w * 0.7 + 2, ty + tb_h * 0.5, 2.5),
            ("日期", tx + tb_w * 0.7 + 2, ty + tb_h * 0.25, 2.5),
            (datetime.now().strftime("%Y-%m-%d"), tx + tb_w * 0.7 + 15, ty + tb_h * 0.25, 2.5),
        ]
        for text, x, y, h in texts:
            self._msp.add_text(text, dxfattribs={
                "height": h, "insert": (x, y), "layer": "TITLE_BLOCK", "style": "STANDARD"
            })

    # ========================================================================
    # 辅助绘图方法
    # ========================================================================
    def bind_existing(self, doc, msp) -> None:
        """绑定到已有文档，不创建新文档"""
        self._doc = doc
        self._msp = msp
        # 更新绘制原点
        self._drawing_origin = (30, 30)

    def _ensure_msp(self):
        if self._msp is None:
            self.create_drawing()

    def _add_text(self, text: str, position: Tuple[float, float], height: float = 3.5,
                  layer: str = "TEXT", rotation: float = 0, alignment: str = None,
                  color: int = None) -> Any:
        kwargs = {"height": height, "insert": position, "layer": layer, "rotation": rotation}
        if color is not None:
            kwargs["color"] = color
        try:
            t = self._msp.add_text(text, dxfattribs=kwargs)
            if alignment:
                t.dxf.halign = getattr(TextEntityAlignment, alignment.upper(), TextEntityAlignment.LEFT)
            return t
        except Exception:
            return None

    def _add_line(self, start: Tuple[float, float], end: Tuple[float, float],
                  layer: str = "PART_SHAPE", color: int = None) -> Any:
        kwargs = {"layer": layer}
        if color is not None:
            kwargs["color"] = color
        return self._msp.add_line(start, end, dxfattribs=kwargs)

    def _add_rect(self, x: float, y: float, w: float, h: float, layer: str = "PART_SHAPE") -> list:
        pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        return [self._add_line(pts[i], pts[(i + 1) % 4], layer) for i in range(4)]

    def _add_center_line(self, cx: float, cy: float, half_len: float, layer: str = "CENTER_LINE",
                         direction: str = "cross") -> None:
        if direction in ("cross", "horizontal"):
            self._add_line((cx - half_len, cy), (cx + half_len, cy), layer)
        if direction in ("cross", "vertical"):
            self._add_line((cx, cy - half_len), (cx, cy + half_len), layer)

    def _add_circle(self, center: Tuple[float, float], radius: float, layer: str = "PART_SHAPE") -> Any:
        return self._msp.add_circle(center, radius, dxfattribs={"layer": layer})

    def _add_arrow(self, tip: Tuple[float, float], direction: float, size: float = 4.0,
                   layer: str = "DIMENSIONS") -> None:
        """绘制箭头"""
        angle_rad = math.radians(direction)
        left = (tip[0] - size * 0.8 * math.cos(angle_rad - 0.4),
                tip[1] - size * 0.8 * math.sin(angle_rad - 0.4))
        right = (tip[0] - size * 0.8 * math.cos(angle_rad + 0.4),
                 tip[1] - size * 0.8 * math.sin(angle_rad + 0.4))
        self._add_line(tip, left, layer)
        self._add_line(tip, right, layer)

    def _add_dimension_linear(self, p1: Tuple[float, float], p2: Tuple[float, float],
                               offset: float = 12.0, text: str = None,
                               layer: str = "DIMENSIONS") -> None:
        """绘制线性尺寸标注（含延伸线、尺寸线、箭头）"""
        x1, y1 = p1
        x2, y2 = p2

        if abs(y2 - y1) < 0.01:
            # 水平标注
            y_dim = y1 - offset
            self._add_line((x1, y1), (x1, y_dim - 3), layer)
            self._add_line((x2, y2), (x2, y_dim - 3), layer)
            self._add_line((x1, y_dim), (x2, y_dim), layer)
            self._add_arrow((x1, y_dim), 0, layer=layer)
            self._add_arrow((x2, y_dim), 180, layer=layer)
            mid_x = (x1 + x2) / 2
            if text is None:
                text = f"{abs(x2 - x1):.1f}"
            self._add_text(text, (mid_x, y_dim - 4), height=3.0, layer=layer)
        elif abs(x2 - x1) < 0.01:
            # 垂直标注
            x_dim = x1 + offset
            self._add_line((x1, y1), (x_dim + 3, y1), layer)
            self._add_line((x2, y2), (x_dim + 3, y2), layer)
            self._add_line((x_dim, y1), (x_dim, y2), layer)
            self._add_arrow((x_dim, y1), 90, layer=layer)
            self._add_arrow((x_dim, y2), 270, layer=layer)
            mid_y = (y1 + y2) / 2
            if text is None:
                text = f"{abs(y2 - y1):.1f}"
            self._add_text(text, (x_dim + 2, mid_y), height=3.0, layer=layer)

    def _add_diameter_dim(self, center: Tuple[float, float], radius: float,
                          angle: float = 45, layer: str = "DIMENSIONS") -> None:
        """添加直径标注"""
        cx, cy = center
        rad = math.radians(angle)
        edge_x = cx + radius * math.cos(rad)
        edge_y = cy + radius * math.sin(rad)
        text_x = cx + (radius + 15) * math.cos(rad)
        text_y = cy + (radius + 15) * math.sin(rad)
        self._add_line((edge_x, edge_y), (text_x, text_y), layer)
        self._add_text(f"φ{radius * 2:.1f}", (text_x, text_y), height=3.0, layer=layer)

    def _add_hatch_section(self, vertices: List[Tuple[float, float]], pattern: str = "ANSI31",
                           scale: float = 1.0, layer: str = "HATCH") -> None:
        """添加剖面线填充"""
        if len(vertices) < 3:
            return
        try:
            hatch = self._msp.add_hatch(color=8)
            hatch.set_pattern_fill(pattern, scale=scale)
            hatch.paths.add_polyline_path(vertices, is_closed=True)
            hatch.dxf.layer = layer
        except Exception:
            pass

    def _add_tech_requirements(self, x: float, y: float, requirements: List[str]) -> None:
        """添加技术要求"""
        title_height = 5.0
        text_height = 3.5
        line_gap = 2.0
        self._add_text("技术要求:", (x, y), height=title_height, layer="TEXT")
        cur_y = y - title_height - line_gap
        for i, req in enumerate(requirements):
            self._add_text(f"{i + 1}. {req}", (x, cur_y), height=text_height, layer="TEXT")
            cur_y -= text_height + line_gap

    # ========================================================================
    # 料带排样图（增强版 - 真实端子形状各工位）
    # ========================================================================
    def draw_strip_layout(self, layout_data: dict) -> List[Any]:
        """绘制专业端子料带排样图 —— 各工位展示真实端子成形过程"""
        self._ensure_msp()
        ox, oy = self._drawing_origin
        oy += 30

        strip_width = layout_data.get("strip_width", 50)
        step_distance = layout_data.get("step_distance", 25)
        part_width = layout_data.get("part_width", 10)
        part_length = layout_data.get("part_length", 20)
        edge_margin = layout_data.get("edge_margin", 1.5)
        pilot_diameter = layout_data.get("pilot_hole_diameter", 3)
        stations = layout_data.get("stations", 5)
        carrier_width = layout_data.get("carrier_width", 8)
        material_thickness = layout_data.get("material_thickness", 0.5)
        terminal_type = layout_data.get("terminal_type", "faston")

        entities = []
        current_x = ox + 10

        # 绘制各工位 —— 真实端子成形过程
        for station in range(stations):
            sx = current_x + station * step_distance
            sy = oy

            # 料带外轮廓
            if station == 0:
                self._add_rect(sx, sy, step_distance, strip_width, "STRIP_OUTLINE")
            else:
                self._add_line((sx, sy), (sx + step_distance, sy), "STRIP_OUTLINE")
                self._add_line((sx, sy + strip_width), (sx + step_distance, sy + strip_width), "STRIP_OUTLINE")

            # 工位分隔线
            self._add_line((sx, sy), (sx, sy + strip_width), "STATION_LINE")
            if station == stations - 1:
                self._add_line((sx + step_distance, sy), (sx + step_distance, sy + strip_width), "STATION_LINE")

            # 载体部分
            if carrier_width > 0:
                self._add_rect(sx, sy, step_distance, carrier_width, "CARRIER")
                self._add_rect(sx, sy + strip_width - carrier_width, step_distance, carrier_width, "CARRIER")

            # 导正孔
            pilot_y = sy + 5
            self._add_circle((sx + step_distance / 2, pilot_y), pilot_diameter / 2, "PILOT_HOLE")
            self._add_circle((sx + step_distance / 2, sy + strip_width - 5), pilot_diameter / 2, "PILOT_HOLE")

            # 工位编号
            self._add_text(f"工位{station + 1}", (sx + step_distance / 2 - 10, sy - 10), height=3.0, layer="TEXT")

            # --- 根据工位绘制真实端子形状 ---
            px = sx + edge_margin
            py = sy + (strip_width - part_width) / 2

            if station == 0:
                # 工位1: 冲导正孔 + 预冲定位孔
                self._add_text("冲导正孔", (sx + step_distance / 2 - 15, sy - 16), height=2.5, layer="TEXT", color=8)
                # 定位工艺孔
                self._add_circle((px + 3, py + part_width / 2), 1.5, "PUNCH_HOLE")
                self._add_circle((px + part_length - 3, py + part_width / 2), 1.5, "PUNCH_HOLE")

            elif station == 1:
                # 工位2: 冲外形轮廓 —— 真实端子外形
                self._add_text("冲外形", (sx + step_distance / 2 - 12, sy - 16), height=2.5, layer="TEXT", color=8)
                self._draw_terminal_outline(sx, sy, step_distance, part_width, terminal_type, "PUNCH_OUTLINE")
                # 废料区标记
                self._add_text("废料", (sx + step_distance / 2 - 8, sy + carrier_width + 2), height=2.0, layer="SCRAP", color=8)

            elif station == 2:
                # 工位3: 冲孔/冲切口
                self._add_text("冲孔/切口", (sx + step_distance / 2 - 15, sy - 16), height=2.5, layer="TEXT", color=8)
                # 零件主体轮廓
                self._draw_terminal_outline(sx, sy, step_distance, part_width, terminal_type, "PART_SHAPE")
                # 冲小孔
                self._add_circle((px + part_length / 2, py + part_width / 2), 1.0, "PUNCH_HOLE")
                # 切槽
                slot_y = py + part_width / 2
                self._add_line((px + 2, slot_y - 1.5), (px + 5, slot_y - 1.5), "PUNCH_HOLE")

            elif station == 3:
                # 工位4: 折弯成形
                self._add_text("折弯成形", (sx + step_distance / 2 - 15, sy - 16), height=2.5, layer="TEXT", color=8)
                # 折弯前轮廓
                self._draw_terminal_outline(sx, sy, step_distance, part_width, terminal_type, "PART_SHAPE")
                # 折弯线
                bend_x1 = px + part_length * 0.3
                bend_x2 = px + part_length * 0.7
                self._add_line((bend_x1, py + 2), (bend_x1, py + part_width - 2), "BEND_LINE")
                self._add_line((bend_x2, py + 2), (bend_x2, py + part_width - 2), "BEND_LINE")
                self._add_text("折弯线", (bend_x1 - 8, py - 4), height=2.0, layer="BEND_LINE", color=1)
                # 折弯方向箭头
                arrow_cx = (bend_x1 + bend_x2) / 2
                self._add_arrow((arrow_cx, py + part_width + 5), 90, size=3, layer="BEND_LINE")

            elif station == 4:
                # 工位5: 切断分离
                self._add_text("切断", (sx + step_distance / 2 - 8, sy - 16), height=2.5, layer="TEXT", color=8)
                # 最终端子形状
                self._draw_terminal_outline(sx, sy, step_distance, part_width, terminal_type, "PART_SHAPE")
                # 切断线
                cut_x = px + part_length
                self._add_line((cut_x, py - 2), (cut_x, py + part_width + 2), "CUTTING_EDGE")
                self._add_text("切断", (cut_x - 10, py - 8), height=2.0, layer="CUTTING_EDGE", color=4)
                # 落料方向
                self._add_arrow((cut_x + 5, py + part_width / 2), 0, size=3, layer="CUTTING_EDGE")

            else:
                # 更多工位则绘制通用端子轮廓
                self._draw_terminal_outline(sx, sy, step_distance, part_width, terminal_type, "PART_SHAPE")
                station_names_extra = ["精冲", "整形", "检测", "包装"]
                idx = station - 5
                name = station_names_extra[idx] if idx < len(station_names_extra) else f"工位{station + 1}"
                self._add_text(name, (sx + step_distance / 2 - 10, sy - 16), height=2.5, layer="TEXT", color=8)

            # 搭边桥
            bridge_y = sy + carrier_width + (strip_width - 2 * carrier_width - part_width) / 4
            self._add_line((px, bridge_y), (px + part_length, bridge_y), "CARRIER")

        # 送料方向箭头
        end_x = current_x + stations * step_distance + 15
        arrow_y = oy + strip_width / 2
        self._add_line((ox - 5, arrow_y), (end_x, arrow_y), "FEED_DIRECTION")
        self._add_arrow((end_x, arrow_y), 0, size=6, layer="FEED_DIRECTION")
        self._add_text("送料方向 →", (ox + 50, arrow_y + 4), height=3.5, layer="FEED_DIRECTION")

        # 尺寸标注
        total_length = stations * step_distance
        self._add_dimension_linear((ox + 10, oy), (ox + 10 + total_length, oy), offset=25,
                                   text=f"总长{total_length:.1f}", layer="DIMENSIONS")
        self._add_dimension_linear((ox, oy), (ox, oy + strip_width), offset=-20,
                                   text=f"料宽{strip_width:.1f}", layer="DIMENSIONS")
        self._add_dimension_linear((ox + 10, oy), (ox + 10 + step_distance, oy), offset=18,
                                   text=f"步距{step_distance:.1f}", layer="DIMENSIONS")

        # 料带信息
        info_y = oy + strip_width + 15
        self._add_text(f"料厚: {material_thickness}mm", (ox, info_y), height=3.0, layer="TEXT")
        self._add_text(f"材质: {layout_data.get('material', 'C5191')}", (ox + 80, info_y), height=3.0, layer="TEXT")
        self._add_text(f"工位数: {stations}", (ox + 160, info_y), height=3.0, layer="TEXT")
        self._add_text(f"步距: {step_distance}mm", (ox + 240, info_y), height=3.0, layer="TEXT")

        return entities

    def _draw_terminal_outline(self, sx: float, sy: float, step: float, part_w: float,
                                term_type: str, layer: str) -> None:
        """绘制真实端子外形轮廓（各工位不同形状）"""
        px = sx + 1.5
        py = sy + (50 - part_w) / 2 if sy < 50 else sy + 5

        if term_type == "faston":
            # FASTON快接端子外形：插入端 + 弹爪 + 主体 + 压线脚
            insert_len = step * 0.3
            body_len = step * 0.25
            spring_len = step * 0.2
            crimp_len = step * 0.15
            mid_y = py + part_w / 2

            # 插入端
            self._add_rect(px, py, insert_len, part_w, layer)
            # 弹爪区（上下各一个弹爪片）
            spring_x = px + insert_len
            spring_w = part_w * 0.3
            self._add_rect(spring_x, py, spring_len, spring_w, layer)
            self._add_rect(spring_x, py + part_w - spring_w, spring_len, spring_w, layer)
            # 弹爪间隙
            gap_y = py + spring_w
            self._add_line((spring_x, gap_y), (spring_x + spring_len, gap_y + 0.5), layer)
            # 主体
            body_x = spring_x + spring_len
            self._add_rect(body_x, py, body_len, part_w, layer)
            # 倒刺
            barb_x = body_x + 3
            barb_cy = mid_y
            self._add_line((barb_x, barb_cy), (barb_x - 2, barb_cy - 1.5), "BARB")
            self._add_line((barb_x, barb_cy), (barb_x - 2, barb_cy + 1.5), "BARB")
            # 压线脚
            crimp_x = body_x + body_len
            self._add_rect(crimp_x, py - 1, crimp_len, part_w + 2, layer)

        elif term_type == "power_insert":
            # 电源插片端子：梯形插片 + 主体 + 压线脚
            tip_len = step * 0.12
            insert_len = step * 0.35
            body_len = step * 0.25
            crimp_len = step * 0.15
            tip_w = part_w * 0.6

            # 尖端
            tip_center_y = py + part_w / 2
            self._add_line((px, tip_center_y - tip_w / 2), (px + tip_len, py), layer)
            self._add_line((px, tip_center_y + tip_w / 2), (px + tip_len, py + part_w), layer)
            # 插片主体
            self._add_rect(px + tip_len, py, insert_len - tip_len, part_w, layer)
            # 倒刺
            barb_x = px + tip_len + 3
            self._add_line((barb_x, py + 2), (barb_x - 1.5, py), "BARB")
            self._add_line((barb_x, py + part_w - 2), (barb_x - 1.5, py + part_w), "BARB")
            # 主体
            body_x = px + insert_len
            self._add_rect(body_x, py - 1, body_len, part_w + 2, layer)
            # 压线脚
            self._add_rect(body_x + body_len, py - 2, crimp_len, part_w + 4, layer)

        elif term_type == "crimp":
            # 冷压端子：筒体 + 压线翼
            barrel_len = step * 0.5
            wing_len = step * 0.3
            mid_y = py + part_w / 2

            # 筒体（矩形展开）
            self._add_rect(px, py, barrel_len, part_w, layer)
            # 喇叭口
            self._add_line((px, py), (px - 1.5, py - 1), layer)
            self._add_line((px, py + part_w), (px - 1.5, py + part_w + 1), layer)
            # 压线翼
            wing_x = px + barrel_len
            self._add_line((wing_x, py), (wing_x + wing_len, py - 1.5), layer)
            self._add_line((wing_x, py + part_w), (wing_x + wing_len, py + part_w + 1.5), layer)
            self._add_line((wing_x + wing_len, py - 1.5), (wing_x + wing_len, py + part_w + 1.5), layer)

        elif term_type == "spring_contact":
            # 弹片接触端子：基座 + 悬臂梁 + 焊脚
            base_len = step * 0.2
            beam_len = step * 0.55
            pin_len = step * 0.1
            mid_y = py + part_w / 2
            beam_w = part_w * 0.4

            # 基座
            self._add_rect(px, py, base_len, part_w, layer)
            # 悬臂梁（上下各一）
            beam_x = px + base_len
            beam_start_y = py + (part_w - beam_w) / 2
            self._add_line((beam_x, beam_start_y), (beam_x + beam_len * 0.7, beam_start_y - 1.5), layer)
            self._add_line((beam_x + beam_len * 0.7, beam_start_y - 1.5), (beam_x + beam_len, beam_start_y), layer)
            self._add_line((beam_x, beam_start_y + beam_w), (beam_x + beam_len * 0.7, beam_start_y + beam_w + 1.5), layer)
            self._add_line((beam_x + beam_len * 0.7, beam_start_y + beam_w + 1.5), (beam_x + beam_len, beam_start_y + beam_w), layer)
            # 接触凸点
            bump_x = beam_x + beam_len * 0.85
            self._add_circle((bump_x, mid_y), 0.8, "PART_SHAPE")
            # 焊脚
            pin_x = px + base_len / 2
            self._add_rect(pin_x - 1, py - 3, 2, 3, layer)

        elif term_type == "idc":
            # IDC刺破端子：主体 + 刺破齿
            body_len = step * 0.5
            tooth_len = step * 0.2
            claw_len = step * 0.15
            mid_y = py + part_w / 2

            # 主体
            self._add_rect(px, py, body_len, part_w, layer)
            # 刺破齿（2个三角形）
            pitch = step * 0.15
            for i in range(2):
                tooth_x = px + body_len * 0.3 + i * pitch
                self._add_line((tooth_x, mid_y), (tooth_x + tooth_len, mid_y - 0.5), "CUTTING_EDGE")
                self._add_line((tooth_x, mid_y), (tooth_x + tooth_len, mid_y + 0.5), "CUTTING_EDGE")
                self._add_line((tooth_x + tooth_len, mid_y - 0.5), (tooth_x + tooth_len, mid_y + 0.5), "CUTTING_EDGE")
            # 压线爪
            claw_x = px + body_len
            self._add_line((claw_x, py + 1), (claw_x + claw_len, py + 1 - 1.5), layer)
            self._add_line((claw_x, py + part_w - 1), (claw_x + claw_len, py + part_w - 1 + 1.5), layer)
            self._add_line((claw_x + claw_len, py + 1 - 1.5), (claw_x + claw_len, py + part_w - 1 + 1.5), layer)

        else:
            # 默认矩形端子
            self._add_rect(px, py, step * 0.8, part_w, layer)

    # ========================================================================
    # 折弯工位详图
    # ========================================================================
    def draw_bending_station_detail(self, bend_config: dict) -> List[Any]:
        """绘制折弯工位详图（含折弯前后对比、折弯力分析）"""
        self._ensure_msp()
        ox, oy = self._drawing_origin
        ox += 40
        oy += 30

        material_thickness = bend_config.get("thickness", 0.5)
        bend_angle = bend_config.get("bend_angle", 90)
        bend_radius = bend_config.get("bend_radius", 1.0)
        part_width = bend_config.get("part_width", 10)
        material = bend_config.get("material", "C5191")

        x = ox + 30
        y = oy + 60

        # === 折弯前展开图（俯视图） ===
        self._add_text("折弯前（展开图）", (x, y + 30), height=4.0, layer="TEXT")
        # 展开料
        unfold_len = 30
        self._add_rect(x, y, unfold_len, part_width, "PART_SHAPE")
        # 折弯线
        bend_x = x + unfold_len * 0.4
        self._add_line((bend_x, y), (bend_x, y + part_width), "BEND_LINE")
        self._add_text("折弯线", (bend_x - 10, y - 6), height=2.5, layer="BEND_LINE", color=1)
        # 展开尺寸标注
        self._add_dimension_linear((x, y - 10), (x + unfold_len, y - 10),
                                   offset=0, text=f"展开长{unfold_len}", layer="DIMENSIONS")

        # === 折弯后侧视图 ===
        section_x = x + unfold_len + 50
        section_y = y
        self._add_text("折弯后（侧视图）", (section_x, section_y + 30), height=4.0, layer="TEXT")

        # 水平部分
        horiz_len = 15
        self._add_rect(section_x, section_y, horiz_len, material_thickness, "PART_SHAPE")
        # 折弯弧
        arc_cx = section_x + horiz_len
        arc_cy = section_y + material_thickness + bend_radius
        self._add_circle((arc_cx, arc_cy), bend_radius, "PART_SHAPE")
        # 垂直部分
        vert_len = 12
        rad_angle = math.radians(bend_angle)
        vert_x = arc_cx + bend_radius * math.sin(rad_angle)
        vert_y = arc_cy - bend_radius * math.cos(rad_angle)
        self._add_rect(section_x + horiz_len + bend_radius, arc_cy - vert_len,
                       material_thickness, vert_len, "PART_SHAPE")
        # 折弯角度标注
        self._add_text(f"{bend_angle}°", (arc_cx + 5, arc_cy + 5), height=3.0, layer="DIMENSIONS")
        # R角标注
        self._add_text(f"R{bend_radius}", (arc_cx - 15, arc_cy - 10), height=2.5, layer="DIMENSIONS")

        # === 折弯模具示意图 ===
        die_x = section_x + horiz_len + bend_radius + 30
        die_y = section_y
        self._add_text("折弯模具", (die_x, die_y + 30), height=4.0, layer="TEXT")

        # 上模（凸模）
        punch_w = 8
        punch_h = 20
        self._add_rect(die_x + punch_w / 2 - 2, die_y, 4, punch_h, "CUTTING_EDGE")
        # 下模（凹模）
        die_w = 16
        die_h = 12
        self._add_rect(die_x, die_y - die_h - material_thickness, die_w, die_h, "PLATE_OUTLINE")
        # 凹模V槽
        v_center = die_x + die_w / 2
        self._add_line((v_center - 3, die_y - material_thickness), (v_center, die_y - die_h - material_thickness), "CUTTING_EDGE")
        self._add_line((v_center + 3, die_y - material_thickness), (v_center, die_y - die_h - material_thickness), "CUTTING_EDGE")
        # 料带
        self._add_rect(die_x + 2, die_y - material_thickness, die_w - 4, material_thickness, "PART_SHAPE")

        # 技术要求
        req_x = die_x + die_w + 50
        self._add_tech_requirements(req_x, die_y + 20, [
            f"材料: {material}",
            f"料厚: {material_thickness}mm",
            f"折弯角度: {bend_angle}°",
            f"折弯R角: R{bend_radius}",
            "折弯间隙: 料厚+0.02mm",
            "凹模V槽角度: 88°(回弹补偿)",
            "凸模R角: 料厚×0.6",
            "折弯力: 约0.5kN",
        ])

        return []

    # ========================================================================
    # 切断工位详图
    # ========================================================================
    def draw_cutting_station_detail(self, cut_config: dict) -> List[Any]:
        """绘制切断工位详图（含刃口配合、间隙示意）"""
        self._ensure_msp()
        ox, oy = self._drawing_origin
        ox += 40
        oy += 30

        thickness = cut_config.get("thickness", 0.5)
        cut_length = cut_config.get("cut_length", 20)
        clearance = cut_config.get("clearance", 0.04)
        material = cut_config.get("material", "C5191")

        x = ox + 30
        y = oy + 80

        # === 切断模具剖面图 ===
        self._add_text("切断工位剖面图", (x + 30, y + 30), height=4.0, layer="TEXT")

        # 上模（凸模）
        punch_w = 6
        punch_h = 25
        self._add_rect(x + cut_length / 2 - punch_w / 2, y, punch_w, punch_h, "CUTTING_EDGE")
        self._add_text("凸模", (x + cut_length / 2 - 8, y + punch_h + 5), height=3.0, layer="TEXT")

        # 料带
        strip_y = y - thickness
        self._add_rect(x, strip_y, cut_length, thickness, "PART_SHAPE")
        # 料带阴影线
        self._add_hatch_section(
            [(x, strip_y), (x + cut_length, strip_y), (x + cut_length, strip_y + thickness), (x, strip_y + thickness)],
            pattern="ANSI31", scale=0.2, layer="HATCH"
        )

        # 下模（凹模）
        die_top = strip_y - clearance
        die_h = 15
        self._add_rect(x - 3, die_top - die_h, cut_length + 6, die_h, "PLATE_OUTLINE")
        self._add_text("凹模", (x + cut_length / 2 - 8, die_top - die_h - 6), height=3.0, layer="TEXT")

        # 刃口间隙标注
        self._add_text(f"间隙{clearance}mm", (x + cut_length + 8, strip_y), height=2.5, layer="TOLERANCE", color=6)
        # 箭头指向间隙
        self._add_line((x + cut_length + 5, strip_y + thickness / 2), (x + cut_length + 2, strip_y + thickness / 2), "TOLERANCE")

        # === 俯视图 ===
        plan_y = y - die_h - 25
        self._add_text("俯视图", (x + 30, plan_y - 10), height=4.0, layer="TEXT")

        # 凸模刃口轮廓
        punch_outline_w = punch_w
        self._add_rect(x + cut_length / 2 - punch_outline_w / 2, plan_y, punch_outline_w, cut_length, "CUTTING_EDGE")
        # 凹模刃口轮廓（比凸模大2×间隙）
        die_outline_w = punch_outline_w + 2 * clearance
        self._add_rect(x + cut_length / 2 - die_outline_w / 2, plan_y - 2, die_outline_w, cut_length + 4, "HIDDEN")
        # 中心线
        self._add_center_line(x + cut_length / 2, plan_y, cut_length + 10, direction="vertical")

        # 尺寸标注
        self._add_dimension_linear((x + cut_length / 2 - punch_outline_w / 2, plan_y - 10),
                                   (x + cut_length / 2 + punch_outline_w / 2, plan_y - 10),
                                   offset=0, text=f"凸模{punch_outline_w}", layer="DIMENSIONS")

        # 技术要求
        req_x = x + cut_length + 50
        self._add_tech_requirements(req_x, y + 20, [
            f"材料: {material}",
            f"料厚: {thickness}mm",
            f"冲裁间隙: {clearance}mm/单边",
            "凸模硬度: HRC60-62",
            "凹模硬度: HRC60-62",
            "刃口粗糙度: Ra 0.2",
            "刃口锋利无崩口",
            "线切割留研量: 0.01mm",
        ])

        return []

    # ========================================================================
    # 模具装配图
    # ========================================================================
    def draw_die_assembly(self, die_config: dict) -> List[Any]:
        """绘制专业模具装配图（含剖面线、导柱导套、弹簧位置）"""
        self._ensure_msp()
        ox, oy = self._drawing_origin
        oy += 40

        length = die_config.get("length", 300)
        width = die_config.get("width", 200)
        closing_height = die_config.get("closing_height", 200)
        upper_base = die_config.get("upper_base", 35)
        upper_pad = die_config.get("upper_pad", 10)
        punch_plate = die_config.get("punch_plate", 25)
        stripper = die_config.get("stripper", 15)
        die_plate = die_config.get("die", 30)
        lower_pad = die_config.get("lower_pad", 10)
        lower_base = die_config.get("lower_base", 40)
        guide_diameter = die_config.get("guide_diameter", 25)
        spring_diameter = die_config.get("spring_diameter", 16)

        entities = []
        x = ox + 30
        y = oy

        # 模板定义（从下到上）
        plates = [
            ("下模座", lower_base, "PLATE_OUTLINE"),
            ("下垫板", lower_pad, "PLATE_OUTLINE"),
            ("凹模板", die_plate, "CUTTING_EDGE"),
            ("卸料板", stripper, "PLATE_OUTLINE"),
            ("凸模固定板", punch_plate, "PLATE_OUTLINE"),
            ("上垫板", upper_pad, "PLATE_OUTLINE"),
            ("上模座", upper_base, "PLATE_OUTLINE"),
        ]

        current_y = y
        die_plate_y = y + lower_base + lower_pad  # 记录凹模板位置

        for name, thickness, layer in plates:
            # 板轮廓
            self._add_rect(x, current_y, length, thickness, layer)
            # 板名称
            self._add_text(name, (x + length + 8, current_y + thickness / 2 - 1.5), height=3.0, layer="TEXT")
            # 板厚度
            self._add_text(f"t={thickness}", (x - 20, current_y + thickness / 2 - 1.5), height=2.5, layer="TEXT")
            current_y += thickness

        # 中心线
        self._add_center_line(x + length / 2, y, closing_height + 20, direction="vertical")

        # 导柱（左右各一个）
        guide_length = closing_height
        guide_positions = [(x + 30, y), (x + length - 30, y)]
        for gx, gy in guide_positions:
            # 导柱轮廓
            guide_radius = guide_diameter / 2
            self._add_rect(gx - guide_radius, gy, guide_diameter, guide_length, "GUIDE_HOLE")
            # 导柱中心线
            self._add_center_line(gx, gy, guide_length + 10, direction="vertical")
            # 导柱标签
            self._add_text("导柱", (gx - 8, gy + guide_length + 5), height=3.0, layer="TEXT")

        # 弹簧（对称分布4个）
        spring_positions = [
            (x + 60, y),
            (x + length - 60, y),
            (x + 60, y + upper_base + upper_pad + punch_plate),
            (x + length - 60, y + upper_base + upper_pad + punch_plate),
        ]
        spring_bottom = y + lower_base + lower_pad + die_plate
        spring_top = spring_bottom + stripper + punch_plate + upper_pad
        for sx, sy_pos in spring_positions[:2]:
            # 弹簧轮廓
            sr = spring_diameter / 2
            actual_sy = spring_bottom
            self._add_rect(sx - sr, actual_sy, spring_diameter, spring_top - spring_bottom, "SPRING_HOLE")
            self._add_text("弹簧", (sx - 8, spring_top + 3), height=2.5, layer="TEXT")
            # 弹簧剖面线
            self._add_hatch_section(
                [(sx - sr, actual_sy), (sx + sr, actual_sy), (sx + sr, spring_top), (sx - sr, spring_top)],
                pattern="ANSI37", scale=0.3, layer="HATCH"
            )

        # 螺丝（M8位置示意）
        screw_positions = [(x + 15, y), (x + length - 15, y)]
        for sx, sy_pos in screw_positions:
            screw_top = y + closing_height
            self._add_line((sx, y), (sx, screw_top), "SCREW_HOLE")
            self._add_text("M8", (sx - 6, screw_top + 3), height=2.5, layer="TEXT")

        # 凹模镶件剖面线
        insert_y = die_plate_y
        insert_x = x + 50
        insert_w = length - 100
        self._add_hatch_section(
            [(insert_x, insert_y), (insert_x + insert_w, insert_y),
             (insert_x + insert_w, insert_y + die_plate), (insert_x, insert_y + die_plate)],
            pattern="ANSI31", scale=0.5, layer="HATCH"
        )

        # 闭合高度标注
        self._add_dimension_linear(
            (x + length + 50, y), (x + length + 50, y + closing_height),
            offset=0, text=f"闭合高度{closing_height}", layer="DIMENSIONS"
        )

        # 模板长度标注
        self._add_dimension_linear(
            (x, y - 15), (x + length, y - 15),
            offset=0, text=f"L={length}", layer="DIMENSIONS"
        )

        # 装配图技术要求
        req_x = x + length + 80
        self._add_tech_requirements(req_x, y + closing_height - 30, [
            "上下模座平行度 ≤ 0.02/300",
            "导柱与导套配合间隙 H7/g6",
            "凹模刃口硬度 HRC60-62",
            "装配后闭合高度公差 ±0.05mm",
            "弹簧预压量 10%",
        ])

        return entities

    # ========================================================================
    # 凸模零件图
    # ========================================================================
    def draw_punch_detail(self, punch_config: dict) -> List[Any]:
        """绘制专业凸模零件图"""
        self._ensure_msp()
        ox, oy = self._drawing_origin
        ox += 40
        oy += 20

        diameter = punch_config.get("diameter", 8)
        length = punch_config.get("length", 60)
        head_diameter = punch_config.get("head_diameter", 12)
        head_length = punch_config.get("head_length", 8)
        tip_diameter = punch_config.get("tip_diameter", diameter - 0.5)
        tip_length = punch_config.get("tip_length", 3)
        material = punch_config.get("material", "SKD11")
        hardness = punch_config.get("hardness", "HRC60-62")

        entities = []
        x = ox
        y = oy + 60
        radius = diameter / 2
        head_radius = head_diameter / 2
        tip_radius = tip_diameter / 2

        # 中心线
        self._add_center_line(x, y, length + head_length + 20, direction="vertical")

        # 刀尖部分
        if tip_length > 0:
            self._add_rect(x - tip_radius, y, tip_diameter, tip_length, "CUTTING_EDGE")
            y += tip_length

        # 工作部分
        self._add_rect(x - radius, y, diameter, length - tip_length, "PART_SHAPE")

        # 挂台
        head_y = y + length - tip_length
        self._add_rect(x - head_radius, head_y, head_diameter, head_length, "PART_SHAPE")

        # 挂台倒角
        chamfer_s = 1.0
        self._add_line((x - radius, head_y), (x - head_radius, head_y + chamfer_s), "PART_SHAPE")
        self._add_line((x + radius, head_y), (x + head_radius, head_y + chamfer_s), "PART_SHAPE")

        # 尺寸标注
        total_h = length + head_length
        self._add_dimension_linear((x - head_radius - 15, y - tip_length), (x - head_radius - 15, head_y + head_length),
                                   offset=0, text=f"L={total_h}", layer="DIMENSIONS")
        self._add_diameter_dim((x, y + length / 2), diameter / 2, angle=0, layer="DIMENSIONS")
        self._add_diameter_dim((x, head_y + head_length / 2), head_diameter / 2, angle=0, layer="DIMENSIONS")

        # 技术要求
        req_x = x + head_radius + 50
        self._add_tech_requirements(req_x, y + total_h, [
            f"材料: {material}",
            f"硬度: {hardness}",
            "刃口锋利无毛刺",
            "挂台R角过渡 R0.3",
            "表面处理: TiN涂层",
            "同轴度 φ0.005",
        ])

        return entities

    # ========================================================================
    # 凹模镶件零件图
    # ========================================================================
    def draw_die_insert_detail(self, insert_config: dict) -> List[Any]:
        """绘制专业凹模镶件零件图"""
        self._ensure_msp()
        ox, oy = self._drawing_origin
        ox += 40
        oy += 20

        outer_length = insert_config.get("outer_length", 30)
        outer_width = insert_config.get("outer_width", 30)
        height = insert_config.get("height", 25)
        hole_diameter = insert_config.get("hole_diameter", 10)
        clearance = insert_config.get("clearance", 0.04)
        material = insert_config.get("material", "SKD11")

        entities = []
        x = ox + 50
        y = oy + 50

        # 主视图（俯视）
        # 外形
        self._add_rect(x, y, outer_length, outer_width, "PART_SHAPE")
        # 中心线
        self._add_center_line(x + outer_length / 2, y + outer_width / 2, outer_length / 2 + 8, direction="cross")
        # 内孔
        self._add_circle((x + outer_length / 2, y + outer_width / 2), hole_diameter / 2, "PUNCH_HOLE")
        # 让位孔（虚线）
        relief_dia = hole_diameter + 2 * clearance + 0.5
        self._add_circle((x + outer_length / 2, y + outer_width / 2), relief_dia / 2, "HIDDEN")

        # 外形尺寸标注
        self._add_dimension_linear((x, y), (x + outer_length, y), offset=15,
                                   text=f"{outer_length}", layer="DIMENSIONS")
        self._add_dimension_linear((x, y), (x, y + outer_width), offset=-15,
                                   text=f"{outer_width}", layer="DIMENSIONS")
        self._add_diameter_dim((x + outer_length / 2, y + outer_width / 2), hole_diameter / 2,
                               angle=45, layer="DIMENSIONS")

        # 剖面视图（右侧）
        section_x = x + outer_length + 60
        section_y = y
        section_w = height
        section_h = outer_width

        # 剖面轮廓
        self._add_rect(section_x, section_y, section_w, section_h, "SECTION_LINE")

        # 内孔投影
        hole_y = section_y + (outer_width - hole_diameter) / 2
        self._add_rect(section_x + 2, hole_y, section_w - 4, hole_diameter, "PUNCH_HOLE")

        # 让位孔投影
        relief_y = section_y + (outer_width - relief_dia) / 2
        self._add_rect(section_x + 5, relief_y, section_w - 10, relief_dia, "HIDDEN")

        # 剖面填充
        self._add_hatch_section(
            [(section_x, section_y), (section_x + section_w, section_y),
             (section_x + section_w, section_y + section_h), (section_x, section_y + section_h)],
            pattern="ANSI31", scale=0.4, layer="HATCH"
        )

        # 高度标注
        self._add_dimension_linear((section_x + section_w + 10, section_y),
                                   (section_x + section_w + 10, section_y + section_h),
                                   offset=0, text=f"H={height}", layer="DIMENSIONS")

        # 技术要求
        req_x = section_x + section_w + 60
        self._add_tech_requirements(req_x, section_y + section_h, [
            f"材料: {material}",
            "硬度: HRC60-62",
            f"冲裁间隙: {clearance}mm/单边",
            "刃口粗糙度: Ra 0.2",
            "线切割起始孔: φ3",
            "去应力回火: 180℃×2h",
        ])

        return entities

    # ========================================================================
    # FASTON快接端子零件图
    # ========================================================================
    def draw_faston_terminal(self, terminal_config: dict) -> List[Any]:
        """绘制专业FASTON快接端子零件图"""
        self._ensure_msp()
        ox, oy = self._drawing_origin
        ox += 30
        oy += 30

        body_length = terminal_config.get("body_length", 25)
        body_width = terminal_config.get("body_width", 8)
        contact_width = terminal_config.get("contact_width", 4)
        spring_length = terminal_config.get("spring_length", 12)
        thickness = terminal_config.get("thickness", 0.3)
        insertion_width = terminal_config.get("insertion_width", 6.3)
        material = terminal_config.get("material", "C5191")

        entities = []
        x = ox + 20
        y = oy + 80

        # 端子主体（展开图）
        # 插入端
        insert_length = 12
        self._add_rect(x, y, insert_length, body_width, "PART_SHAPE")
        # 插入口标记
        self._add_text(f"插口{insertion_width}±0.05", (x + 2, y + body_width / 2 - 1.5), height=2.5, layer="TEXT")

        # 弹爪区域
        spring_x = x + insert_length
        spring_y = y + (body_width - contact_width) / 2
        # 上弹爪
        self._add_rect(spring_x, spring_y + contact_width, spring_length, contact_width, "PART_SHAPE")
        # 下弹爪
        self._add_rect(spring_x, spring_y - contact_width, spring_length, contact_width, "PART_SHAPE")
        # 弹爪间隙
        gap_y = spring_y
        self._add_line((spring_x, gap_y), (spring_x + spring_length, gap_y + 0.5), "PART_SHAPE")
        self._add_line((spring_x, gap_y + contact_width), (spring_x + spring_length, gap_y + contact_width - 0.5), "PART_SHAPE")

        # 主体后段
        body_x = spring_x + spring_length
        self._add_rect(body_x, y, body_length, body_width, "PART_SHAPE")

        # 倒刺
        barb_x = body_x + 5
        barb_y_center = y + body_width / 2
        barb_points = [
            (barb_x, barb_y_center),
            (barb_x - 2.5, barb_y_center - 2),
            (barb_x - 2.5, barb_y_center + 2),
        ]
        for i in range(3):
            self._add_line(barb_points[i], barb_points[(i + 1) % 3], "BARB")

        # 压线脚
        crimp_x = body_x + body_length
        crimp_w = 5
        self._add_rect(crimp_x, y - 1, crimp_w, body_width + 2, "PART_SHAPE")

        # 中心线
        total_length = insert_length + spring_length + body_length + crimp_w
        self._add_center_line(x + total_length / 2, y + body_width / 2, total_length / 2 + 15, direction="horizontal")

        # 尺寸标注
        self._add_dimension_linear((x, y - 12), (x + total_length, y - 12),
                                   offset=0, text=f"总长{total_length}", layer="DIMENSIONS")
        self._add_dimension_linear((x - 10, y), (x - 10, y + body_width),
                                   offset=0, text=f"宽{body_width}", layer="DIMENSIONS")
        self._add_dimension_linear((spring_x, y + body_width + 10), (spring_x + spring_length, y + body_width + 10),
                                   offset=0, text=f"弹爪{spring_length}", layer="DIMENSIONS")

        # 技术要求
        req_x = x + total_length + 50
        self._add_tech_requirements(req_x, y + body_width, [
            f"材料: {material}",
            f"料厚: {thickness}mm",
            f"插口宽: {insertion_width}±0.05mm",
            "弹爪开口: 4.0±0.05mm",
            "倒钩角度: 30°±1°",
            "表面处理: 镀锡 3-5μm",
            "弹爪弹力: ≥2N",
            "去毛刺处理",
        ])

        return entities

    # ========================================================================
    # 电源插片端子零件图
    # ========================================================================
    def draw_power_insert_terminal(self, terminal_config: dict) -> List[Any]:
        """绘制专业电源插片端子零件图"""
        self._ensure_msp()
        entities = []
        ox, oy = self._drawing_origin
        ox += 30
        oy += 30

        insert_width = terminal_config.get("insert_width", 6.3)
        insert_length = terminal_config.get("insert_length", 20)
        body_width = terminal_config.get("body_width", 12)
        body_length = terminal_config.get("body_length", 15)
        thickness = terminal_config.get("thickness", 0.5)
        tip_width = terminal_config.get("tip_width", 4.5)
        material = terminal_config.get("material", "C5191")

        x = ox + 20
        y = oy + 80

        # 插片部分（梯形）
        tip_length = 3
        # 从尖端到根部
        self._add_line((x, y + (insert_width - tip_width) / 2), (x + tip_length, y), "PART_SHAPE")
        self._add_line((x, y + insert_width - (insert_width - tip_width) / 2), (x + tip_length, y + insert_width), "PART_SHAPE")
        # 插片主体
        self._add_rect(x + tip_length, y, insert_length - tip_length, insert_width, "PART_SHAPE")

        # 倒刺
        barb_x = x + 8
        for by in [y + 2, y + insert_width - 2]:
            self._add_line((barb_x, by), (barb_x - 2, by - 1.5), "BARB")
            self._add_line((barb_x, by), (barb_x - 2, by + 1.5), "BARB")

        # 根部过渡
        root_x = x + insert_length
        self._add_line((root_x, y), (root_x + 2, y - 3), "PART_SHAPE")
        self._add_line((root_x, y + insert_width), (root_x + 2, y + insert_width + 3), "PART_SHAPE")

        # 主体
        body_x = root_x + 2
        self._add_rect(body_x, y - 3, body_length, body_width + 6, "PART_SHAPE")

        # 压线脚
        crimp_x = body_x + body_length
        self._add_rect(crimp_x, y - 5, 6, body_width + 10, "PART_SHAPE")

        # 中心线
        total_length = insert_length + 2 + body_length + 6
        self._add_center_line(x + tip_length + (total_length - tip_length) / 2, y + insert_width / 2,
                              total_length / 2 + 15, direction="horizontal")

        # 尺寸标注
        self._add_dimension_linear((x, y - 15), (x + insert_length, y - 15),
                                   offset=0, text=f"插片长{insert_length}", layer="DIMENSIONS")
        self._add_dimension_linear((x - 10, y), (x - 10, y + insert_width),
                                   offset=0, text=f"插片宽{insert_width}±0.02", layer="DIMENSIONS")
        self._add_dimension_linear((x, y - 22), (x + total_length, y - 22),
                                   offset=0, text=f"总长{total_length + tip_length}", layer="DIMENSIONS")

        # 技术要求
        req_x = x + total_length + tip_length + 50
        self._add_tech_requirements(req_x, y + body_width + 6, [
            f"材料: {material}",
            f"料厚: {thickness}mm",
            f"插片宽: {insert_width}±0.02mm",
            "倒刺角度: 30°",
            "R角: R0.2max",
            "表面处理: 镀银 2-3μm",
            "平面度: 0.02/10mm",
        ])

        return entities

    # ========================================================================
    # 冷压端子零件图
    # ========================================================================
    def draw_crimp_terminal(self, terminal_config: dict) -> List[Any]:
        """绘制专业冷压端子零件图"""
        self._ensure_msp()
        entities = []
        ox, oy = self._drawing_origin
        ox += 30
        oy += 30

        barrel_diameter = terminal_config.get("barrel_diameter", 4.0)
        barrel_length = terminal_config.get("barrel_length", 12)
        wing_width = terminal_config.get("wing_width", 6)
        thickness = terminal_config.get("thickness", 0.3)
        wire_gauge = terminal_config.get("wire_gauge", "AWG 22-18")
        material = terminal_config.get("material", "C5191")

        x = ox + 50
        y = oy + 80

        # 卷圆筒体（展开图）
        # 展开宽度 = π × barrel_diameter
        unfold_width = math.pi * barrel_diameter
        unfold_y = y + 20

        # 展开图（矩形）
        self._add_rect(x, unfold_y, barrel_length, unfold_width, "PART_SHAPE")
        self._add_text("展开料", (x + barrel_length / 2 - 10, unfold_y - 8), height=3.0, layer="TEXT")

        # 主视图（筒体截面）
        section_x = x + barrel_length + 30
        section_y = y
        self._add_circle((section_x + barrel_diameter / 2, section_y + barrel_diameter / 2),
                         barrel_diameter / 2, "PART_SHAPE")
        # 开口
        self._add_line((section_x, section_y), (section_x, section_y + barrel_diameter), "PART_SHAPE")
        # 中心线
        self._add_center_line(section_x + barrel_diameter / 2, section_y + barrel_diameter / 2,
                              barrel_diameter / 2 + 5, direction="cross")

        # 压线翼（侧视图）
        wing_x = section_x + barrel_diameter + 25
        wing_y = y
        self._add_line((wing_x, wing_y), (wing_x + wing_width, wing_y - 2), "PART_SHAPE")
        self._add_line((wing_x, wing_y + barrel_diameter), (wing_x + wing_width, wing_y + barrel_diameter + 2), "PART_SHAPE")
        self._add_line((wing_x + wing_width, wing_y - 2), (wing_x + wing_width, wing_y + barrel_diameter + 2), "PART_SHAPE")

        # 喇叭口
        flare_length = 3
        self._add_line((section_x, section_y), (section_x - flare_length, section_y - flare_length * 0.5), "PART_SHAPE")
        self._add_line((section_x, section_y + barrel_diameter),
                       (section_x - flare_length, section_y + barrel_diameter + flare_length * 0.5), "PART_SHAPE")

        # 尺寸标注
        self._add_diameter_dim((section_x + barrel_diameter / 2, section_y + barrel_diameter / 2),
                               barrel_diameter / 2, angle=45, layer="DIMENSIONS")
        self._add_dimension_linear((section_x, section_y - 10), (section_x + barrel_diameter, section_y - 10),
                                   offset=0, text=f"φ{barrel_diameter}", layer="DIMENSIONS")

        # 技术要求
        req_x = wing_x + wing_width + 50
        self._add_tech_requirements(req_x, y + barrel_diameter + 20, [
            f"材料: {material}",
            f"料厚: {thickness}mm",
            f"适用线径: {wire_gauge}",
            f"筒体内径: φ{barrel_diameter - 0.4}mm",
            "卷圆搭接量: ≥0.5mm",
            "表面处理: 镀锡",
            "压接拉力: ≥50N",
        ])

        return entities

    # ========================================================================
    # 弹片接触端子零件图
    # ========================================================================
    def draw_spring_contact_terminal(self, terminal_config: dict) -> List[Any]:
        """绘制专业弹片接触端子零件图"""
        self._ensure_msp()
        entities = []
        ox, oy = self._drawing_origin
        ox += 30
        oy += 30

        beam_length = terminal_config.get("beam_length", 15)
        beam_width = terminal_config.get("beam_width", 3)
        base_width = terminal_config.get("base_width", 8)
        base_length = terminal_config.get("base_length", 6)
        thickness = terminal_config.get("thickness", 0.2)
        contact_force = terminal_config.get("contact_force", 1.5)
        material = terminal_config.get("material", "C5191")

        x = ox + 30
        y = oy + 90

        # 基座
        self._add_rect(x, y, base_length, base_width, "PART_SHAPE")

        # 悬臂梁
        beam_start_y = y + (base_width - beam_width) / 2
        beam_x = x + base_length
        # 上梁
        self._add_line((beam_x, beam_start_y), (beam_x + beam_length * 0.7, beam_start_y - 1.5), "PART_SHAPE")
        self._add_line((beam_x + beam_length * 0.7, beam_start_y - 1.5),
                       (beam_x + beam_length, beam_start_y), "PART_SHAPE")
        self._add_line((beam_x, beam_start_y + beam_width),
                       (beam_x + beam_length * 0.7, beam_start_y + beam_width + 1.5), "PART_SHAPE")
        self._add_line((beam_x + beam_length * 0.7, beam_start_y + beam_width + 1.5),
                       (beam_x + beam_length, beam_start_y + beam_width), "PART_SHAPE")

        # 接触凸点
        bump_x = beam_x + beam_length * 0.85
        bump_y = beam_start_y + beam_width / 2
        self._add_circle((bump_x, bump_y), 0.8, "PART_SHAPE")

        # 焊脚
        pin_x = x + base_length / 2
        pin_y = y - 5
        self._add_rect(pin_x - 1, pin_y, 2, 5, "PART_SHAPE")

        # 中心线
        self._add_center_line(x + base_length / 2, y + base_width / 2, beam_length + base_length + 10, direction="horizontal")

        # 尺寸标注
        self._add_dimension_linear((beam_x, y - 15), (beam_x + beam_length, y - 15),
                                   offset=0, text=f"梁长{beam_length}", layer="DIMENSIONS")
        self._add_dimension_linear((x - 10, y), (x - 10, y + base_width),
                                   offset=0, text=f"基宽{base_width}", layer="DIMENSIONS")

        # 技术要求
        req_x = x + base_length + beam_length + 50
        self._add_tech_requirements(req_x, y + base_width, [
            f"材料: {material}",
            f"料厚: {thickness}mm",
            f"接触力: {contact_force}±0.3N",
            "接触电阻: ≤20mΩ",
            "插拔寿命: ≥10000次",
            "表面处理: 镀金 0.5μm",
            "弹性变形量: 0.5±0.1mm",
        ])

        return entities

    # ========================================================================
    # IDC刺破端子零件图
    # ========================================================================
    def draw_idc_terminal(self, terminal_config: dict) -> List[Any]:
        """绘制专业IDC刺破端子零件图"""
        self._ensure_msp()
        entities = []
        ox, oy = self._drawing_origin
        ox += 30
        oy += 30

        pitch = terminal_config.get("pitch", 2.54)
        tooth_height = terminal_config.get("tooth_height", 2.0)
        body_width = terminal_config.get("body_width", 4.0)
        body_length = terminal_config.get("body_length", 10)
        thickness = terminal_config.get("thickness", 0.2)
        wire_gauge = terminal_config.get("wire_gauge", "AWG 28-26")
        material = terminal_config.get("material", "C5191")

        x = ox + 30
        y = oy + 90

        # 主体
        self._add_rect(x, y, body_length, body_width, "PART_SHAPE")

        # 刺破齿（2个）
        num_teeth = 2
        for i in range(num_teeth):
            tooth_x = x + body_length * 0.3 + i * pitch
            tooth_y = y + body_width / 2
            self._add_line((tooth_x, tooth_y), (tooth_x + tooth_height, tooth_y - 0.5), "CUTTING_EDGE")
            self._add_line((tooth_x, tooth_y), (tooth_x + tooth_height, tooth_y + 0.5), "CUTTING_EDGE")
            self._add_line((tooth_x + tooth_height, tooth_y - 0.5),
                           (tooth_x + tooth_height, tooth_y + 0.5), "CUTTING_EDGE")
            # 齿尖
            self._add_line((tooth_x, tooth_y), (tooth_x + tooth_height + 0.8, tooth_y), "CUTTING_EDGE")

        # 压线爪
        claw_x = x + body_length
        claw_length = 4
        self._add_line((claw_x, y + 1), (claw_x + claw_length, y + 1 - 1.5), "PART_SHAPE")
        self._add_line((claw_x, y + body_width - 1), (claw_x + claw_length, y + body_width - 1 + 1.5), "PART_SHAPE")
        self._add_line((claw_x + claw_length, y + 1 - 1.5),
                       (claw_x + claw_length, y + body_width - 1 + 1.5), "PART_SHAPE")

        # 中心线
        self._add_center_line(x + body_length / 2, y + body_width / 2,
                              body_length / 2 + claw_length + 10, direction="horizontal")

        # 尺寸标注
        self._add_dimension_linear((x, y - 12), (x + body_length, y - 12),
                                   offset=0, text=f"体长{body_length}", layer="DIMENSIONS")
        self._add_dimension_linear((x - 10, y), (x - 10, y + body_width),
                                   offset=0, text=f"体宽{body_width}", layer="DIMENSIONS")
        self._add_text(f"Pitch={pitch}", (x + body_length / 2 - 8, y - 20), height=3.0, layer="DIMENSIONS")

        # 技术要求
        req_x = x + body_length + claw_length + 50
        self._add_tech_requirements(req_x, y + body_width, [
            f"材料: {material}",
            f"料厚: {thickness}mm",
            f"适用线径: {wire_gauge}",
            f"间距: {pitch}mm",
            "齿尖硬度: HV400-450",
            "齿尖锋利度: R0.02max",
            "表面处理: 镀金 0.5μm",
            "刺破力: 5-8N",
        ])

        return entities

    # ========================================================================
    # v2 新增端子零件图（覆盖 P0 端子库扩展的 6 种新端子类型）
    # ========================================================================
    def draw_pin_header_terminal(self, terminal_config: dict) -> List[Any]:
        """绘制PCB排针端子零件图：多Pin阵列+定位+共面度标注。"""
        self._ensure_msp()
        entities = []
        ox, oy = self._drawing_origin
        ox += 30
        oy += 30

        pin_pitch = terminal_config.get("pin_pitch", 2.54)
        pin_count = terminal_config.get("pin_count", 8)
        pin_length = terminal_config.get("pin_length", 8.0)
        pin_width = terminal_config.get("pin_width", 0.5)
        body_width = terminal_config.get("body_width", 4.0)
        thickness = terminal_config.get("thickness", 0.3)
        material = terminal_config.get("material", "C5191")

        x = ox + 30
        y = oy + 90
        body_length = (pin_count - 1) * pin_pitch + 4

        # 塑料基体（虚线表示绝缘）
        self._add_rect(x, y, body_length, body_width, "PART_SHAPE")
        # 多Pin阵列
        for i in range(pin_count):
            pin_x = x + 2 + i * pin_pitch
            # 引脚(矩形)
            self._add_rect(pin_x - pin_width / 2, y - pin_length, pin_width, pin_length, "CUTTING_EDGE")
            # 引脚底部倒角（视觉标识）
            self._add_line((pin_x - pin_width / 2, y - pin_length),
                           (pin_x, y - pin_length - 0.3), "CUTTING_EDGE")
            self._add_line((pin_x + pin_width / 2, y - pin_length),
                           (pin_x, y - pin_length - 0.3), "CUTTING_EDGE")

        # 定位柱（首尾各一）
        for loc_x in [x + 1, x + body_length - 1]:
            self._add_circle((loc_x, y + body_width / 2), 0.5, "CENTER_LINE")

        # 中心线
        self._add_center_line(x + body_length / 2, y - pin_length / 2,
                              pin_length / 2 + 10, direction="vertical")

        # 尺寸标注
        self._add_dimension_linear((x, y - pin_length - 12), (x + body_length, y - pin_length - 12),
                                   offset=0, text=f"Pin距{pin_pitch}×{pin_count}", layer="DIMENSIONS")
        self._add_dimension_linear((x - 10, y - pin_length), (x - 10, y),
                                   offset=0, text=f"引脚长{pin_length}", layer="DIMENSIONS")
        self._add_text(f"共面度≤0.1mm", (x + body_length / 2 - 10, y + body_width + 5),
                       height=3.0, layer="DIMENSIONS")

        # 技术要求
        req_x = x + body_length + 30
        self._add_tech_requirements(req_x, y + body_width, [
            f"材料: {material}",
            f"料厚: {thickness}mm",
            f"Pin距: {pin_pitch}mm",
            f"Pin数: {pin_count}",
            f"引脚长: {pin_length}mm",
            "共面度: ≤0.1mm",
            "Pin距公差: ±0.05mm",
            "表面处理: 镀金 0.05μm(镍底3μm)",
            "可焊性: ≥95%润湿面积",
        ])
        return entities

    def draw_waterproof_connector(self, terminal_config: dict) -> List[Any]:
        """绘制防水连接器端子图：壳体+密封圈+端子+IP67标识。"""
        self._ensure_msp()
        entities = []
        ox, oy = self._drawing_origin
        ox += 30
        oy += 30

        body_length = terminal_config.get("body_length", 20.0)
        body_width = terminal_config.get("body_width", 10.0)
        seal_groove_depth = terminal_config.get("seal_groove_depth", 1.5)
        seal_groove_width = terminal_config.get("seal_groove_width", 2.0)
        insert_diameter = terminal_config.get("insert_diameter", 3.0)
        thickness = terminal_config.get("thickness", 0.5)
        ip_rating = terminal_config.get("ip_rating", "IP67")
        material = terminal_config.get("material", "C5191")

        x = ox + 30
        y = oy + 90

        # 壳体（外框）
        self._add_rect(x, y, body_length, body_width, "PART_SHAPE")
        # 密封圈槽（壳体内侧上下各一）
        groove_y_top = y + body_width - seal_groove_depth
        groove_y_bot = y + seal_groove_depth
        self._add_rect(x + 2, groove_y_top, body_length - 4, seal_groove_depth, "CENTER_LINE")
        self._add_rect(x + 2, groove_y_bot, body_length - 4, seal_groove_depth, "CENTER_LINE")
        # 密封圈（剖面斜线）
        self._add_hatch_section([
            (x + 2, groove_y_top), (x + body_length - 2, groove_y_top),
            (x + body_length - 2, groove_y_top + seal_groove_depth),
            (x + 2, groove_y_top + seal_groove_depth)
        ], pattern="ANSI31", layer="CENTER_LINE")
        # 端子主体（壳体中央）
        terminal_w = body_width - 2 * (seal_groove_depth + 1)
        self._add_rect(x + 4, y + seal_groove_depth + 1, body_length - 8, terminal_w, "CUTTING_EDGE")
        # 插针（圆形截面）
        pin_count = 3
        for i in range(pin_count):
            pin_x = x + body_length / 2 - (pin_count - 1) * 2 + i * 4
            self._add_circle((pin_x, y + body_width / 2), insert_diameter / 2, "CUTTING_EDGE")

        # 中心线
        self._add_center_line(x + body_length / 2, y + body_width / 2,
                              body_length / 2 + 10, direction="horizontal")

        # 尺寸标注
        self._add_dimension_linear((x, y - 12), (x + body_length, y - 12),
                                   offset=0, text=f"壳体长{body_length}", layer="DIMENSIONS")
        self._add_dimension_linear((x - 10, y), (x - 10, y + body_width),
                                   offset=0, text=f"壳体宽{body_width}", layer="DIMENSIONS")
        self._add_text(f"{ip_rating} 防水", (x + body_length / 2 - 10, y + body_width + 5),
                       height=3.5, layer="DIMENSIONS")

        # 技术要求
        req_x = x + body_length + 30
        self._add_tech_requirements(req_x, y + body_width, [
            f"材料: {material}",
            f"料厚: {thickness}mm",
            f"防护等级: {ip_rating}",
            f"密封圈槽深: {seal_groove_depth}mm",
            f"密封圈槽宽: {seal_groove_width}mm",
            "密封圈压缩比: 15%~25%",
            "密封圈槽粗糙度: Ra<0.8",
            "表面处理: 镀镍3μm(耐腐蚀)",
            f"防水测试: {ip_rating}(1m水深30分钟)",
        ])
        return entities

    def draw_locked_faston_terminal(self, terminal_config: dict) -> List[Any]:
        """绘制带锁插簧端子图：弹爪+倒扣锁+插拔力标注。"""
        self._ensure_msp()
        entities = []
        ox, oy = self._drawing_origin
        ox += 30
        oy += 30

        body_length = terminal_config.get("body_length", 18.0)
        body_width = terminal_config.get("body_width", 6.0)
        spring_length = terminal_config.get("spring_length", 8.0)
        slot_width = terminal_config.get("slot_width", 1.0)
        lock_angle = terminal_config.get("lock_angle", 32)
        lock_height = terminal_config.get("lock_height", 0.4)
        thickness = terminal_config.get("thickness", 0.6)
        material = terminal_config.get("material", "C5191")

        x = ox + 30
        y = oy + 90

        # 主体
        self._add_rect(x, y, body_length, body_width, "PART_SHAPE")
        # 插片槽（中央横槽）
        slot_y = y + body_width / 2 - slot_width / 2
        self._add_rect(x + 2, slot_y, body_length - 4, slot_width, "CENTER_LINE")
        # 弹爪（左右各一，向上倾斜）
        for side in [0, 1]:
            claw_y = y + body_width if side == 0 else y
            claw_dir = 1 if side == 0 else -1
            cx_start = x + 4
            cx_end = x + 4 + spring_length
            # 弹爪斜线
            self._add_line((cx_start, claw_y), (cx_end, claw_y + claw_dir * 1.5), "CUTTING_EDGE")
            # 倒扣锁（弹爪末端）
            lock_dx = lock_height / math.tan(math.radians(lock_angle))
            self._add_line((cx_end, claw_y + claw_dir * 1.5),
                           (cx_end + lock_dx, claw_y + claw_dir * (1.5 + lock_height)), "CUTTING_EDGE")
            # 倒扣标识
            self._add_text(f"倒扣{lock_angle}°", (cx_end - 2, claw_y + claw_dir * 3.5),
                           height=2.5, layer="DIMENSIONS")

        # 中心线
        self._add_center_line(x + body_length / 2, y + body_width / 2,
                              body_length / 2 + 10, direction="horizontal")

        # 尺寸标注
        self._add_dimension_linear((x, y - 12), (x + body_length, y - 12),
                                   offset=0, text=f"体长{body_length}", layer="DIMENSIONS")
        self._add_dimension_linear((x - 10, y), (x - 10, y + body_width),
                                   offset=0, text=f"体宽{body_width}", layer="DIMENSIONS")
        self._add_text(f"带锁插簧 · 插拔寿命≥500次", (x + body_length / 2 - 15, y + body_width + 5),
                       height=3.0, layer="DIMENSIONS")

        # 技术要求
        req_x = x + body_length + 30
        self._add_tech_requirements(req_x, y + body_width, [
            f"材料: {material}",
            f"料厚: {thickness}mm",
            f"弹爪长: {spring_length}mm",
            f"倒扣角度: {lock_angle}°",
            f"倒扣高度: {lock_height}mm",
            "倒扣根部R角: ≥0.3mm",
            "倒扣高度公差: ±0.02mm",
            "表面处理: 镀锡3~5μm",
            "抗振等级: 10G",
        ])
        return entities

    def draw_high_temp_terminal(self, terminal_config: dict) -> List[Any]:
        """绘制耐高温端子图：不锈钢基体+镀镍层+温度标识。"""
        self._ensure_msp()
        entities = []
        ox, oy = self._drawing_origin
        ox += 30
        oy += 30

        body_length = terminal_config.get("body_length", 16.0)
        body_width = terminal_config.get("body_width", 6.0)
        spring_length = terminal_config.get("spring_length", 7.0)
        slot_width = terminal_config.get("slot_width", 1.0)
        operating_temp = terminal_config.get("operating_temp", 200)
        thickness = terminal_config.get("thickness", 0.5)
        material = terminal_config.get("material", "SUS301")

        x = ox + 30
        y = oy + 90

        # 主体（不锈钢基体）
        self._add_rect(x, y, body_length, body_width, "PART_SHAPE")
        # 镀镍层（外圈虚线表示镀层）
        nickel_offset = 0.3
        self._add_rect(x - nickel_offset, y - nickel_offset,
                       body_length + 2 * nickel_offset, body_width + 2 * nickel_offset, "CENTER_LINE")
        # 插片槽
        slot_y = y + body_width / 2 - slot_width / 2
        self._add_rect(x + 2, slot_y, body_length - 4, slot_width, "CENTER_LINE")
        # 弹爪（左右各一，高温弹爪需更厚）
        for side in [0, 1]:
            claw_y = y + body_width if side == 0 else y
            claw_dir = 1 if side == 0 else -1
            cx_start = x + 3
            cx_end = x + 3 + spring_length
            self._add_line((cx_start, claw_y), (cx_end, claw_y + claw_dir * 1.2), "CUTTING_EDGE")

        # 中心线
        self._add_center_line(x + body_length / 2, y + body_width / 2,
                              body_length / 2 + 10, direction="horizontal")

        # 尺寸标注
        self._add_dimension_linear((x, y - 12), (x + body_length, y - 12),
                                   offset=0, text=f"体长{body_length}", layer="DIMENSIONS")
        self._add_dimension_linear((x - 10, y), (x - 10, y + body_width),
                                   offset=0, text=f"体宽{body_width}", layer="DIMENSIONS")
        # 温度标识
        self._add_text(f"耐温 {operating_temp}℃", (x + body_length / 2 - 10, y + body_width + 5),
                       height=3.5, layer="DIMENSIONS")
        self._add_text(f"[高温专用]", (x + body_length / 2 - 8, y + body_width + 10),
                       height=2.5, layer="DIMENSIONS")

        # 技术要求
        req_x = x + body_length + 30
        self._add_tech_requirements(req_x, y + body_width, [
            f"材料: {material}(不锈钢基体)",
            f"料厚: {thickness}mm",
            f"工作温度: {operating_temp}℃",
            f"弹爪长: {spring_length}mm",
            "镀层: 镀镍2~5μm(耐高温)",
            "高温接触力衰减: <15%",
            "热膨胀补偿: 弹爪需预留",
            "镀层寿命: 2000h@200℃",
            "适用场景: 发热盘/温控器高温区",
        ])
        return entities

    def draw_dual_wire_terminal(self, terminal_config: dict) -> List[Any]:
        """绘制双线管型插簧图：双压线筒+并接示意。"""
        self._ensure_msp()
        entities = []
        ox, oy = self._drawing_origin
        ox += 30
        oy += 30

        body_length = terminal_config.get("body_length", 22.0)
        body_width = terminal_config.get("body_width", 6.0)
        barrel_length = terminal_config.get("barrel_length", 6.0)
        barrel_diameter = terminal_config.get("barrel_diameter", 3.0)
        slot_width = terminal_config.get("slot_width", 1.0)
        thickness = terminal_config.get("thickness", 0.5)
        material = terminal_config.get("material", "C5191")

        x = ox + 30
        y = oy + 90

        # 主体（含两个压线筒 + 中央插簧区）
        # 左压线筒
        self._add_rect(x, y, barrel_length, body_width, "PART_SHAPE")
        # 中央插簧区
        mid_x = x + barrel_length
        mid_length = body_length - 2 * barrel_length
        self._add_rect(mid_x, y, mid_length, body_width, "PART_SHAPE")
        # 右压线筒
        right_x = x + barrel_length + mid_length
        self._add_rect(right_x, y, barrel_length, body_width, "PART_SHAPE")
        # 压线筒剖面圆（双线压接后椭圆）
        for bx in [x + barrel_length / 2, right_x + barrel_length / 2]:
            self._add_circle((bx, y + body_width / 2), barrel_diameter / 2, "CENTER_LINE")
            # 滚花标识(短斜线)
            for i in range(3):
                rx = bx - 1 + i
                self._add_line((rx, y + 1), (rx + 0.3, y + 1.5), "CENTER_LINE")
        # 中央插片槽
        slot_y = y + body_width / 2 - slot_width / 2
        self._add_rect(mid_x + 1, slot_y, mid_length - 2, slot_width, "CENTER_LINE")

        # 中心线
        self._add_center_line(x + body_length / 2, y + body_width / 2,
                              body_length / 2 + 10, direction="horizontal")

        # 尺寸标注
        self._add_dimension_linear((x, y - 12), (x + body_length, y - 12),
                                   offset=0, text=f"总长{body_length}", layer="DIMENSIONS")
        self._add_dimension_linear((x - 10, y), (x - 10, y + body_width),
                                   offset=0, text=f"体宽{body_width}", layer="DIMENSIONS")
        self._add_text(f"双线并接", (x + body_length / 2 - 8, y + body_width + 5),
                       height=3.0, layer="DIMENSIONS")

        # 技术要求
        req_x = x + body_length + 30
        self._add_tech_requirements(req_x, y + body_width, [
            f"材料: {material}",
            f"料厚: {thickness}mm",
            f"压线筒长: {barrel_length}mm",
            f"压线筒径: {barrel_diameter}mm",
            "支持双线并接",
            "压线筒内壁滚花",
            "压接高度: 筒径×0.65",
            "双线径差比: ≤20%",
            "表面处理: 镀锡3~5μm",
        ])
        return entities

    def draw_safety_ground_terminal(self, terminal_config: dict) -> List[Any]:
        """绘制安规接地端子图：多触点+接地符号+安规标识。"""
        self._ensure_msp()
        entities = []
        ox, oy = self._drawing_origin
        ox += 30
        oy += 30

        body_length = terminal_config.get("body_length", 20.0)
        body_width = terminal_config.get("body_width", 8.0)
        hole_diameter = terminal_config.get("hole_diameter", 6.0)
        contact_area = terminal_config.get("contact_area", 30.0)
        thickness = terminal_config.get("thickness", 1.0)
        standard = terminal_config.get("standard", "GB4706.1")
        material = terminal_config.get("material", "H62")

        x = ox + 30
        y = oy + 90

        # 主体
        self._add_rect(x, y, body_length, body_width, "PART_SHAPE")
        # 螺丝孔（中央）
        hole_x = x + body_length / 2
        hole_y = y + body_width / 2
        self._add_circle((hole_x, hole_y), hole_diameter / 2, "CUTTING_EDGE")
        # 孔倒角（虚线）
        self._add_circle((hole_x, hole_y), hole_diameter / 2 + 0.3, "CENTER_LINE")
        # 多触点（孔周围4点接地标识）
        for ang in [0, 90, 180, 270]:
            rad = math.radians(ang)
            tx = hole_x + math.cos(rad) * (hole_diameter / 2 + 1.5)
            ty = hole_y + math.sin(rad) * (hole_diameter / 2 + 1.5)
            self._add_circle((tx, ty), 0.5, "CUTTING_EDGE")
        # 接地符号（左下角标准接地标识）
        ground_x = x + 2
        ground_y = y - 3
        self._add_line((ground_x, ground_y), (ground_x + 6, ground_y), "DIMENSIONS")
        self._add_line((ground_x + 1, ground_y - 1.5), (ground_x + 5, ground_y - 1.5), "DIMENSIONS")
        self._add_line((ground_x + 2, ground_y - 3), (ground_x + 4, ground_y - 3), "DIMENSIONS")

        # 中心线
        self._add_center_line(hole_x, hole_y, hole_diameter / 2 + 5, direction="horizontal")
        self._add_center_line(hole_x, hole_y, hole_diameter / 2 + 5, direction="vertical")

        # 尺寸标注
        self._add_dimension_linear((x, y - 12), (x + body_length, y - 12),
                                   offset=0, text=f"体长{body_length}", layer="DIMENSIONS")
        self._add_dimension_linear((x - 10, y), (x - 10, y + body_width),
                                   offset=0, text=f"体宽{body_width}", layer="DIMENSIONS")
        self._add_diameter_dim((hole_x, hole_y), hole_diameter / 2,
                               angle=45, layer="DIMENSIONS")
        # 安规标识
        self._add_text(f"[安规接地 {standard}]", (x + body_length / 2 - 12, y + body_width + 5),
                       height=3.5, layer="DIMENSIONS")
        self._add_text(f"接地电阻≤0.1Ω", (x + body_length / 2 - 10, y + body_width + 10),
                       height=2.5, layer="DIMENSIONS")

        # 技术要求
        req_x = x + body_length + 30
        self._add_tech_requirements(req_x, y + body_width, [
            f"材料: {material}",
            f"料厚: {thickness}mm",
            f"安规标准: {standard}",
            f"接触面积: ≥{contact_area}mm²",
            f"螺丝孔径: φ{hole_diameter}",
            "接地电阻: ≤0.1Ω(25A)",
            "温升限值: ≤60K",
            "拉力测试: ≥100N",
            "盐雾试验: 48h",
            "螺丝孔需倒角去毛刺",
        ])
        return entities

    # ========================================================================
    # 图纸审核
    # ========================================================================
    def audit_drawing(self, drawing_data: dict) -> dict:
        """图纸智能审核"""
        issues = []
        warnings = []
        recommendations = []

        strip_width = drawing_data.get("strip_width", 0)
        step_distance = drawing_data.get("step_distance", 0)
        part_width = drawing_data.get("part_width", 0)
        part_length = drawing_data.get("part_length", 0)
        material_thickness = drawing_data.get("material_thickness", 0.2)
        stations = drawing_data.get("stations", 0)
        edge_margin = drawing_data.get("edge_margin", 0)
        pilot_diameter = drawing_data.get("pilot_hole_diameter", 0)

        # 料宽检查
        if strip_width < 10:
            issues.append({
                "level": "error", "code": "STRIP_WIDTH_TOO_SMALL",
                "message": "料带宽度过小",
                "detail": f"当前料宽 {strip_width}mm，建议不小于10mm",
                "suggestion": "增加料带宽度或调整排样方式"
            })
        elif strip_width < 20:
            warnings.append({
                "level": "warning", "code": "STRIP_WIDTH_SMALL",
                "message": "料带宽度偏小",
                "detail": f"当前料宽 {strip_width}mm",
                "suggestion": "考虑增加料宽以提高稳定性"
            })

        # 步距检查
        if step_distance < part_length * 1.05:
            issues.append({
                "level": "error", "code": "STEP_TOO_SMALL",
                "message": "步距过小",
                "detail": f"步距 {step_distance}mm，零件长度 {part_length}mm",
                "suggestion": "步距应大于零件长度的1.05倍"
            })

        # 侧边余量检查
        if edge_margin < material_thickness * 1.5:
            warnings.append({
                "level": "warning", "code": "EDGE_MARGIN_SMALL",
                "message": "侧边余量偏小",
                "detail": f"侧边余量 {edge_margin}mm，料厚 {material_thickness}mm",
                "suggestion": "建议侧边余量不小于料厚的1.5倍"
            })

        # 导正孔检查
        if pilot_diameter < 2:
            warnings.append({
                "level": "warning", "code": "PILOT_HOLE_SMALL",
                "message": "导正孔偏小",
                "detail": f"导正孔直径 {pilot_diameter}mm",
                "suggestion": "建议导正孔直径不小于2mm"
            })

        # 工位数检查
        if stations > 20:
            warnings.append({
                "level": "warning", "code": "TOO_MANY_STATIONS",
                "message": "工位数过多",
                "detail": f"工位数 {stations}",
                "suggestion": "考虑合并部分工位或拆分模具"
            })

        # 薄料冲压建议
        if material_thickness < 0.15:
            recommendations.append({
                "level": "info", "code": "THIN_MATERIAL",
                "message": "薄料冲压",
                "detail": f"料厚 {material_thickness}mm",
                "suggestion": "建议使用硬质合金刃口，增加防跳屑措施，采用真空吸附"
            })

        # 高速冲压建议
        if drawing_data.get("press_speed", 0) > 600:
            recommendations.append({
                "level": "info", "code": "HIGH_SPEED",
                "message": "高速冲压",
                "detail": f"冲压速度 {drawing_data['press_speed']} SPM",
                "suggestion": "建议使用滚珠导柱、强制润滑系统、动态平衡装置"
            })

        # 料宽利用率
        if strip_width > 0 and part_width > 0:
            utilization = part_width / strip_width * 100
            if utilization < 50:
                recommendations.append({
                    "level": "info", "code": "LOW_UTILIZATION",
                    "message": "材料利用率偏低",
                    "detail": f"当前利用率 {utilization:.1f}%",
                    "suggestion": "考虑双排或多排排样以提高利用率"
                })

        return {
            "issues": issues,
            "warnings": warnings,
            "recommendations": recommendations,
            "total_issues": len(issues),
            "total_warnings": len(warnings),
            "total_recommendations": len(recommendations),
            "status": "PASS" if len(issues) == 0 else "FAIL"
        }

    # ========================================================================
    # BOM生成
    # ========================================================================
    def generate_bom(self, die_config: dict) -> List[dict]:
        """生成BOM清单"""
        length = die_config.get("length", 300)
        width = die_config.get("width", 200)
        bom = [
            {"序号": 1,  "名称": "上模座",   "规格": f"{length}×{width}×{die_config.get('upper_base', 35)}", "材质": "HT250",  "数量": 1, "备注": ""},
            {"序号": 2,  "名称": "下模座",   "规格": f"{length}×{width}×{die_config.get('lower_base', 40)}", "材质": "HT250",  "数量": 1, "备注": ""},
            {"序号": 3,  "名称": "上垫板",   "规格": f"{length}×{width}×{die_config.get('upper_pad', 10)}",  "材质": "45#淬火", "数量": 1, "备注": ""},
            {"序号": 4,  "名称": "凸模固定板", "规格": f"{length}×{width}×{die_config.get('punch_plate', 25)}", "材质": "45#淬火", "数量": 1, "备注": ""},
            {"序号": 5,  "名称": "卸料板",   "规格": f"{length}×{width}×{die_config.get('stripper', 15)}",   "材质": "Cr12",   "数量": 1, "备注": "HRC50-55"},
            {"序号": 6,  "名称": "凹模",     "规格": f"{length}×{width}×{die_config.get('die', 30)}",        "材质": "SKD11",  "数量": 1, "备注": "HRC60-62"},
            {"序号": 7,  "名称": "下垫板",   "规格": f"{length}×{width}×{die_config.get('lower_pad', 10)}",  "材质": "45#淬火", "数量": 1, "备注": ""},
            {"序号": 8,  "名称": "导柱",     "规格": f"φ{die_config.get('guide_diameter', 25)}×{die_config.get('guide_length', 150)}", "材质": "GCr15", "数量": die_config.get('guide_count', 4), "备注": "HRC60-62"},
            {"序号": 9,  "名称": "导套",     "规格": f"φ{die_config.get('guide_diameter', 25)}×{die_config.get('guide_length', 80)}", "材质": "GCr15", "数量": die_config.get('guide_count', 4), "备注": "HRC58-60"},
            {"序号": 10, "名称": "矩形弹簧",  "规格": f"φ{die_config.get('spring_outer_dia', 32)}×{die_config.get('spring_length', 80)}", "材质": "65Mn", "数量": die_config.get('spring_count', 8), "备注": ""},
            {"序号": 11, "名称": "内六角螺丝", "规格": "M8×30", "材质": "45#", "数量": 16, "备注": ""},
            {"序号": 12, "名称": "圆柱销",   "规格": "φ8×25", "材质": "45#", "数量": 4, "备注": ""},
        ]
        return bom

    # ========================================================================
    # 完整图纸集生成
    # ========================================================================
    def generate_complete_drawing_set(self, terminal_type: str, config: dict, output_dir: str = ".") -> dict:
        """生成完整的端子模具图纸集"""
        results = {}

        # 1. 料带排样图
        strip_layout_file = os.path.join(output_dir, f"{terminal_type}_strip_layout.dxf")
        self.create_drawing(strip_layout_file, "A3")
        self.draw_strip_layout(config.get("strip_layout", {}))
        results["strip_layout"] = self.save_dxf(strip_layout_file)

        # 2. 模具装配图
        die_assembly_file = os.path.join(output_dir, f"{terminal_type}_die_assembly.dxf")
        self.create_drawing(die_assembly_file, "A3")
        self.draw_die_assembly(config.get("die_config", {}))
        results["die_assembly"] = self.save_dxf(die_assembly_file)

        # 3. 凸模零件图
        punch_file = os.path.join(output_dir, f"{terminal_type}_punch.dxf")
        self.create_drawing(punch_file, "A4")
        self.draw_punch_detail(config.get("punch_config", {}))
        results["punch_detail"] = self.save_dxf(punch_file)

        # 4. 凹模镶件图
        insert_file = os.path.join(output_dir, f"{terminal_type}_die_insert.dxf")
        self.create_drawing(insert_file, "A4")
        self.draw_die_insert_detail(config.get("insert_config", {}))
        results["die_insert"] = self.save_dxf(insert_file)

        # 5. 端子零件图
        terminal_file = os.path.join(output_dir, f"{terminal_type}_terminal.dxf")
        self.create_drawing(terminal_file, "A4")
        draw_methods = {
            "faston": self.draw_faston_terminal,
            "power_insert": self.draw_power_insert_terminal,
            "crimp": self.draw_crimp_terminal,
            "spring_contact": self.draw_spring_contact_terminal,
            "idc": self.draw_idc_terminal,
        }
        method = draw_methods.get(terminal_type, self.draw_faston_terminal)
        method(config.get("terminal_config", {}))
        results["terminal_detail"] = self.save_dxf(terminal_file)

        # 6. BOM清单
        bom = self.generate_bom(config.get("die_config", {}))
        bom_file = os.path.join(output_dir, f"{terminal_type}_bom.txt")
        with open(bom_file, 'w', encoding='utf-8') as f:
            f.write("端子模具BOM清单\n")
            f.write("=" * 90 + "\n")
            f.write(f"{'序号':<6}{'名称':<15}{'规格':<35}{'材质':<12}{'数量':<6}{'备注':<15}\n")
            f.write("-" * 90 + "\n")
            for item in bom:
                f.write(f"{item['序号']:<6}{item['名称']:<15}{item['规格']:<35}{item['材质']:<12}{item['数量']:<6}{item['备注']:<15}\n")
        results["bom_file"] = bom_file

        # 7. 审核报告
        audit_result = self.audit_drawing(config.get("strip_layout", {}))
        audit_file = os.path.join(output_dir, f"{terminal_type}_audit_report.txt")
        with open(audit_file, 'w', encoding='utf-8') as f:
            f.write("图纸审核报告\n")
            f.write("=" * 90 + "\n")
            f.write(f"审核状态: {audit_result['status']}\n")
            f.write(f"问题数量: {audit_result['total_issues']}\n")
            f.write(f"警告数量: {audit_result['total_warnings']}\n")
            f.write(f"建议数量: {audit_result['total_recommendations']}\n")
            f.write("\n【问题列表】\n")
            for issue in audit_result["issues"]:
                f.write(f"  [{issue['level']}] {issue['message']}: {issue['detail']}\n")
                f.write(f"    建议: {issue['suggestion']}\n")
            f.write("\n【警告列表】\n")
            for warn in audit_result["warnings"]:
                f.write(f"  [{warn['level']}] {warn['message']}: {warn['detail']}\n")
                f.write(f"    建议: {warn['suggestion']}\n")
            f.write("\n【建议列表】\n")
            for rec in audit_result["recommendations"]:
                f.write(f"  [{rec['level']}] {rec['message']}: {rec['detail']}\n")
                f.write(f"    建议: {rec['suggestion']}\n")
        results["audit_report"] = audit_file

        return {
            "generated_files": results,
            "terminal_type": terminal_type,
            "audit_status": audit_result["status"]
        }

    # ========================================================================
    # 文件操作
    # ========================================================================
    def save_dxf(self, filename: str = None) -> str:
        """保存为DXF文件"""
        if self._doc is None:
            raise ValueError("没有可保存的图纸，请先调用create_drawing()")
        save_path = filename or self._current_file or "terminal_output.dxf"
        if not save_path.lower().endswith('.dxf'):
            save_path += '.dxf'
        self._doc.saveas(save_path)
        return os.path.abspath(save_path)

    def generate_strip_dxf(self, layout_data: dict, filename: str = None) -> str:
        """生成料带DXF文件"""
        self.create_drawing(filename, "A3")
        self.draw_strip_layout(layout_data)
        return self.save_dxf(filename)

    def generate_die_assembly_dxf(self, die_config: dict, filename: str = None) -> str:
        """生成模具装配图DXF"""
        self.create_drawing(filename, "A3")
        self.draw_die_assembly(die_config)
        return self.save_dxf(filename)