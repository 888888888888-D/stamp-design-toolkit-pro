"""
端子模具文字与块批量处理引擎 v2.0
提供文字批量对齐、格式刷、改字高、查找替换、炸块不变字、
批量建块、块属性提取等10+项功能。
"""

import re
import math
from typing import Any, Optional, List, Dict, Tuple


class TextBlockTools:
    """文字与块批量处理工具集"""

    def __init__(self):
        self._doc = None
        self._msp = None

    def bind_document(self, doc, msp):
        """绑定ezdxf文档和模型空间"""
        self._doc = doc
        self._msp = msp

    # ========================================================================
    # 文字批量对齐
    # ========================================================================

    ALIGN_MODES = ["left", "center", "right", "top", "middle", "bottom"]

    def batch_align_text(self, align_mode: str = "left",
                         reference_x: float = None,
                         reference_y: float = None) -> int:
        """文字批量对齐

        Args:
            align_mode: 对齐模式 (left/center/right/top/middle/bottom)
            reference_x: 水平参考坐标（None=自动计算）
            reference_y: 垂直参考坐标（None=自动计算）

        Returns:
            int: 对齐的文字数量
        """
        if not self._msp:
            return 0

        texts = list(self._msp.query("TEXT")) + list(self._msp.query("MTEXT"))
        if not texts:
            return 0

        if reference_x is None:
            xs = [t.dxf.insert.x for t in texts if hasattr(t.dxf, 'insert')]
            reference_x = sum(xs) / len(xs) if xs else 0

        if reference_y is None:
            ys = [t.dxf.insert.y for t in texts if hasattr(t.dxf, 'insert')]
            reference_y = sum(ys) / len(ys) if ys else 0

        count = 0
        for text in texts:
            try:
                pos = text.dxf.insert
                if align_mode in ("left", "center", "right"):
                    if align_mode == "left":
                        new_x = reference_x
                    elif align_mode == "center":
                        text_width = len(text.dxf.text) * text.dxf.height * 0.6
                        new_x = reference_x - text_width / 2
                    else:
                        text_width = len(text.dxf.text) * text.dxf.height * 0.6
                        new_x = reference_x - text_width
                    text.dxf.insert = (new_x, pos.y, pos.z)
                elif align_mode in ("top", "middle", "bottom"):
                    if align_mode == "top":
                        new_y = reference_y
                    elif align_mode == "middle":
                        new_y = reference_y + text.dxf.height / 2
                    else:
                        new_y = reference_y + text.dxf.height
                    text.dxf.insert = (pos.x, new_y, pos.z)
                count += 1
            except Exception:
                pass

        return count

    def format_brush(self, source_text, target_texts: list) -> int:
        """文字格式刷 - 将源文字样式复制到目标文字

        Args:
            source_text: 源文字实体
            target_texts: 目标文字实体列表

        Returns:
            int: 格式化的文字数量
        """
        if not self._msp or not source_text:
            return 0

        attrs = {}
        for attr in ["height", "rotation", "style", "color", "layer",
                     "width_factor", "oblique"]:
            try:
                attrs[attr] = getattr(source_text.dxf, attr)
            except Exception:
                pass

        count = 0
        for text in target_texts:
            for attr, value in attrs.items():
                try:
                    setattr(text.dxf, attr, value)
                except Exception:
                    pass
            count += 1

        return count

    def batch_change_text_height(self, new_height: float,
                                 layer: str = None) -> int:
        """批量改字高

        Args:
            new_height: 新字高（mm）
            layer: 限定图层（None=所有图层）

        Returns:
            int: 修改的文字数量
        """
        if not self._msp:
            return 0

        count = 0
        for text in list(self._msp.query("TEXT")):
            if layer and text.dxf.layer != layer:
                continue
            try:
                text.dxf.height = new_height
                count += 1
            except Exception:
                pass

        for mtext in list(self._msp.query("MTEXT")):
            if layer and mtext.dxf.layer != layer:
                continue
            try:
                mtext.dxf.char_height = new_height
                count += 1
            except Exception:
                pass

        return count

    def text_find_replace(self, find_text: str, replace_text: str,
                          case_sensitive: bool = False,
                          layer: str = None) -> int:
        """文字查找替换

        Args:
            find_text: 查找文本
            replace_text: 替换文本
            case_sensitive: 是否区分大小写
            layer: 限定图层

        Returns:
            int: 替换数量
        """
        if not self._msp:
            return 0

        count = 0
        flags = 0 if case_sensitive else re.IGNORECASE
        pattern = re.compile(re.escape(find_text), flags)

        for text in list(self._msp.query("TEXT")) + list(self._msp.query("MTEXT")):
            if layer and text.dxf.layer != layer:
                continue
            try:
                original = text.dxf.text
                if pattern.search(original):
                    new_text = pattern.sub(replace_text, original)
                    text.dxf.text = new_text
                    count += 1
            except Exception:
                pass

        return count

    def explode_text_keep_style(self, text_entity) -> list:
        """文字炸开不变形 - 将文字分解为多段线但保持样式

        Args:
            text_entity: 文字实体

        Returns:
            list: 分解后的多段线实体列表
        """
        if not self._msp:
            return []

        try:
            # 获取文字属性
            insert = text_entity.dxf.insert
            height = text_entity.dxf.height
            rotation = text_entity.dxf.rotation
            content = text_entity.dxf.text
            layer = text_entity.dxf.layer

            # 为每个字符生成简单轮廓
            char_width = height * 0.6
            entities = []
            x_offset = 0

            for char in content:
                if char.strip():
                    # 生成字符的外框矩形
                    vertices = [
                        (insert.x + x_offset, insert.y),
                        (insert.x + x_offset + char_width, insert.y),
                        (insert.x + x_offset + char_width, insert.y + height),
                        (insert.x + x_offset, insert.y + height),
                    ]
                    # 应用旋转
                    if rotation != 0:
                        angle_rad = math.radians(rotation)
                        cos_a, sin_a = math.cos(angle_rad), math.sin(angle_rad)
                        cx, cy = insert.x, insert.y
                        rotated = []
                        for vx, vy in vertices:
                            rx = cx + (vx - cx) * cos_a - (vy - cy) * sin_a
                            ry = cy + (vx - cx) * sin_a + (vy - cy) * cos_a
                            rotated.append((rx, ry))
                        vertices = rotated

                    pline = self._msp.add_lwpolyline(
                        vertices, close=True,
                        dxfattribs={"layer": layer}
                    )
                    entities.append(pline)

                x_offset += char_width

            return entities
        except Exception:
            return []

    def text_case_convert(self, mode: str = "upper",
                          layer: str = None) -> int:
        """英文大小写互转

        Args:
            mode: "upper" 转大写, "lower" 转小写, "toggle" 切换
            layer: 限定图层

        Returns:
            int: 转换数量
        """
        if not self._msp:
            return 0

        count = 0
        for text in list(self._msp.query("TEXT")) + list(self._msp.query("MTEXT")):
            if layer and text.dxf.layer != layer:
                continue
            try:
                original = text.dxf.text
                if mode == "upper":
                    new_text = original.upper()
                elif mode == "lower":
                    new_text = original.lower()
                elif mode == "toggle":
                    new_text = original.swapcase()
                else:
                    continue

                if new_text != original:
                    text.dxf.text = new_text
                    count += 1
            except Exception:
                pass

        return count

    # ========================================================================
    # 块操作
    # ========================================================================

    def batch_create_blocks(self, selections: List[Dict],
                            block_prefix: str = "BLOCK_") -> int:
        """批量建块 - 将选中的实体组创建为块定义

        Args:
            selections: 选择列表，每项 {"entities": [...], "name": "块名", "base_point": (x,y)}
            block_prefix: 块名前缀

        Returns:
            int: 创建的块数量
        """
        if not self._doc:
            return 0

        count = 0
        for i, sel in enumerate(selections):
            try:
                name = sel.get("name", f"{block_prefix}{i + 1}")
                base = sel.get("base_point", (0, 0))
                entities = sel.get("entities", [])

                if not entities:
                    continue

                block = self._doc.blocks.new(name=name)
                for entity in entities:
                    try:
                        block.add_entity(entity.copy())
                    except Exception:
                        pass

                # 插入块参照
                self._msp.add_blockref(name, base, dxfattribs={
                    "layer": entities[0].dxf.layer if entities else "0"
                })
                count += 1
            except Exception:
                pass

        return count

    def unify_block_size(self, scale_x: float = 1.0,
                         scale_y: float = 1.0,
                         scale_z: float = 1.0) -> int:
        """统一块大小 - 统一所有块参照的缩放比例

        Args:
            scale_x, scale_y, scale_z: 统一缩放比例

        Returns:
            int: 修改的块参照数量
        """
        if not self._msp:
            return 0

        count = 0
        for insert in list(self._msp.query("INSERT")):
            try:
                insert.dxf.xscale = scale_x
                insert.dxf.yscale = scale_y
                insert.dxf.zscale = scale_z
                count += 1
            except Exception:
                pass

        return count

    def extract_block_attributes(self, layer: str = None) -> List[Dict]:
        """块属性批量提取 - 提取所有块参照的属性

        Returns:
            list: 属性列表 [{"block_name": ..., "insert": (x,y), "attrs": {...}}, ...]
        """
        if not self._msp:
            return []

        attributes = []
        for insert in list(self._msp.query("INSERT")):
            if layer and insert.dxf.layer != layer:
                continue
            try:
                attrs = {}
                for attrib in insert.attribs:
                    attrs[attrib.dxf.tag] = attrib.dxf.text

                attributes.append({
                    "block_name": insert.dxf.name,
                    "insert": (insert.dxf.insert.x, insert.dxf.insert.y, insert.dxf.insert.z),
                    "scale": (insert.dxf.xscale, insert.dxf.yscale, insert.dxf.zscale),
                    "rotation": insert.dxf.rotation,
                    "layer": insert.dxf.layer,
                    "attrs": attrs,
                })
            except Exception:
                pass

        return attributes

    def explode_block_keep_style(self, insert_entity) -> list:
        """炸块不变字 - 炸开块参照，保持文字样式不变

        Args:
            insert_entity: INSERT实体

        Returns:
            list: 炸开后的实体列表
        """
        if not self._doc or not self._msp:
            return []

        try:
            block_name = insert_entity.dxf.name
            if block_name not in self._doc.blocks:
                return []

            block = self._doc.blocks[block_name]
            new_entities = []

            for entity in block:
                # 复制实体并应用变换
                new_entity = entity.copy()
                # 应用块参照的变换
                ins = insert_entity.dxf.insert
                new_entity.translate(ins.x, ins.y, ins.z)
                new_entity.dxf.layer = insert_entity.dxf.layer

                # 保持文字属性
                if new_entity.dxftype() in ("TEXT", "MTEXT"):
                    if hasattr(new_entity.dxf, 'height'):
                        new_entity.dxf.height *= insert_entity.dxf.xscale

                new_entities.append(new_entity)

            return new_entities
        except Exception:
            return []

    def rename_blocks(self, rename_map: Dict[str, str]) -> int:
        """重命名块

        Args:
            rename_map: {旧名称: 新名称, ...}

        Returns:
            int: 重命名数量
        """
        if not self._doc:
            return 0

        count = 0
        for old_name, new_name in rename_map.items():
            if old_name in self._doc.blocks:
                try:
                    self._doc.blocks.rename(old_name, new_name)
                    count += 1
                except Exception:
                    pass

        return count

    # ========================================================================
    # 文字统计
    # ========================================================================

    def get_all_text_content(self, layer: str = None) -> List[Dict]:
        """获取所有文字内容"""
        if not self._msp:
            return []

        results = []
        for text in list(self._msp.query("TEXT")) + list(self._msp.query("MTEXT")):
            if layer and text.dxf.layer != layer:
                continue
            try:
                results.append({
                    "text": text.dxf.text,
                    "height": round(getattr(text.dxf, "height", text.dxf.char_height), 2),
                    "layer": text.dxf.layer,
                    "position": (
                        round(text.dxf.insert.x, 2),
                        round(text.dxf.insert.y, 2),
                    ),
                    "rotation": round(text.dxf.rotation, 1) if hasattr(text.dxf, 'rotation') else 0,
                })
            except Exception:
                pass

        return results

    def get_block_list(self) -> List[Dict]:
        """获取所有块定义列表"""
        if not self._doc:
            return []

        blocks = []
        for block in self._doc.blocks:
            if block.name.startswith("*"):
                continue  # 跳过特殊块
            blocks.append({
                "name": block.name,
                "entity_count": len(list(block)),
                "description": block.description if hasattr(block, 'description') else "",
            })

        return blocks


# 单例
_text_block_tools = None


def get_text_block_tools() -> TextBlockTools:
    global _text_block_tools
    if _text_block_tools is None:
        _text_block_tools = TextBlockTools()
    return _text_block_tools