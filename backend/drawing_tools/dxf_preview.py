# -*- coding: utf-8 -*-
"""DXF/DWG 图纸 → SVG 预览生成器

从 DXF 图纸中提取可见 2D 几何轮廓，渲染为轻量 SVG 预览图。
缓存生成的 SVG 文件，避免重复计算。

依赖:
  - ezdxf: 读取 DXF 文件

用法:
  from backend.drawing_tools.dxf_preview import DxfPreviewGenerator
  svg_path = DxfPreviewGenerator.generate(dxf_file_path)
"""

from __future__ import annotations

import math
import os
import re
from typing import Optional

from core.logger import logger


# ---- SVG 样式常量 ----
_SVG_STYLES = """
  .dxf-bg { fill: #0d1117; }
  .dxf-line { stroke: #58a6ff; stroke-width: 0.5; fill: none; }
  .dxf-arc { stroke: #58a6ff; stroke-width: 0.5; fill: none; }
  .dxf-circle { stroke: #58a6ff; stroke-width: 0.5; fill: none; }
  .dxf-lwpolyline { stroke: #58a6ff; stroke-width: 0.5; fill: none; }
  .dxf-polyline { stroke: #58a6ff; stroke-width: 0.5; fill: none; }
  .dxf-spline { stroke: #58a6ff; stroke-width: 0.5; fill: none; }
  .dxf-ellipse { stroke: #58a6ff; stroke-width: 0.5; fill: none; }
  .dxf-text { fill: #8b949e; font-family: monospace; font-size: 3px; }
  .dxf-dim { stroke: #f0883e; stroke-width: 0.3; fill: none; }
  .dxf-dim-text { fill: #f0883e; font-family: monospace; font-size: 2.5px; }
  .dxf-hatch { fill: rgba(88,166,255,0.08); stroke: none; }
  .dxf-center { stroke: #484f58; stroke-width: 0.2; stroke-dasharray: 2,2; fill: none; }
  .dxf-hidden { stroke: #484f58; stroke-width: 0.2; stroke-dasharray: 1,2; fill: none; }
"""


