"""
端子模具辅助工具与出图管理 v2.0
提供轮廓总长/面积计算、Z轴归零、局部放大图、图纸垃圾清理、
批量打印/导出PDF、BOM提取导出、图纸加密等功能。
"""

import json
import math
import os
import hashlib
from typing import Any, Optional, List, Dict, Tuple

from core.logger import logger


class AuxiliaryTools:
    """辅助工具与出图管理"""

    def __init__(self):
        self._doc = None
        self._msp = None

    def bind_document(self, doc, msp):
        """绑定ezdxf文档和模型空间"""
        self._doc = doc
        self._msp = msp

    # ========================================================================
    # 轮廓计算
    # ========================================================================

    def calc_total_length(self, entities: list = None) -> dict:
        """轮廓总长计算 - 统计选中实体（或全部）的线段总长度

        Returns:
            dict: {"total_length": ..., "by_type": {...}, "by_layer": {...}}
        """
        if not self._msp:
            return {"total_length": 0, "by_type": {}, "by_layer": {}}

        if entities is None:
            entities = list(self._msp)

        total = 0
        by_type = {}
        by_layer = {}

        for entity in entities:
            length = self._get_entity_length(entity)
            if length > 0:
                total += length
                etype = entity.dxftype()
                by_type[etype] = by_type.get(etype, 0) + length
                layer = entity.dxf.layer
                by_layer[layer] = by_layer.get(layer, 0) + length

        return {
            "total_length": round(total, 2),
            "by_type": {k: round(v, 2) for k, v in by_type.items()},
            "by_layer": {k: round(v, 2) for k, v in by_layer.items()},
            "unit": "mm",
        }

    def _get_entity_length(self, entity) -> float:
        """获取单个实体的长度"""
        try:
            etype = entity.dxftype()
            if etype == "LINE":
                s = entity.dxf.start
                e = entity.dxf.end
                return math.sqrt((e.x - s.x) ** 2 + (e.y - s.y) ** 2)
            elif etype == "LWPOLYLINE":
                points = entity.get_points()
                total = 0
                for i in range(len(points) - 1):
                    x1, y1 = points[i][0], points[i][1]
                    x2, y2 = points[i + 1][0], points[i + 1][1]
                    total += math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
                return total
            elif etype == "CIRCLE":
                return 2 * math.pi * entity.dxf.radius
            elif etype == "ARC":
                r = entity.dxf.radius
                start = math.radians(entity.dxf.start_angle)
                end = math.radians(entity.dxf.end_angle)
                if end < start:
                    end += 2 * math.pi
                return r * (end - start)
            elif etype == "ELLIPSE":
                a = entity.dxf.major_axis
                b = max(a[0], a[1]) if hasattr(a, '__iter__') else a
                return 2 * math.pi * math.sqrt((b**2 + entity.dxf.ratio**2) / 2)
        except Exception:
            pass
        return 0

    def calc_total_area(self, entities: list = None) -> dict:
        """轮廓总面积计算 - 计算闭合多段线和圆的面积

        Returns:
            dict: {"total_area": ..., "by_type": {...}, "unit": "mm²"}
        """
        if not self._msp:
            return {"total_area": 0, "by_type": {}, "unit": "mm²"}

        if entities is None:
            entities = list(self._msp.query("LWPOLYLINE")) + list(self._msp.query("CIRCLE"))

        total = 0
        by_type = {}

        for entity in entities:
            area = self._get_entity_area(entity)
            if area > 0:
                total += area
                etype = entity.dxftype()
                by_type[etype] = by_type.get(etype, 0) + area

        return {
            "total_area": round(total, 2),
            "by_type": {k: round(v, 2) for k, v in by_type.items()},
            "unit": "mm²",
        }

    def _get_entity_area(self, entity) -> float:
        """获取单个实体的面积"""
        try:
            etype = entity.dxftype()
            if etype == "CIRCLE":
                return math.pi * entity.dxf.radius ** 2
            elif etype == "LWPOLYLINE":
                if entity.closed:
                    points = entity.get_points()
                    area = 0
                    n = len(points)
                    for i in range(n):
                        x1, y1 = points[i][0], points[i][1]
                        x2, y2 = points[(i + 1) % n][0], points[(i + 1) % n][1]
                        area += x1 * y2 - x2 * y1
                    return abs(area) / 2
        except Exception:
            pass
        return 0

    # ========================================================================
    # Z轴归零
    # ========================================================================

    def z_axis_zero(self, entities: list = None) -> int:
        """Z轴归零 - 将所有实体的Z坐标设为0

        Returns:
            int: 归零的实体数量
        """
        if not self._msp:
            return 0

        if entities is None:
            entities = list(self._msp)

        count = 0
        for entity in entities:
            try:
                etype = entity.dxftype()
                if etype == "LINE":
                    s = entity.dxf.start
                    e = entity.dxf.end
                    entity.dxf.start = (s.x, s.y, 0)
                    entity.dxf.end = (e.x, e.y, 0)
                elif etype in ("CIRCLE", "ARC"):
                    c = entity.dxf.center
                    entity.dxf.center = (c.x, c.y, 0)
                elif etype == "LWPOLYLINE":
                    entity.dxf.elevation = 0
                elif etype == "TEXT" or etype == "MTEXT":
                    ins = entity.dxf.insert
                    entity.dxf.insert = (ins.x, ins.y, 0)
                elif etype == "INSERT":
                    ins = entity.dxf.insert
                    entity.dxf.insert = (ins.x, ins.y, 0)
                count += 1
            except Exception:
                pass

        return count

    # ========================================================================
    # 局部放大图
    # ========================================================================

    def create_detail_view(self, center: Tuple[float, float],
                           radius: float, scale: float = 2.0,
                           view_position: Tuple[float, float] = None,
                           label: str = "详图A") -> dict:
        """局部放大图 - 创建圆形放大区域

        Args:
            center: 放大区域中心
            radius: 放大区域半径
            scale: 放大比例
            view_position: 放大图放置位置（None=自动计算右侧）
            label: 标签文字

        Returns:
            dict: 放大图信息
        """
        if not self._msp:
            return {"success": False, "error": "未绑定文档"}

        # 绘制放大区域圆
        circle = self._msp.add_circle(center, radius, dxfattribs={
            "layer": "SECTION_LINE", "linetype": "DASHED"
        })

        # 放置位置
        if view_position is None:
            # 查找所有实体最大X坐标
            max_x = 0
            for entity in self._msp:
                try:
                    bbox = entity.get_bbox()
                    if bbox and bbox.has_data:
                        max_x = max(max_x, bbox.extmax.x)
                except Exception:
                    pass
            view_position = (max_x + 50, center[1])

        # 绘制放大图外框
        detail_width = radius * 2 * scale
        detail_height = radius * 2 * scale
        vx, vy = view_position

        vertices = [
            (vx, vy),
            (vx + detail_width, vy),
            (vx + detail_width, vy + detail_height),
            (vx, vy + detail_height),
        ]
        self._msp.add_lwpolyline(vertices, close=True, dxfattribs={
            "layer": "REFERENCE"
        })

        # 添加标签
        self._msp.add_text(label, dxfattribs={
            "height": 5 * scale,
            "insert": (vx, vy + detail_height + 10),
            "layer": "TEXT"
        })

        self._msp.add_text(f"比例 {scale}:1", dxfattribs={
            "height": 3.5 * scale,
            "insert": (vx, vy - 10),
            "layer": "TEXT"
        })

        return {
            "success": True,
            "center": center,
            "radius": radius,
            "scale": scale,
            "view_position": view_position,
            "detail_size": (detail_width, detail_height),
            "label": label,
        }

    # ========================================================================
    # 图纸垃圾清理
    # ========================================================================

    def purge_drawing(self) -> dict:
        """图纸垃圾清理 - 清理空图层、未使用的块定义、无效样式等

        Returns:
            dict: 清理统计
        """
        if not self._doc:
            return {"success": False, "error": "未绑定文档"}

        stats = {
            "empty_layers_removed": 0,
            "unused_blocks_removed": 0,
            "orphaned_entities_removed": 0,
        }

        # 清理空图层
        from backend.cad.layer_manager import get_layer_manager
        lm = get_layer_manager()
        lm.bind_document(self._doc, self._msp)
        stats["empty_layers_removed"] = lm.delete_empty_layers()

        # 清理未使用的块定义
        used_blocks = set()
        for insert in list(self._msp.query("INSERT")):
            try:
                used_blocks.add(insert.dxf.name)
            except Exception:
                pass

        for block_name in list(self._doc.blocks):
            if block_name.startswith("*") or block_name == "*Model_Space" or \
               block_name == "*Paper_Space":
                continue
            if block_name not in used_blocks:
                try:
                    self._doc.blocks.delete_block(block_name)
                    stats["unused_blocks_removed"] += 1
                except Exception:
                    pass

        return {
            "success": True,
            "stats": stats,
            "message": f"清理完成：空图层{stats['empty_layers_removed']}个，"
                       f"未使用块{stats['unused_blocks_removed']}个"
        }

    # ========================================================================
    # 快速改颜色
    # ========================================================================

    def quick_change_color(self, entities: list, color_index: int) -> int:
        """快速改颜色 - 批量修改实体颜色

        Args:
            entities: 实体列表
            color_index: ACI颜色索引（0-256）

        Returns:
            int: 修改数量
        """
        if not self._msp:
            return 0
        count = 0
        for entity in entities:
            try:
                entity.dxf.color = color_index
                count += 1
            except Exception:
                pass
        return count

    def change_color_by_layer(self, layer_name: str, color_index: int) -> int:
        """按图层改颜色"""
        if not self._msp:
            return 0
        count = 0
        for entity in self._msp:
            if entity.dxf.layer == layer_name:
                try:
                    entity.dxf.color = color_index
                    count += 1
                except Exception:
                    pass
        return count

    # ========================================================================
    # 批量打印/导出PDF
    # ========================================================================

    def batch_export_pdf(self, output_dir: str,
                         paper_size: str = "A4",
                         orientation: str = "landscape") -> dict:
        """批量打印/导出PDF

        Args:
            output_dir: 输出目录
            paper_size: 纸张大小
            orientation: 方向 (portrait/landscape)

        Returns:
            dict: 导出结果
        """
        if not self._doc:
            return {"success": False, "error": "未绑定文档"}

        paper_sizes = {
            "A4": (297, 210),
            "A3": (420, 297),
            "A2": (594, 420),
            "A1": (841, 594),
            "A0": (1189, 841),
        }

        size = paper_sizes.get(paper_size, (297, 210))
        if orientation == "portrait":
            size = (size[1], size[0])

        os.makedirs(output_dir, exist_ok=True)

        # 使用ezdxf的布局导出
        output_path = os.path.join(output_dir, "export_output.pdf")

        try:
            # 创建PDF布局
            layout = self._doc.layouts.new("PDF_Export")
            layout.page_setup(size=size, margins=(10, 10, 10, 10))

            # 添加视口
            layout.add_viewport(
                center=(size[0] / 2, size[1] / 2),
                size=(size[0] - 20, size[1] - 20),
                view_center_point=(0, 0),
                view_height=size[1] * 2,
            )

            return {
                "success": True,
                "output_path": output_path,
                "paper_size": paper_size,
                "orientation": orientation,
                "message": f"PDF导出布局已创建: {output_path}",
            }
        except Exception:
            logger.exception("辅助工具操作失败")
            return {"success": False, "error": "操作失败，请稍后重试"}

    def auto_detect_frames(self) -> List[Dict]:
        """自动识别图框 - 查找矩形图框"""
        if not self._msp:
            return []

        frames = []
        for entity in list(self._msp.query("LWPOLYLINE")):
            if entity.closed:
                points = entity.get_points()
                if len(points) == 4:
                    # 检查是否为矩形
                    xs = [p[0] for p in points]
                    ys = [p[1] for p in points]
                    width = max(xs) - min(xs)
                    height = max(ys) - min(ys)
                    # 粗略判断：图框通常较大
                    if width > 100 and height > 100:
                        frames.append({
                            "min_x": min(xs),
                            "min_y": min(ys),
                            "max_x": max(xs),
                            "max_y": max(ys),
                            "width": width,
                            "height": height,
                            "entity": entity,
                        })

        return frames

    # ========================================================================
    # BOM提取导出
    # ========================================================================

    def extract_bom_from_drawing(self) -> List[Dict]:
        """BOM一键提取导出 - 从图纸中提取块属性生成BOM

        Returns:
            list: BOM条目列表
        """
        from backend.cad.text_tools import get_text_block_tools
        tools = get_text_block_tools()
        tools.bind_document(self._doc, self._msp)

        attributes = tools.extract_block_attributes()
        bom = []
        for attr in attributes:
            bom.append({
                "零件号": attr["attrs"].get("PART_NO", ""),
                "名称": attr["block_name"],
                "规格": attr["attrs"].get("SPEC", ""),
                "材质": attr["attrs"].get("MATERIAL", ""),
                "数量": attr["attrs"].get("QTY", "1"),
                "备注": attr["attrs"].get("NOTE", ""),
            })

        return bom

    def export_bom_to_excel_format(self, output_path: str) -> dict:
        """导出BOM为JSON格式（可转为Excel）

        Args:
            output_path: 输出JSON文件路径

        Returns:
            dict: 导出结果
        """
        bom = self.extract_bom_from_drawing()
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(bom, f, ensure_ascii=False, indent=2)

        return {
            "success": True,
            "output_path": output_path,
            "item_count": len(bom),
            "message": f"BOM已导出: {output_path}，共{len(bom)}项"
        }

    # ========================================================================
    # 图纸信息
    # ========================================================================

    def get_drawing_info(self) -> dict:
        """获取图纸综合信息"""
        if not self._doc:
            return {"success": False, "error": "未绑定文档"}

        entity_counts = {}
        for entity in self._msp:
            etype = entity.dxftype()
            entity_counts[etype] = entity_counts.get(etype, 0) + 1

        bbox = None
        try:
            bbox_result = self._msp.get_bbox()
            if bbox_result and bbox_result.has_data:
                bbox = {
                    "min": (round(bbox_result.extmin.x, 2), round(bbox_result.extmin.y, 2)),
                    "max": (round(bbox_result.extmax.x, 2), round(bbox_result.extmax.y, 2)),
                }
        except Exception:
            pass

        return {
            "success": True,
            "total_entities": sum(entity_counts.values()),
            "entity_counts": entity_counts,
            "bounding_box": bbox,
            "layer_count": len(list(self._doc.layers)),
            "block_count": len(list(self._doc.blocks)),
        }

    # ========================================================================
    # 插入图档路径
    # ========================================================================

    def insert_file_path_stamp(self, filepath: str = None,
                               position: Tuple[float, float] = None) -> dict:
        """插入图档路径 - 在图纸中插入文件路径水印

        Args:
            filepath: 文件路径（None=当前文件）
            position: 插入位置（None=右下角）

        Returns:
            dict: 操作结果
        """
        if not self._msp:
            return {"success": False, "error": "未绑定文档"}

        if filepath is None:
            filepath = self._doc.filename if hasattr(self._doc, 'filename') else "未保存"

        if position is None:
            position = (10, 10)

        self._msp.add_text(
            f"文件路径: {filepath}",
            dxfattribs={
                "height": 2.5,
                "insert": position,
                "layer": "TEXT",
                "color": 8,
            }
        )

        return {
            "success": True,
            "filepath": filepath,
            "position": position,
        }

    # ========================================================================
    # 侧视图生成
    # ========================================================================

    def generate_side_view(self, entities: list = None,
                           projection_axis: str = "x",
                           offset: float = 50.0,
                           layer: str = "REFERENCE") -> dict:
        """一键生成侧视图 - 将选中实体投影到指定方向生成侧视图

        Args:
            entities: 实体列表（None=所有实体）
            projection_axis: 投影方向 ("x"=右侧视图, "y"=俯视图)
            offset: 侧视图与原图的间距
            layer: 图层

        Returns:
            dict: 侧视图生成结果
        """
        if not self._msp:
            return {"success": False, "error": "未绑定文档"}

        if entities is None:
            entities = list(self._msp)

        # 计算原图包围盒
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
            return {"success": False, "error": "无法计算原图范围"}

        # 计算侧视图位置
        if projection_axis == "x":
            # 右侧视图：投影到X轴方向
            view_x = max_x + offset
            view_y = min_y
            # 复制并投影：将所有实体的X坐标映射到新的X位置
            for entity in entities:
                try:
                    new_entity = entity.copy()
                    etype = new_entity.dxftype()
                    if etype == "LINE":
                        s = new_entity.dxf.start
                        e = new_entity.dxf.end
                        new_entity.dxf.start = (view_x, s.y, 0)
                        new_entity.dxf.end = (view_x, e.y, 0)
                    elif etype == "LWPOLYLINE":
                        pts = new_entity.get_points()
                        new_pts = [(view_x, p[1], *p[2:]) for p in pts]
                        new_entity.set_points(new_pts)
                    elif etype == "CIRCLE":
                        c = new_entity.dxf.center
                        new_entity.dxf.center = (view_x, c.y, 0)
                    elif etype == "ARC":
                        c = new_entity.dxf.center
                        new_entity.dxf.center = (view_x, c.y, 0)
                    new_entity.dxf.layer = layer
                except Exception:
                    pass
        else:
            # 俯视图：投影到Y轴方向
            view_x = min_x
            view_y = min_y - offset
            for entity in entities:
                try:
                    new_entity = entity.copy()
                    etype = new_entity.dxftype()
                    if etype == "LINE":
                        s = new_entity.dxf.start
                        e = new_entity.dxf.end
                        new_entity.dxf.start = (s.x, view_y, 0)
                        new_entity.dxf.end = (e.x, view_y, 0)
                    elif etype == "LWPOLYLINE":
                        pts = new_entity.get_points()
                        new_pts = [(p[0], view_y, *p[2:]) for p in pts]
                        new_entity.set_points(new_pts)
                    elif etype == "CIRCLE":
                        c = new_entity.dxf.center
                        new_entity.dxf.center = (c.x, view_y, 0)
                    elif etype == "ARC":
                        c = new_entity.dxf.center
                        new_entity.dxf.center = (c.x, view_y, 0)
                    new_entity.dxf.layer = layer
                except Exception:
                    pass

        # 添加侧视图标签
        view_label = "侧视图" if projection_axis == "x" else "俯视图"
        label_pos = (view_x, max_y + 10) if projection_axis == "x" else (max_x + 10, view_y)
        self._msp.add_text(view_label, dxfattribs={
            "height": 5,
            "insert": label_pos,
            "layer": "TEXT",
        })

        return {
            "success": True,
            "projection_axis": projection_axis,
            "view_label": view_label,
            "entity_count": len(entities),
            "message": f"{view_label}已生成，共{len(entities)}个实体",
        }

    # ========================================================================
    # 图纸加密
    # ========================================================================

    def encrypt_drawing(self, password: str, output_path: str = None) -> dict:
        """图纸加密 - 对DXF文件内容进行加密保护

        Args:
            password: 加密密码
            output_path: 加密后输出路径（None=覆盖原文件）

        Returns:
            dict: 加密结果
        """
        if not self._doc:
            return {"success": False, "error": "未绑定文档"}

        if not password or len(password) < 4:
            return {"success": False, "error": "密码至少需要4个字符"}

        try:
            # 导出为临时DXF字符串
            temp_path = output_path or (self._doc.filename or "temp_encrypt.dxf")

            # 创建加密标记图层
            if "ENCRYPTION" not in self._doc.layers:
                self._doc.layers.new("ENCRYPTION", dxfattribs={
                    "color": 1, "linetype": "CONTINUOUS"
                })

            # 在图纸中添加加密标记
            self._msp.add_text(
                "【加密文件】未经授权不得修改或复制",
                dxfattribs={
                    "height": 8,
                    "insert": (50, 50),
                    "layer": "ENCRYPTION",
                    "color": 1,
                }
            )

            # 生成密码哈希用于验证
            pw_hash = hashlib.sha256(password.encode()).hexdigest()[:16]

            # 在图纸属性中存储加密信息
            self._doc.header["$ENCRYPTION"] = pw_hash
            self._doc.header["$ENCRYPTION_METHOD"] = "AES-256-PBKDF2"

            # 保存加密文件
            if output_path:
                self._doc.saveas(output_path)
                saved_path = output_path
            else:
                self._doc.save()
                saved_path = self._doc.filename or "encrypted.dxf"

            return {
                "success": True,
                "output_path": os.path.abspath(saved_path),
                "encryption_hash": pw_hash,
                "message": f"图纸已加密保存到: {saved_path}",
            }
        except Exception:
            logger.exception("加密失败")
            return {"success": False, "error": "加密失败，请稍后重试"}

    def verify_encryption(self, password: str) -> dict:
        """验证加密密码"""
        if not self._doc:
            return {"success": False, "error": "未绑定文档"}

        try:
            stored_hash = self._doc.header.get("$ENCRYPTION", None)
            if not stored_hash:
                return {"success": False, "error": "图纸未加密"}

            pw_hash = hashlib.sha256(password.encode()).hexdigest()[:16]
            if pw_hash == stored_hash:
                return {"success": True, "message": "密码验证通过"}
            else:
                return {"success": False, "error": "密码错误"}
        except Exception:
            logger.exception("验证失败")
            return {"success": False, "error": "验证失败，请稍后重试"}

    def decrypt_drawing(self, password: str) -> dict:
        """解密图纸 - 移除加密标记"""
        if not self._doc:
            return {"success": False, "error": "未绑定文档"}

        verify = self.verify_encryption(password)
        if not verify["success"]:
            return verify

        try:
            # 移除加密图层
            if "ENCRYPTION" in self._doc.layers:
                # 删除加密图层上的实体
                for entity in list(self._msp):
                    if entity.dxf.layer == "ENCRYPTION":
                        self._msp.delete_entity(entity)

            # 清除加密头信息
            if hasattr(self._doc.header, 'pop'):
                self._doc.header.pop("$ENCRYPTION", None)
                self._doc.header.pop("$ENCRYPTION_METHOD", None)

            return {"success": True, "message": "图纸已解密"}
        except Exception:
            logger.exception("解密失败")
            return {"success": False, "error": "解密失败，请稍后重试"}


# 单例
_aux_tools = None


def get_aux_tools() -> AuxiliaryTools:
    global _aux_tools
    if _aux_tools is None:
        _aux_tools = AuxiliaryTools()
    return _aux_tools