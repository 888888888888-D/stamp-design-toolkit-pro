"""3D 模型导出器

支持导出为 STL (ASCII)、OBJ、Three.js JSON 场景格式。
纯 Python 实现，不依赖第三方库。
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any


class Stamping3DExporter:
    """3D 模型导出器"""

    def __init__(self, assembly: dict | None = None):
        self.assembly = assembly or {}
        self.components = self.assembly.get("components", [])

    # ------------------------------------------------------------------
    # STL 导出
    # ------------------------------------------------------------------
    def export_stl(self, output_path: str) -> dict:
        """导出为 ASCII STL 格式

        STL 只支持三角面片，所有几何体都需要三角化。
        """
        lines = ["solid stamping_die"]

        for comp in self.components:
            name = comp.get("name", "component")
            shape = comp.get("shape", "box")
            pos = comp.get("position", {"x": 0, "y": 0, "z": 0})
            dims = comp.get("dimensions", {})

            if shape == "box":
                self._box_to_stl_facets(lines, name, pos, dims)
            elif shape == "cylinder":
                self._cylinder_to_stl_facets(lines, name, pos, dims, segments=24)
            elif shape == "tube":
                self._tube_to_stl_facets(lines, name, pos, dims, segments=24)

        lines.append("endsolid stamping_die")

        content = "\n".join(lines)
        self._write_file(output_path, content)

        return {
            "format": "stl",
            "path": output_path,
            "size_bytes": len(content.encode("utf-8")),
            "facet_count": content.count("facet normal"),
        }

    def _box_to_stl_facets(self, lines: list, name: str, pos: dict, dims: dict) -> None:
        """长方体 → 12 个三角面片"""
        w = dims.get("width", dims.get("length", 100)) / 2
        h = dims.get("height", dims.get("thickness", 20)) / 2
        d = dims.get("depth", 100) / 2
        cx, cy, cz = pos["x"], pos["y"], pos["z"]

        # 8 个顶点
        v = [
            (cx - w, cy - h, cz - d), (cx + w, cy - h, cz - d),
            (cx + w, cy + h, cz - d), (cx - w, cy + h, cz - d),
            (cx - w, cy - h, cz + d), (cx + w, cy - h, cz + d),
            (cx + w, cy + h, cz + d), (cx - w, cy + h, cz + d),
        ]
        # 6 个面，每面 2 个三角形
        faces = [
            (0, 1, 2, 3),  # back
            (5, 4, 7, 6),  # front
            (4, 0, 3, 7),  # left
            (1, 5, 6, 2),  # right
            (3, 2, 6, 7),  # top
            (4, 5, 1, 0),  # bottom
        ]
        for face in faces:
            self._add_stl_quad(lines, v[face[0]], v[face[1]], v[face[2]], v[face[3]])

    def _cylinder_to_stl_facets(self, lines: list, name: str, pos: dict, dims: dict, segments: int = 24) -> None:
        """圆柱体 → 三角面片"""
        r = dims.get("diameter", 10) / 2
        h = dims.get("height", dims.get("length", 50)) / 2
        cx, cy, cz = pos["x"], pos["y"], pos["z"]

        # 顶面和底面圆
        top_circle = [(cx + r * math.cos(2 * math.pi * i / segments), cy + h,
                       cz + r * math.sin(2 * math.pi * i / segments)) for i in range(segments)]
        bot_circle = [(cx + r * math.cos(2 * math.pi * i / segments), cy - h,
                       cz + r * math.sin(2 * math.pi * i / segments)) for i in range(segments)]

        # 侧面
        for i in range(segments):
            j = (i + 1) % segments
            self._add_stl_quad(lines, bot_circle[i], bot_circle[j], top_circle[j], top_circle[i])

        # 顶面（扇形）
        top_center = (cx, cy + h, cz)
        for i in range(segments):
            j = (i + 1) % segments
            self._add_stl_triangle(lines, top_center, top_circle[i], top_circle[j])

        # 底面
        bot_center = (cx, cy - h, cz)
        for i in range(segments):
            j = (i + 1) % segments
            self._add_stl_triangle(lines, bot_center, bot_circle[j], bot_circle[i])

    def _tube_to_stl_facets(self, lines: list, name: str, pos: dict, dims: dict, segments: int = 24) -> None:
        """圆管 → 三角面片（外圆柱 + 内圆柱 + 两个圆环面）"""
        r_outer = dims.get("diameter", 30) / 2
        r_inner = dims.get("inner_diameter", 20) / 2
        h = dims.get("height", dims.get("length", 50)) / 2
        cx, cy, cz = pos["x"], pos["y"], pos["z"]

        # 外圆
        top_outer = [(cx + r_outer * math.cos(2 * math.pi * i / segments), cy + h,
                      cz + r_outer * math.sin(2 * math.pi * i / segments)) for i in range(segments)]
        bot_outer = [(cx + r_outer * math.cos(2 * math.pi * i / segments), cy - h,
                      cz + r_outer * math.sin(2 * math.pi * i / segments)) for i in range(segments)]
        # 内圆
        top_inner = [(cx + r_inner * math.cos(2 * math.pi * i / segments), cy + h,
                      cz + r_inner * math.sin(2 * math.pi * i / segments)) for i in range(segments)]
        bot_inner = [(cx + r_inner * math.cos(2 * math.pi * i / segments), cy - h,
                      cz + r_inner * math.sin(2 * math.pi * i / segments)) for i in range(segments)]

        # 外侧面
        for i in range(segments):
            j = (i + 1) % segments
            self._add_stl_quad(lines, bot_outer[i], bot_outer[j], top_outer[j], top_outer[i])
        # 内侧面（法线向内）
        for i in range(segments):
            j = (i + 1) % segments
            self._add_stl_quad(lines, top_inner[i], top_inner[j], bot_inner[j], bot_inner[i])
        # 顶面圆环
        for i in range(segments):
            j = (i + 1) % segments
            self._add_stl_quad(lines, top_outer[i], top_outer[j], top_inner[j], top_inner[i])
        # 底面圆环
        for i in range(segments):
            j = (i + 1) % segments
            self._add_stl_quad(lines, bot_inner[i], bot_inner[j], bot_outer[j], bot_outer[i])

    def _add_stl_triangle(self, lines: list, v1: tuple, v2: tuple, v3: tuple) -> None:
        """添加一个 STL 三角面片"""
        # 计算法线
        nx = (v2[1] - v1[1]) * (v3[2] - v1[2]) - (v2[2] - v1[2]) * (v3[1] - v1[1])
        ny = (v2[2] - v1[2]) * (v3[0] - v1[0]) - (v2[0] - v1[0]) * (v3[2] - v1[2])
        nz = (v2[0] - v1[0]) * (v3[1] - v1[1]) - (v2[1] - v1[1]) * (v3[0] - v1[0])
        length = math.sqrt(nx * nx + ny * ny + nz * nz) or 1
        nx, ny, nz = nx / length, ny / length, nz / length

        lines.append(f"  facet normal {nx:.6f} {ny:.6f} {nz:.6f}")
        lines.append("    outer loop")
        lines.append(f"      vertex {v1[0]:.6f} {v1[1]:.6f} {v1[2]:.6f}")
        lines.append(f"      vertex {v2[0]:.6f} {v2[1]:.6f} {v2[2]:.6f}")
        lines.append(f"      vertex {v3[0]:.6f} {v3[1]:.6f} {v3[2]:.6f}")
        lines.append("    endloop")
        lines.append("  endfacet")

    def _add_stl_quad(self, lines: list, v1: tuple, v2: tuple, v3: tuple, v4: tuple) -> None:
        """四边形 → 2 个三角形"""
        self._add_stl_triangle(lines, v1, v2, v3)
        self._add_stl_triangle(lines, v1, v3, v4)

    # ------------------------------------------------------------------
    # OBJ 导出
    # ------------------------------------------------------------------
    def export_obj(self, output_path: str) -> dict:
        """导出为 OBJ 格式（带材质）"""
        vertices = []
        faces = []
        vertex_offset = 1

        for comp in self.components:
            shape = comp.get("shape", "box")
            pos = comp.get("position", {"x": 0, "y": 0, "z": 0})
            dims = comp.get("dimensions", {})
            color = comp.get("color", 0x888888)
            name = comp.get("name", "component").replace(" ", "_")

            if shape == "box":
                offset = self._box_obj(vertices, faces, pos, dims, vertex_offset, name, color)
            elif shape == "cylinder":
                offset = self._cylinder_obj(vertices, faces, pos, dims, vertex_offset, name, color, segments=16)
            elif shape == "tube":
                offset = self._tube_obj(vertices, faces, pos, dims, vertex_offset, name, color, segments=16)
            else:
                continue
            vertex_offset += offset

        # 材质文件
        mtl_path = output_path.replace(".obj", ".mtl")
        mtl_lines = []
        used_colors = set()
        for comp in self.components:
            c = comp.get("color", 0x888888)
            if c not in used_colors:
                used_colors.add(c)
                r = ((c >> 16) & 0xFF) / 255
                g = ((c >> 8) & 0xFF) / 255
                b = (c & 0xFF) / 255
                mtl_lines.append(f"newmtl mat_{c:06x}")
                mtl_lines.append(f"Kd {r:.4f} {g:.4f} {b:.4f}")
                mtl_lines.append(f"Ka {r*0.3:.4f} {g*0.3:.4f} {b*0.3:.4f}")
                mtl_lines.append("Ks 0.2 0.2 0.2")
                mtl_lines.append("Ns 32")
                mtl_lines.append("")
        self._write_file(mtl_path, "\n".join(mtl_lines))

        # OBJ 文件
        obj_lines = [f"mtllib {os.path.basename(mtl_path)}", ""]
        for v in vertices:
            obj_lines.append(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}")
        obj_lines.append("")
        for f in faces:
            if isinstance(f, str):
                obj_lines.append(f)
            else:
                obj_lines.append(f"f {' '.join(str(x) for x in f)}")

        content = "\n".join(obj_lines)
        self._write_file(output_path, content)

        return {
            "format": "obj",
            "path": output_path,
            "mtl_path": mtl_path,
            "size_bytes": len(content.encode("utf-8")),
            "vertex_count": len(vertices),
            "face_count": len([f for f in faces if not isinstance(f, str)]),
        }

    def _box_obj(self, vertices, faces, pos, dims, offset, name, color):
        w = dims.get("width", 100) / 2
        h = dims.get("height", 20) / 2
        d = dims.get("depth", 100) / 2
        cx, cy, cz = pos["x"], pos["y"], pos["z"]

        verts = [
            (cx - w, cy - h, cz - d), (cx + w, cy - h, cz - d),
            (cx + w, cy + h, cz - d), (cx - w, cy + h, cz - d),
            (cx - w, cy - h, cz + d), (cx + w, cy - h, cz + d),
            (cx + w, cy + h, cz + d), (cx - w, cy + h, cz + d),
        ]
        vertices.extend(verts)
        faces.append(f"o {name}")
        faces.append(f"usemtl mat_{color:06x}")
        face_indices = [
            (1, 2, 3, 4), (5, 8, 7, 6), (1, 4, 8, 5),
            (2, 6, 7, 3), (4, 3, 7, 8), (1, 5, 6, 2),
        ]
        for fi in face_indices:
            faces.append(tuple(x + offset - 1 for x in fi))
        return 8

    def _cylinder_obj(self, vertices, faces, pos, dims, offset, name, color, segments=16):
        r = dims.get("diameter", 10) / 2
        h = dims.get("height", 50) / 2
        cx, cy, cz = pos["x"], pos["y"], pos["z"]

        top = [(cx + r * math.cos(2 * math.pi * i / segments), cy + h,
                cz + r * math.sin(2 * math.pi * i / segments)) for i in range(segments)]
        bot = [(cx + r * math.cos(2 * math.pi * i / segments), cy - h,
                cz + r * math.sin(2 * math.pi * i / segments)) for i in range(segments)]
        vertices.extend(top + bot)
        faces.append(f"o {name}")
        faces.append(f"usemtl mat_{color:06x}")
        for i in range(segments):
            j = (i + 1) % segments
            faces.append((offset + i, offset + j, offset + segments + j, offset + segments + i))
        # 顶面
        top_center_idx = len(vertices) + offset
        vertices.append((cx, cy + h, cz))
        for i in range(segments):
            j = (i + 1) % segments
            faces.append((top_center_idx, offset + i, offset + j))
        # 底面
        bot_center_idx = len(vertices) + offset
        vertices.append((cx, cy - h, cz))
        for i in range(segments):
            j = (i + 1) % segments
            faces.append((bot_center_idx, offset + segments + j, offset + segments + i))
        return segments * 2 + 2

    def _tube_obj(self, vertices, faces, pos, dims, offset, name, color, segments=16):
        r_out = dims.get("diameter", 30) / 2
        r_in = dims.get("inner_diameter", 20) / 2
        h = dims.get("height", 50) / 2
        cx, cy, cz = pos["x"], pos["y"], pos["z"]

        top_out = [(cx + r_out * math.cos(2 * math.pi * i / segments), cy + h,
                    cz + r_out * math.sin(2 * math.pi * i / segments)) for i in range(segments)]
        bot_out = [(cx + r_out * math.cos(2 * math.pi * i / segments), cy - h,
                    cz + r_out * math.sin(2 * math.pi * i / segments)) for i in range(segments)]
        top_in = [(cx + r_in * math.cos(2 * math.pi * i / segments), cy + h,
                   cz + r_in * math.sin(2 * math.pi * i / segments)) for i in range(segments)]
        bot_in = [(cx + r_in * math.cos(2 * math.pi * i / segments), cy - h,
                   cz + r_in * math.sin(2 * math.pi * i / segments)) for i in range(segments)]

        vertices.extend(top_out + bot_out + top_in + bot_in)
        faces.append(f"o {name}")
        faces.append(f"usemtl mat_{color:06x}")
        base = offset
        for i in range(segments):
            j = (i + 1) % segments
            # 外侧面
            faces.append((base + i, base + j, base + segments + j, base + segments + i))
            # 内侧面
            faces.append((base + 2 * segments + i, base + 2 * segments + segments + j,
                          base + 2 * segments + j, base + 2 * segments + segments + i))
            # 顶面
            faces.append((base + i, base + 2 * segments + j, base + 2 * segments + i))
            faces.append((base + i, base + j, base + 2 * segments + j))
            # 底面
            faces.append((base + segments + i, base + 2 * segments + segments + i,
                          base + 2 * segments + segments + j))
            faces.append((base + segments + i, base + 2 * segments + segments + j, base + segments + j))
        return segments * 4

    # ------------------------------------------------------------------
    # Three.js JSON 场景导出
    # ------------------------------------------------------------------
    def export_threejs_scene(self, output_path: str) -> dict:
        """导出为 Three.js JSON 场景格式（可直接被前端加载）"""
        scene = {
            "metadata": {
                "version": 4.5,
                "type": "Object",
                "generator": "Stamping3DExporter",
            },
            "object": {
                "type": "Scene",
                "children": [],
            },
        }

        for comp in self.components:
            obj = self._component_to_threejs(comp)
            if obj:
                scene["object"]["children"].append(obj)

        content = json.dumps(scene, ensure_ascii=False, indent=2)
        self._write_file(output_path, content)

        return {
            "format": "threejs_scene",
            "path": output_path,
            "size_bytes": len(content.encode("utf-8")),
            "object_count": len(scene["object"]["children"]),
        }

    def _component_to_threejs(self, comp: dict) -> dict | None:
        shape = comp.get("shape", "box")
        pos = comp.get("position", {"x": 0, "y": 0, "z": 0})
        dims = comp.get("dimensions", {})
        color = comp.get("color", 0x888888)

        geometry = None
        if shape == "box":
            geometry = {
                "type": "BoxGeometry",
                "width": dims.get("width", 100),
                "height": dims.get("height", 20),
                "depth": dims.get("depth", 100),
            }
        elif shape == "cylinder":
            geometry = {
                "type": "CylinderGeometry",
                "radiusTop": dims.get("diameter", 10) / 2,
                "radiusBottom": dims.get("diameter", 10) / 2,
                "height": dims.get("height", 50),
                "radialSegments": 24,
            }
        elif shape == "tube":
            geometry = {
                "type": "CylinderGeometry",
                "radiusTop": dims.get("diameter", 30) / 2,
                "radiusBottom": dims.get("diameter", 30) / 2,
                "height": dims.get("height", 50),
                "radialSegments": 24,
                "note": "圆管，需前端用 CSG 挖内孔",
                "innerRadius": dims.get("inner_diameter", 20) / 2,
            }
        else:
            return None

        return {
            "type": "Mesh",
            "name": comp.get("name", ""),
            "geometry": geometry,
            "material": {
                "type": "MeshPhysicalMaterial",
                "color": color,
                "metalness": 0.4,
                "roughness": 0.5,
            },
            "position": [pos["x"], pos["y"], pos["z"]],
            "rotation": [0, 0, 0],
            "scale": [1, 1, 1],
            "userData": {
                "material": comp.get("material", ""),
                "hardness": comp.get("hardness", ""),
                "weight": comp.get("weight", 0),
                "group": comp.get("group", ""),
                "notes": comp.get("notes", ""),
            },
        }

    # ------------------------------------------------------------------
    # 通用导出
    # ------------------------------------------------------------------
    def export(self, format_type: str, output_dir: str, filename: str = "stamping_die") -> dict:
        """通用导出入口

        Args:
            format_type: stl / obj / threejs / json
            output_dir: 输出目录
            filename: 文件名（不含扩展名）
        """
        os.makedirs(output_dir, exist_ok=True)
        format_type = format_type.lower()

        if format_type == "stl":
            path = os.path.join(output_dir, f"{filename}.stl")
            return self.export_stl(path)
        elif format_type == "obj":
            path = os.path.join(output_dir, f"{filename}.obj")
            return self.export_obj(path)
        elif format_type in ("threejs", "three", "json"):
            path = os.path.join(output_dir, f"{filename}.json")
            return self.export_threejs_scene(path)
        else:
            raise ValueError(f"不支持的导出格式: {format_type}，支持: stl, obj, threejs")

    def _write_file(self, path: str, content: str) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(content, encoding="utf-8")
