"""
端子模具样式规范管理器 v2.0
提供字体样式、线型样式、标注样式的加载/统一/自定义保存功能。
"""

import json
from typing import Any, Optional, List, Dict


class StyleManager:
    """样式规范管理器 - 统一管理字体、线型、标注样式"""

    # 默认字体样式配置
    DEFAULT_TEXT_STYLES = {
        "STANDARD": {"font": "仿宋", "width_factor": 0.7, "oblique": 0},
        "DIM": {"font": "仿宋", "width_factor": 0.7, "oblique": 0},
        "TITLE": {"font": "黑体", "width_factor": 0.8, "oblique": 0},
        "NOTE": {"font": "仿宋", "width_factor": 0.7, "oblique": 0},
    }

    # 默认标注样式配置
    DEFAULT_DIM_STYLES = {
        "STANDARD": {
            "text_height": 3.5,
            "arrow_size": 3.0,
            "extension_line_offset": 1.0,
            "extension_line_extension": 2.0,
            "dim_line_offset": 8.0,
            "text_above_line": True,
            "unit": "mm",
            "precision": 2,
            "decimal_separator": ".",
            "suppress_trailing_zeros": True,
        },
        "LARGE": {
            "text_height": 5.0,
            "arrow_size": 4.0,
            "extension_line_offset": 1.5,
            "extension_line_extension": 3.0,
            "dim_line_offset": 10.0,
            "text_above_line": True,
            "unit": "mm",
            "precision": 1,
            "decimal_separator": ".",
            "suppress_trailing_zeros": True,
        },
    }

    # 图框比例 → 字高映射
    FRAME_SCALE_TEXT_HEIGHT = {
        1.0: 3.5,
        2.0: 5.0,
        5.0: 7.0,
        10.0: 10.0,
    }

    def __init__(self):
        self._doc = None
        self._msp = None
        self._custom_styles = {}
        self._custom_dim_styles = {}

    def bind_document(self, doc, msp):
        """绑定ezdxf文档和模型空间"""
        self._doc = doc
        self._msp = msp

    # ========================================================================
    # 字体样式管理
    # ========================================================================

    def load_standard_text_styles(self, style_name: str = None) -> int:
        """加载标准字体样式

        Args:
            style_name: 样式名称（None=全部加载）

        Returns:
            int: 加载的样式数量
        """
        if not self._doc:
            return 0
        count = 0
        styles_to_load = {style_name: self.DEFAULT_TEXT_STYLES[style_name]} if style_name and style_name in self.DEFAULT_TEXT_STYLES else self.DEFAULT_TEXT_STYLES
        for name, props in styles_to_load.items():
            try:
                if name not in self._doc.styles:
                    self._doc.styles.new(name, dxfattribs={
                        "font": props["font"],
                        "width": props["width_factor"],
                    })
                    count += 1
            except Exception:
                pass
        return count

    def unify_text_font(self, font_name: str = "仿宋", width_factor: float = 0.7) -> int:
        """全图字体一键统一

        Args:
            font_name: 字体名称
            width_factor: 宽度因子

        Returns:
            int: 修改的文字数量
        """
        if not self._msp:
            return 0
        count = 0
        for entity in self._msp:
            try:
                etype = entity.dxftype()
                if etype in ("TEXT", "MTEXT"):
                    if hasattr(entity.dxf, "style"):
                        entity.dxf.style = font_name
                    if hasattr(entity.dxf, "width"):
                        entity.dxf.width = width_factor
                    count += 1
            except Exception:
                pass
        return count

    def auto_text_height_by_frame_scale(self, frame_scale: float = 1.0) -> int:
        """按图框比例自动定字高

        Args:
            frame_scale: 图框比例

        Returns:
            int: 修改的文字数量
        """
        if not self._msp:
            return 0
        target_height = self.FRAME_SCALE_TEXT_HEIGHT.get(frame_scale, 3.5)
        count = 0
        for entity in self._msp:
            try:
                etype = entity.dxftype()
                if etype in ("TEXT", "MTEXT"):
                    entity.dxf.height = target_height
                    count += 1
                elif etype == "DIMENSION":
                    entity.dxf.dimtxsty = target_height  # 标注文字高度
                    count += 1
            except Exception:
                pass
        return count

    # ========================================================================
    # 线型样式管理
    # ========================================================================

    def load_standard_linetypes(self) -> int:
        """加载标准线型样式"""
        if not self._doc:
            return 0
        standard_linetypes = ["CONTINUOUS", "DASHED", "CENTER", "DASHDOT", "DOT"]
        count = 0
        for lt in standard_linetypes:
            try:
                if lt not in self._doc.linetypes:
                    # 标准线型通常已内置，这里做检查
                    count += 1
            except Exception:
                pass
        return count

    def set_entity_linetype(self, entities: list, linetype: str) -> int:
        """批量设置线型"""
        if not self._msp:
            return 0
        count = 0
        for entity in entities:
            try:
                entity.dxf.linetype = linetype
                count += 1
            except Exception:
                pass
        return count

    # ========================================================================
    # 标注样式管理
    # ========================================================================

    def load_standard_dim_styles(self, style_name: str = None) -> int:
        """加载标准标注样式

        Args:
            style_name: 样式名称（None=全部加载）

        Returns:
            int: 加载的样式数量
        """
        if not self._doc:
            return 0
        count = 0
        styles_to_load = {style_name: self.DEFAULT_DIM_STYLES[style_name]} if style_name and style_name in self.DEFAULT_DIM_STYLES else self.DEFAULT_DIM_STYLES
        for name, props in styles_to_load.items():
            try:
                if name not in self._doc.dimstyles:
                    dimstyle = self._doc.dimstyles.new(name)
                    dimstyle.dxf.dimtxt = props["text_height"]
                    dimstyle.dxf.dimasz = props["arrow_size"]
                    dimstyle.dxf.dimexo = props["extension_line_offset"]
                    dimstyle.dxf.dimexe = props["extension_line_extension"]
                    dimstyle.dxf.dimdli = props["dim_line_offset"]
                    dimstyle.dxf.dimtad = 1 if props["text_above_line"] else 0
                    dimstyle.dxf.dimdec = props["precision"]
                    dimstyle.dxf.dimdsep = ord(props["decimal_separator"])
                    dimstyle.dxf.dimzin = 4 if props["suppress_trailing_zeros"] else 0
                    count += 1
            except Exception:
                pass
        return count

    def unify_dim_style(self, style_name: str = "STANDARD") -> int:
        """统一标注样式"""
        if not self._msp:
            return 0
        count = 0
        for entity in self._msp:
            try:
                if entity.dxftype() == "DIMENSION":
                    entity.dxf.dimstyle = style_name
                    count += 1
            except Exception:
                pass
        return count

    def change_dim_text_height(self, height: float) -> int:
        """批量修改标注文字高度"""
        if not self._msp:
            return 0
        count = 0
        for entity in self._msp:
            try:
                if entity.dxftype() == "DIMENSION":
                    entity.dxf.dimtxt = height
                    count += 1
            except Exception:
                pass
        return count

    def change_arrow_size(self, size: float) -> int:
        """批量修改箭头大小"""
        if not self._msp:
            return 0
        count = 0
        for entity in self._msp:
            try:
                if entity.dxftype() == "DIMENSION":
                    entity.dxf.dimasz = size
                    count += 1
            except Exception:
                pass
        return count

    # ========================================================================
    # 颜色管理
    # ========================================================================

    def set_color_by_layer(self) -> int:
        """颜色随层统一 - 所有实体颜色设为ByLayer(256)"""
        if not self._msp:
            return 0
        count = 0
        for entity in self._msp:
            try:
                entity.dxf.color = 256  # ByLayer
                count += 1
            except Exception:
                pass
        return count

    def set_layer_color(self, layer_name: str, color_index: int) -> bool:
        """设置图层颜色"""
        if not self._doc:
            return False
        try:
            if layer_name in self._doc.layers:
                layer = self._doc.layers.get(layer_name)
                layer.color = color_index
                return True
        except Exception:
            pass
        return False

    # ========================================================================
    # 企业标准管理
    # ========================================================================

    def save_enterprise_standard(self, filepath: str) -> bool:
        """保存企业标准配置"""
        config = {
            "text_styles": self.DEFAULT_TEXT_STYLES,
            "dim_styles": self.DEFAULT_DIM_STYLES,
            "custom_styles": self._custom_styles,
            "custom_dim_styles": self._custom_dim_styles,
            "frame_scale_text_height": self.FRAME_SCALE_TEXT_HEIGHT,
        }
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            return True
        except Exception:
            return False

    def load_enterprise_standard(self, filepath: str) -> bool:
        """加载企业标准配置"""
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                config = json.load(f)
            self._custom_styles = config.get("custom_styles", {})
            self._custom_dim_styles = config.get("custom_dim_styles", {})
            # 更新默认配置
            if "text_styles" in config:
                self.DEFAULT_TEXT_STYLES.update(config["text_styles"])
            if "dim_styles" in config:
                self.DEFAULT_DIM_STYLES.update(config["dim_styles"])
            return True
        except Exception:
            return False

    def apply_all_standards(self) -> int:
        """一键应用所有标准样式（字体+线型+标注+颜色）"""
        if not self._doc or not self._msp:
            return 0
        count = 0
        count += self.load_standard_text_styles()
        count += self.load_standard_linetypes()
        count += self.load_standard_dim_styles()
        count += self.set_color_by_layer()
        return count

    # ========================================================================
    # 图框比例工具
    # ========================================================================

    def detect_frame_scale(self) -> float:
        """自动检测图框比例

        通过分析图纸中的最大实体范围来估算图框比例
        """
        if not self._msp:
            return 1.0

        min_x = float("inf")
        min_y = float("inf")
        max_x = float("-inf")
        max_y = float("-inf")

        for entity in self._msp:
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
            return 1.0

        width = max_x - min_x
        height = max_y - min_y

        # A4: 297×210, A3: 420×297, A2: 594×420, A1: 841×594, A0: 1189×841
        paper_sizes = {
            (297, 210): 1.0,
            (420, 297): 1.0,
            (594, 420): 1.0,
            (841, 594): 1.0,
            (1189, 841): 1.0,
        }

        # 按最大尺寸估算比例
        max_dim = max(width, height)
        if max_dim < 400:
            return 1.0
        elif max_dim < 800:
            return 2.0
        elif max_dim < 1500:
            return 5.0
        else:
            return 10.0


# 单例
_style_manager = None


def get_style_manager() -> StyleManager:
    global _style_manager
    if _style_manager is None:
        _style_manager = StyleManager()
    return _style_manager