class DxfPreviewGenerator:
    """DXF 预览生成器：将 DXF 2D 几何转 SVG"""

    # 缓存目录名
    _CACHE_SUBDIR = "_previews"

    @classmethod
    def generate(cls, dxf_path: str, force: bool = False) -> Optional[str]:
        """生成或返回缓存的 SVG 预览路径

        Args:
            dxf_path: DXF 文件绝对路径
            force: 强制重新生成

        Returns:
            SVG 文件路径，失败返回 None
        """
        if not os.path.exists(dxf_path):
            return None

        # 缓存路径
        cache_dir = os.path.join(os.path.dirname(dxf_path), cls._CACHE_SUBDIR)
        os.makedirs(cache_dir, exist_ok=True)
        base = os.path.splitext(os.path.basename(dxf_path))[0]
        # 清理文件名中的非法字符
        safe = re.sub(r'[<>:"/\\|?*]', '_', base)
        svg_path = os.path.join(cache_dir, f"{safe}_preview.svg")

        if not force and os.path.exists(svg_path):
            return svg_path

        try:
            cls._render(dxf_path, svg_path)
            return svg_path if os.path.exists(svg_path) else None
        except Exception:
            logger.exception(f"DXF 预览生成失败: {dxf_path}")
            return None

    @classmethod
    def _render(cls, dxf_path: str, svg_path: str) -> None:
        import ezdxf
        from ezdxf import bbox as ezbbox

        doc = ezdxf.readfile(dxf_path)
        msp = doc.modelspace()

        # 计算包围盒
        try:
            extents = ezbbox.extents(msp, fast=True)
            if not extents.has_data:
                # 退化为只读 LINE 的包围盒
                xs, ys = [], []
                for e in msp:
                    if e.dxftype() == "LINE":
                        xs.extend([e.dxf.start.x, e.dxf.end.x])
                        ys.extend([e.dxf.start.y, e.dxf.end.y])
                if xs:
                    min_x, max_x = min(xs), max(xs)
                    min_y, max_y = min(ys), max(ys)
                else:
                    min_x = max_x = min_y = max_y = 0
            else:
                min_x, max_x = extents.extmin.x, extents.extmax.x
                min_y, max_y = extents.extmin.y, extents.extmax.y
        except Exception:
            min_x, max_x, min_y, max_y = 0, 100, 0, 100

        # 计算画布尺寸和边距
        dw = max_x - min_x or 100
        dh = max_y - min_y or 100
        margin = max(dw, dh) * 0.08
        view_w = dw + 2 * margin
        view_h = dh + 2 * margin
        # 保持比例
        svg_w = 800
        svg_h = int(svg_w * view_h / view_w) if view_w else 600
        # 缩放因子
        scale = svg_w / view_w

        # 偏移（使图纸居中）
        ox = min_x - margin
        oy = min_y - margin

        def tx(x: float) -> float:
            return (x - ox) * scale

        def ty(y: float) -> float:
            return svg_h - (y - oy) * scale  # SVG y 轴向下

        lines = []
        lines.append(f'<svg xmlns="http://www.w3.org/2000/svg" '
                      f'viewBox="0 0 {svg_w} {svg_h}" '
                      f'width="{svg_w}" height="{svg_h}">')
        lines.append(f'<style>{_SVG_STYLES}</style>')
        lines.append(f'<rect class="dxf-bg" width="{svg_w}" height="{svg_h}"/>')

        # 收集封闭路径用于填充
        closed_paths: list[list[tuple[float, float]]] = []

        for e in msp:
            try:
                etype = e.dxftype()
                if etype == "LINE":
                    x1, y1 = tx(e.dxf.start.x), ty(e.dxf.start.y)
                    x2, y2 = tx(e.dxf.end.x), ty(e.dxf.end.y)
                    cls_ = cls._line_class(e)
                    lines.append(f'  <line class="{cls_}" x1="{x1:.2f}" y1="{y1:.2f}" '
                                  f'x2="{x2:.2f}" y2="{y2:.2f}"/>')

                elif etype == "LWPOLYLINE":
                    pts = list(e.get_points())
                    if len(pts) < 2:
                        continue
                    d = cls._polyline_to_path(pts, tx, ty, e.closed)
                    closed = e.closed
                    cls_ = "dxf-lwpolyline"
                    if closed and len(pts) >= 3:
                        path_pts = [(tx(p[0]), ty(p[1])) for p in pts]
                        closed_paths.append(path_pts)
                    lines.append(f'  <path class="{cls_}" d="{d}"/>')

                elif etype == "POLYLINE":
                    pts = list(e.get_points())
                    if len(pts) < 2:
                        continue
                    d = cls._polyline_to_path(pts, tx, ty, e.is_closed)
                    lines.append(f'  <path class="dxf-polyline" d="{d}"/>')

                elif etype == "CIRCLE":
                    cx, cy = tx(e.dxf.center.x), ty(e.dxf.center.y)
                    r = e.dxf.radius * scale
                    if r > 0.5:
                        lines.append(f'  <circle class="dxf-circle" cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}"/>')

                elif etype == "ARC":
                    cx, cy = tx(e.dxf.center.x), ty(e.dxf.center.y)
                    r = e.dxf.radius * scale
                    sa, ea = math.degrees(e.dxf.start_angle), math.degrees(e.dxf.end_angle)
                    if r > 0.5:
                        large = 1 if (ea - sa) % 360 > 180 else 0
                        sx = cx + r * math.cos(math.radians(sa))
                        sy = cy - r * math.sin(math.radians(sa))
                        ex_ = cx + r * math.cos(math.radians(ea))
                        ey_ = cy - r * math.sin(math.radians(ea))
                        lines.append(f'  <path class="dxf-arc" d="M {sx:.2f} {sy:.2f} '
                                      f'A {r:.2f} {r:.2f} 0 {large} 0 {ex_:.2f} {ey_:.2f}"/>')

                elif etype == "ELLIPSE":
                    cx, cy = tx(e.dxf.center.x), ty(e.dxf.center.y)
                    rx = e.dxf.major_axis.length / 2 * scale
                    ry = e.dxf.ratio * rx
                    angle = math.degrees(math.atan2(e.dxf.major_axis.y, e.dxf.major_axis.x))
                    if rx > 0.5 and ry > 0.5:
                        lines.append(f'  <ellipse class="dxf-ellipse" cx="{cx:.2f}" cy="{cy:.2f}" '
                                      f'rx="{rx:.2f}" ry="{ry:.2f}" transform="rotate({angle:.1f} {cx:.2f} {cy:.2f})"/>')

                elif etype == "SPLINE":
                    ctrl = e.control_points
                    if len(ctrl) >= 2:
                        d = f"M {tx(ctrl[0].x):.2f} {ty(ctrl[0].y):.2f}"
                        # 用直线近似（简化）
                        for i in range(1, len(ctrl)):
                            d += f" L {tx(ctrl[i].x):.2f} {ty(ctrl[i].y):.2f}"
                        lines.append(f'  <path class="dxf-spline" d="{d}"/>')

                elif etype == "TEXT":
                    x, y = tx(e.dxf.insert.x), ty(e.dxf.insert.y)
                    text = e.dxf.text or ""
                    lines.append(f'  <text class="dxf-text" x="{x:.2f}" y="{y:.2f}">{cls._escape(text)}</text>')

                elif etype == "MTEXT":
                    x, y = tx(e.dxf.insert.x), ty(e.dxf.insert.y)
                    text = e.text or ""
                    lines.append(f'  <text class="dxf-text" x="{x:.2f}" y="{y:.2f}">{cls._escape(text[:50])}</text>')

                elif etype == "DIMENSION":
                    # 简化：只画两条引线和尺寸线
                    try:
                        def_pt = e.dxf.defpoint
                        text_mid = e.dxf.text_midpoint
                        if def_pt and text_mid:
                            x1, y1 = tx(def_pt.x), ty(def_pt.y)
                            x2, y2 = tx(text_mid.x), ty(text_mid.y)
                            lines.append(f'  <line class="dxf-dim" x1="{x1:.1f}" y1="{y1:.1f}" '
                                          f'x2="{x2:.1f}" y2="{y2:.1f}"/>')
                    except Exception:
                        pass

                elif etype == "HATCH":
                    # 填充区域 - 只画边界
                    for path in e.paths:
                        if hasattr(path, 'vertices') and len(path.vertices) > 2:
                            d = f"M {tx(path.vertices[0][0]):.2f} {ty(path.vertices[0][1]):.2f}"
                            for v in path.vertices[1:]:
                                d += f" L {tx(v[0]):.2f} {ty(v[1]):.2f}"
                            d += " Z"
                            lines.append(f'  <path class="dxf-hatch" d="{d}"/>')

                elif etype == "INSERT":
                    # 块引用 - 简化处理：只画一个矩形占位
                    x, y = tx(e.dxf.insert.x), ty(e.dxf.insert.y)
                    s = 10
                    lines.append(f'  <rect class="dxf-hidden" x="{x-s:.1f}" y="{y-s:.1f}" '
                                  f'width="{2*s}" height="{2*s}"/>')

            except Exception:
                continue

        # 封闭 LWPOLYLINE 填充（最外层轮廓）
        if closed_paths:
            for pts in closed_paths:
                d = f"M {pts[0][0]:.2f} {pts[0][1]:.2f}"
                for p in pts[1:]:
                    d += f" L {p[0]:.2f} {p[1]:.2f}"
                d += " Z"
                lines.append(f'  <path class="dxf-hatch" d="{d}"/>')

        lines.append("</svg>")
        with open(svg_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

    @classmethod
    def _line_class(cls, e) -> str:
        """根据图层名推断线条用途"""
        layer = (e.dxf.layer or "").lower()
        if any(k in layer for k in ("dim", "尺寸", "标注")):
            return "dxf-dim"
        if any(k in layer for k in ("center", "中心", "中心线", "axis")):
            return "dxf-center"
        if any(k in layer for k in ("hidden", "隐藏", "虚线")):
            return "dxf-hidden"
        if any(k in layer for k in ("hatch", "填充", "剖面")):
            return "dxf-hatch"
        return "dxf-line"

    @classmethod
    def _polyline_to_path(cls, pts: list, tx, ty, closed: bool) -> str:
        """LWPOLYLINE 点集 → SVG path d 字符串"""
        if not pts:
            return ""
        # 支持多段线弧段（bulge）
        d = f"M {tx(pts[0][0]):.2f} {ty(pts[0][1]):.2f}"
        for i in range(1, len(pts)):
            x1, y1 = pts[i - 1][0], pts[i - 1][1]
            x2, y2 = pts[i][0], pts[i][1]
            bulge = pts[i - 1][3] if len(pts[i - 1]) >= 4 else 0
            if abs(bulge) > 1e-10:
                # 弧段
                chord = math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2) / 2
                sagitta = bulge * chord
                r = abs((chord ** 2 + sagitta ** 2) / (2 * sagitta)) if abs(sagitta) > 1e-10 else chord
                # 简化为直线
                d += f" L {tx(x2):.2f} {ty(y2):.2f}"
            else:
                d += f" L {tx(x2):.2f} {ty(y2):.2f}"
        if closed:
            d += " Z"
        return d

    @staticmethod
    def _escape(text: str) -> str:
        """转义 XML 特殊字符"""
        return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")