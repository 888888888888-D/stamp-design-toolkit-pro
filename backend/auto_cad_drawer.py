"""
AutoCAD绘图引擎
使用ezdxf库创建和编辑DXF图纸
"""

import math
import os
from typing import Any, Optional


class AutoCadDrawer:
    """AutoCAD绘图引擎（基于ezdxf）"""

    def __init__(self):
        self._doc = None
        self._msp = None
        self._current_file = None

    def create_drawing(self, filename: str = None) -> any:
        """创建新图纸"""
        try:
            import ezdxf
        except ImportError:
            raise ImportError("请安装ezdxf库: pip install ezdxf")

        self._doc = ezdxf.new(dxfversion='R2010')
        self._msp = self._doc.modelspace()
        self._current_file = filename
        return self._doc

    def draw_die_outline(self, width: float, height: float,
                         thickness: float, x: float = 0, y: float = 0) -> list:
        """绘制模具外形"""
        if self._msp is None:
            self.create_drawing()

        points = [
            (x, y),
            (x + width, y),
            (x + width, y + height),
            (x, y + height),
            (x, y),
        ]

        entities = []
        for i in range(len(points) - 1):
            entity = self._msp.add_line(points[i], points[i + 1])
            entity.dxf.layer = "DIE_OUTLINE"
            entities.append(entity)

        # 添加厚度标注线
        self._msp.add_line((x - 10, y), (x - 10, y + thickness))
        self._msp.add_text(f"t={thickness}", dxfattribs={
            'height': 3,
            'insert': (x - 25, y + thickness / 2)
        })

        return entities

    def draw_punch(self, diameter: float, length: float,
                   x: float = 0, y: float = 0) -> list:
        """绘制凸模"""
        if self._msp is None:
            self.create_drawing()

        entities = []
        radius = diameter / 2

        # 凸模外形
        points = [
            (x - radius, y),
            (x - radius, y + length),
            (x - radius * 0.3, y + length + 5),
            (x + radius * 0.3, y + length + 5),
            (x + radius, y + length),
            (x + radius, y),
            (x - radius, y),
        ]

        for i in range(len(points) - 1):
            entity = self._msp.add_line(points[i], points[i + 1])
            entity.dxf.layer = "PUNCH"
            entities.append(entity)

        return entities

    def draw_die_plate(self, width: float, height: float,
                       thickness: float, x: float = 0, y: float = 0) -> list:
        """绘制凹模板"""
        if self._msp is None:
            self.create_drawing()

        entities = []

        # 外轮廓
        points = [
            (x, y),
            (x + width, y),
            (x + width, y + thickness),
            (x, y + thickness),
            (x, y),
        ]

        for i in range(len(points) - 1):
            entity = self._msp.add_line(points[i], points[i + 1])
            entity.dxf.layer = "DIE_PLATE"
            entities.append(entity)

        # 中心线
        cx = x + width / 2
        self._msp.add_line((cx, y - 5), (cx, y + thickness + 5),
                           dxfattribs={'linetype': 'CENTER'})

        return entities

    def add_dimensions(self, points: list) -> list:
        """添加尺寸标注"""
        if self._msp is None:
            self.create_drawing()

        entities = []
        for i in range(len(points) - 1):
            p1 = points[i]
            p2 = points[i + 1]
            dx = p2[0] - p1[0]
            dy = p2[1] - p1[1]
            dist = math.sqrt(dx**2 + dy**2)

            mid_x = (p1[0] + p2[0]) / 2
            mid_y = (p1[1] + p2[1]) / 2

            text = self._msp.add_text(f"{dist:.1f}", dxfattribs={
                'height': 2.5,
                'insert': (mid_x, mid_y + 5)
            })
            text.dxf.layer = "DIMENSIONS"
            entities.append(text)

        return entities

    def save_dxf(self, filename: str = None) -> str:
        """保存为DXF文件"""
        if self._doc is None:
            raise ValueError("没有可保存的图纸，请先调用create_drawing()")

        save_path = filename or self._current_file or "output.dxf"
        if not save_path.lower().endswith('.dxf'):
            save_path += '.dxf'

        self._doc.saveas(save_path)
        return os.path.abspath(save_path)

    def generate_die_assembly_drawing(self, die_config: dict, filename: str = None) -> str:
        """生成模具装配图

        Args:
            die_config: 模具配置
            filename: 保存文件名

        Returns:
            保存的文件路径
        """
        self.create_drawing(filename)

        width = die_config.get("width", 200)
        height = die_config.get("height", 300)
        x_offset = die_config.get("x_offset", 0)
        y_offset = die_config.get("y_offset", 0)

        # 绘制各层
        current_y = y_offset

        layers = [
            ("上模座", die_config.get("upper_base_thickness", 30)),
            ("上垫板", die_config.get("upper_pad_thickness", 10)),
            ("凸模固定板", die_config.get("punch_plate_thickness", 20)),
            ("卸料板", die_config.get("stripper_thickness", 15)),
            ("凹模", die_config.get("die_thickness", 25)),
            ("凹模垫板", die_config.get("lower_pad_thickness", 10)),
            ("下模座", die_config.get("lower_base_thickness", 35)),
        ]

        for layer_name, layer_thickness in layers:
            self.draw_die_plate(width, 20, layer_thickness, x_offset, current_y)
            self._msp.add_text(layer_name, dxfattribs={
                'height': 3,
                'insert': (x_offset + width + 5, current_y + layer_thickness / 2)
            })
            current_y += layer_thickness

        # 总高度
        total_height = current_y - y_offset
        self._msp.add_text(f"总高度: {total_height}mm", dxfattribs={
            'height': 4,
            'insert': (x_offset + width / 2 - 30, current_y + 10)
        })

        return self.save_dxf(filename)

    # ------------------------------------------------------------------
    # 适配方法（Sprint 2 功能恢复）
    # ------------------------------------------------------------------
    # Service 层（cad_service.py）期望调用 draw(params, output_path) -> str，
    # 但本类原生方法是 draw_die_outline / draw_punch / draw_die_plate /
    # generate_die_assembly_drawing 等分场景方法。
    # 此处添加统一 draw() 适配层，根据 params 分派到具体绘制方法。
    def draw(self, params: dict, output_path: str = "") -> str:
        """统一绘图入口（适配 Service 层调用）

        Args:
            params: 绘图参数，支持以下键：
                - ``type``: 绘图类型，可选值：
                    ``assembly``（装配图，默认）/ ``die_outline``（模具外形）/
                    ``punch``（凸模）/ ``die_plate``（凹模板）
                - ``width`` / ``height`` / ``thickness``: 尺寸（mm）
                - ``diameter`` / ``length``: 凸模参数
                - ``die_config``: 装配图完整配置 dict
            output_path: 输出文件路径；为空时自动生成。

        Returns:
            保存的 DXF 文件绝对路径。
        """
        params = params or {}
        draw_type = str(params.get("type", "assembly")).lower()

        # 装配图：使用 generate_die_assembly_drawing
        if draw_type in ("assembly", "die_assembly", "full"):
            die_config = params.get("die_config", params)
            return self.generate_die_assembly_drawing(die_config, output_path)

        # 创建新图纸
        self.create_drawing(output_path or None)

        width = float(params.get("width", 200))
        height = float(params.get("height", 300))
        thickness = float(params.get("thickness", params.get("t", 10)))
        x = float(params.get("x", 0))
        y = float(params.get("y", 0))

        if draw_type == "die_outline":
            self.draw_die_outline(width, height, thickness, x, y)
        elif draw_type == "punch":
            diameter = float(params.get("diameter", 10))
            length = float(params.get("length", 50))
            self.draw_punch(diameter, length, x, y)
        elif draw_type == "die_plate":
            self.draw_die_plate(width, height, thickness, x, y)
        else:
            # 默认绘制模具外形
            self.draw_die_outline(width, height, thickness, x, y)

        return self.save_dxf(output_path or None)


# 兼容别名：Service 层使用全大写 AutoCADDrawer 导入，
# 实际类名为驼峰式 AutoCadDrawer。两者等价。
AutoCADDrawer = AutoCadDrawer