# -*- coding: utf-8 -*-
"""DXF 2D 轮廓 → 3D STL 拉伸体生成器

从 DXF 图纸中提取外层封闭轮廓（LWPOLYLINE），沿 Z 轴拉伸生成 3D 实体。
支持导出为 STL (ASCII) 格式，可被 Three.js 前端渲染或 3D 打印。

用法:
  from backend.drawing_tools.dxf_to_3d import DxfTo3D
  result = DxfTo3D.extrude(dxf_path, thickness=1.0)
  # result["stl_path"]  -> 生成的 STL 文件路径
  # result["stl_url"]   -> 可下载 URL
"""

from __future__ import annotations

import math
import os
import re
from typing import Optional

from core.logger import logger


class DxfTo3D:
    """DXF 2D 轮廓 → 3D 拉伸体"""

    # 输出目录
    _OUTPUT_SUBDIR = "exports/3d"

    # 默认拉伸厚度，根据图纸类型推断
    TYPE_THICKNESS_MAP = {
        "插片": 0.5,
        "锁扣": 0.5,
        "地环": 0.8,
        "端子": 0.4,
        "冲针": 3.0,
        "折弯": 0.5,
        "商标": 0.3,
    }

    @classmethod
    def extrude(cls, dxf_path: str, thickness: Optional[float] = None,
                output_dir: Optional[str] = None) -> dict:
        """从 DXF 提取轮廓并拉伸为 3D STL

        Args:
            dxf_path: DXF 文件路径
            thickness: 拉伸厚度（mm），None 则根据文件名自动推断
            output_dir: 输出目录，默认 _data/exports/3d/

        Returns:
            dict: { stl_path, stl_url, name, bounding_box, facet_count, success }
        """
        if not os.path.exists(dxf_path):
            return {"success": False, "error": "DXF 文件不存在"}

        base = os.path.splitext(os.path.basename(dxf_path))[0]
        safe = re.sub(r'[<>:"/\\|?*]', '_', base)

        # 推断厚度
        if thickness is None:
            thickness = cls._infer_thickness(base)

        if output_dir is None:
            from core.app_paths import get_app_root
            output_dir = os.path.join(get_app_root(), "_data", cls._OUTPUT_SUBDIR)
        os.makedirs(output_dir, exist_ok=True)

        stl_path = os.path.join(output_dir, f"{safe}_3d.stl")

        try:
            import ezdxf
            from ezdxf import bbox as ezbbox

            doc = ezdxf.readfile(dxf_path)
            msp = doc.modelspace()

            # 提取封闭轮廓
            outlines = cls._extract_outlines(msp)
            if not outlines:
                return {"success": False, "error": "未找到封闭轮廓", "name": base}

            # 计算包围盒
            all_xs = [p[0] for poly in outlines for p in poly]
            all_ys = [p[1] for poly in outlines for p in poly]
            min_x, max_x = min(all_xs), max(all_xs)
            min_y, max_y = min(all_ys), max(all_ys)
            cw = max_x - min_x or 1
            ch = max_y - min_y or 1

            # 生成 STL
            cls._write_stl(stl_path, outlines, thickness, base)

            # 计算三角面片数
            facet_count = 0
            for poly in outlines:
                n = len(poly)
                facet_count += n * 2  # 上下底面
                facet_count += n * 4  # 侧面（每个线段2个三角，每边2个）

            # 生成 URL
            from core.app_paths import get_app_root
            root = get_app_root()
            rel = os.path.relpath(stl_path, root)
            stl_url = f"/api/file/{rel.replace(os.sep, '/')}"

            return {
                "success": True,
                "stl_path": stl_path,
                "stl_url": stl_url,
                "name": safe,
                "thickness": thickness,
                "bounding_box": {
                    "width": round(cw, 2),
                    "height": round(ch, 2),
                    "depth": thickness,
                },
                "facet_count": facet_count,
                "outline_count": len(outlines),
                "file_size": os.path.getsize(stl_path) if os.path.exists(stl_path) else 0,
            }

        except Exception as e:
            logger.exception(f"DXF 转 3D 失败: {dxf_path}")
            return {"success": False, "error": str(e)[:200], "name": base}

    @classmethod
    def _extract_outlines(cls, msp) -> list[list[tuple[float, float]]]:
        """从模型空间提取所有闭合的 2D 轮廓

        优先使用封闭 LWPOLYLINE，其次尝试 CIRCLE 转为多边形。

        Returns:
            [[(x, y), ...], ...] 每个轮廓是顺时针/逆时针点列表
        """
        outlines: list[list[tuple[float, float]]] = []

        for e in msp:
            try:
                etype = e.dxftype()
                if etype == "LWPOLYLINE" and e.closed:
                    pts = [(p[0], p[1]) for p in e.get_points()]
                    if len(pts) >= 3:
                        # 简化：去除冗余共线点
                        simplified = cls._simplify_polyline(pts)
                        if len(simplified) >= 3:
                            outlines.append(simplified)

                elif etype == "CIRCLE":
                    c = e.dxf.center
                    r = e.dxf.radius
                    if r > 0.5:
                        # 圆转多边形（36 段）
                        n = 36
                        pts = []
                        for i in range(n):
                            a = 2 * math.pi * i / n
                            pts.append((c.x + r * math.cos(a), c.y + r * math.sin(a)))
                        outlines.append(pts)

            except Exception:
                continue

        # 按轮廓面积降序排序（最大轮廓最可能是外轮廓）
        outlines.sort(key=lambda p: cls._polygon_area(p), reverse=True)
        return outlines

    @staticmethod
    def _polygon_area(pts: list[tuple[float, float]]) -> float:
        """计算多边形面积（鞋带公式）"""
        n = len(pts)
        if n < 3:
            return 0.0
        area = 0.0
        for i in range(n):
            j = (i + 1) % n
            area += pts[i][0] * pts[j][1]
            area -= pts[j][0] * pts[i][1]
        return abs(area) / 2.0

    @staticmethod
    def _simplify_polyline(pts: list[tuple[float, float]],
                           min_dist: float = 0.01) -> list[tuple[float, float]]:
        """去除共线冗余点（Ramer-Douglas-Peucker 简化版）"""
        if len(pts) < 3:
            return pts
        result = [pts[0]]
        for i in range(1, len(pts) - 1):
            x1, y1 = pts[i - 1]
            x2, y2 = pts[i]
            x3, y3 = pts[i + 1]
            # 叉积判断是否共线
            cross = abs((x2 - x1) * (y3 - y2) - (y2 - y1) * (x3 - x2))
            if cross > min_dist:
                result.append(pts[i])
        result.append(pts[-1])
        return result

    @staticmethod
    def _infer_thickness(name: str) -> float:
        """根据文件名推断合理的拉伸厚度"""
        for kw, thick in DxfTo3D.TYPE_THICKNESS_MAP.items():
            if kw in name:
                return thick
        return 0.5

    @classmethod
    def _write_stl(cls, stl_path: str, outlines: list[list[tuple[float, float]]],
                   thickness: float, name: str) -> None:
        """将封闭轮廓拉伸为 ASCII STL"""
        h = thickness / 2  # 半高，居中

        lines = [f"solid dxf_{name}"]

        for poly in outlines:
            n = len(poly)
            # 三角化：以多边形第一个点为扇形中心，将多边形划分为 n-2 个三角形
            # 上底面（z = +h）
            for i in range(1, n - 1):
                v0 = (poly[0][0], poly[0][1], h)
                v1 = (poly[i][0], poly[i][1], h)
                v2 = (poly[i + 1][0], poly[i + 1][1], h)
                cls._add_triangle(lines, v0, v1, v2)
            # 下底面（z = -h，法线向下）
            for i in range(1, n - 1):
                v0 = (poly[0][0], poly[0][1], -h)
                v1 = (poly[i + 1][0], poly[i + 1][1], -h)
                v2 = (poly[i][0], poly[i][1], -h)
                cls._add_triangle(lines, v0, v1, v2)
            # 侧面（每个线段两个三角）
            for i in range(n):
                j = (i + 1) % n
                x1, y1 = poly[i]
                x2, y2 = poly[j]
                cls._add_quad(lines,
                              (x1, y1, -h), (x2, y2, -h),
                              (x2, y2, h), (x1, y1, h))

        lines.append("endsolid dxf_" + name)

        with open(stl_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

    @staticmethod
    def _add_triangle(lines: list, v0: tuple, v1: tuple, v2: tuple) -> None:
        """添加一个三角面片"""
        # 法线计算
        ux, uy, uz = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
        vx, vy, vz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        length = math.sqrt(nx * nx + ny * ny + nz * nz) or 1
        nx, ny, nz = nx / length, ny / length, nz / length

        lines.append(f"  facet normal {nx:.6f} {ny:.6f} {nz:.6f}")
        lines.append("    outer loop")
        for v in (v0, v1, v2):
            lines.append(f"      vertex {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}")
        lines.append("    endloop")
        lines.append("  endfacet")

    @staticmethod
    def _add_quad(lines: list, v0: tuple, v1: tuple, v2: tuple, v3: tuple) -> None:
        """四边形 → 2 个三角形"""
        DxfTo3D._add_triangle(lines, v0, v1, v2)
        DxfTo3D._add_triangle(lines, v0, v2, v3)