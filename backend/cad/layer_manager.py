"""
端子模具智能图层管理器 v2.0
提供图层全开/全关、锁定/解锁、单独开启、对象归层、
批量移动图层、快捷键映射等图层管理功能。
"""

from typing import Any, Optional, List, Dict


class LayerManager:
    """智能图层管理器"""

    # 端子模具行业默认图层规范
    TERMINAL_DEFAULT_LAYERS = {
        "PUNCH_OUTLINE": {"color": 1, "linetype": "CONTINUOUS", "desc": "外形冲裁轮廓"},
        "PUNCH_HOLE": {"color": 2, "linetype": "CONTINUOUS", "desc": "内孔冲裁轮廓"},
        "CUTTING_EDGE": {"color": 4, "linetype": "CONTINUOUS", "desc": "冲裁刃口"},
        "SCRAP": {"color": 8, "linetype": "DASHED", "desc": "废料区域"},
        "BRIDGE": {"color": 3, "linetype": "CENTER", "desc": "搭边/桥接"},
        "CARRIER": {"color": 5, "linetype": "CONTINUOUS", "desc": "料带载体"},
        "STEP_LINE": {"color": 2, "linetype": "CENTER", "desc": "工位步距"},
        "PILOT_HOLE": {"color": 4, "linetype": "CONTINUOUS", "desc": "导正孔"},
        "LOCATING_HOLE": {"color": 6, "linetype": "CONTINUOUS", "desc": "定位孔"},
        "BEND_LINE": {"color": 1, "linetype": "DASHED", "desc": "折弯成型"},
        "RIB_LINE": {"color": 4, "linetype": "CONTINUOUS", "desc": "压筋/加强筋"},
        "EMBOSS_LINE": {"color": 3, "linetype": "CONTINUOUS", "desc": "凸包成型"},
        "CURLING": {"color": 5, "linetype": "CONTINUOUS", "desc": "卷圆成型"},
        "IDC_TOOTH": {"color": 1, "linetype": "CONTINUOUS", "desc": "刺破齿"},
        "BARB": {"color": 1, "linetype": "CONTINUOUS", "desc": "倒刺/防脱"},
        "SPRINGBACK": {"color": 4, "linetype": "DASHED", "desc": "回弹补偿"},
        "DIMENSIONS": {"color": 6, "linetype": "CONTINUOUS", "desc": "尺寸标注"},
        "TOLERANCE": {"color": 6, "linetype": "CONTINUOUS", "desc": "形位公差"},
        "SECTION_LINE": {"color": 9, "linetype": "DASHED", "desc": "剖面线"},
        "CENTER_LINE": {"color": 2, "linetype": "CENTER", "desc": "中心线"},
        "HIDDEN": {"color": 8, "linetype": "DASHED", "desc": "隐藏线"},
        "TEXT": {"color": 7, "linetype": "CONTINUOUS", "desc": "文字标注"},
        "HATCH": {"color": 8, "linetype": "CONTINUOUS", "desc": "剖面填充"},
        "PLATE_OUTLINE": {"color": 7, "linetype": "CONTINUOUS", "desc": "模板边框"},
        "INSERT_LINE": {"color": 6, "linetype": "DASHED", "desc": "镶件分界"},
        "SCREW_HOLE": {"color": 4, "linetype": "CONTINUOUS", "desc": "螺丝孔"},
        "DOWEL_HOLE": {"color": 4, "linetype": "CONTINUOUS", "desc": "销钉孔"},
        "GUIDE_HOLE": {"color": 5, "linetype": "CONTINUOUS", "desc": "导柱孔"},
        "SPRING_HOLE": {"color": 3, "linetype": "CONTINUOUS", "desc": "弹簧孔"},
        "LIFTER_HOLE": {"color": 4, "linetype": "CONTINUOUS", "desc": "浮升销孔"},
        "REFERENCE": {"color": 7, "linetype": "CENTER", "desc": "参考基准"},
        "FEED_DIRECTION": {"color": 2, "linetype": "CENTER", "desc": "送料方向"},
        "MARKING": {"color": 7, "linetype": "CONTINUOUS", "desc": "压印/刻字"},
        "FLANGE": {"color": 3, "linetype": "CONTINUOUS", "desc": "翻边"},
        "PARTING_LINE": {"color": 6, "linetype": "DASHED", "desc": "分模线"},
        "FORM_PARTING": {"color": 6, "linetype": "DASHED", "desc": "成型分型"},
        "BEND_ANGLE": {"color": 3, "linetype": "DASHED", "desc": "折弯角度"},
        "SECTION_SYMBOL": {"color": 4, "linetype": "CONTINUOUS", "desc": "剖切符号"},
        "WELD_LINE": {"color": 1, "linetype": "CONTINUOUS", "desc": "焊接标识"},
    }

    def __init__(self):
        self._doc = None
        self._msp = None
        self._shortcuts = {}

    def bind_document(self, doc, msp):
        """绑定ezdxf文档和模型空间"""
        self._doc = doc
        self._msp = msp

    # ========================================================================
    # 图层批量控制
    # ========================================================================

    def all_layers_on(self) -> int:
        """图层全开"""
        if not self._doc:
            return 0
        count = 0
        for layer in self._doc.layers:
            try:
                layer.off = False
                count += 1
            except Exception:
                pass
        return count

    def all_layers_off(self, except_layers: List[str] = None) -> int:
        """图层全关（保留例外图层）

        Args:
            except_layers: 保持开启的图层列表

        Returns:
            int: 关闭的图层数量
        """
        if not self._doc:
            return 0
        except_layers = except_layers or []
        count = 0
        for layer in self._doc.layers:
            if layer.dxf.name not in except_layers:
                try:
                    layer.off = True
                    count += 1
                except Exception:
                    pass
        return count

    def layer_lock(self, lock: bool = True, layer_names: List[str] = None) -> int:
        """图层锁定/解锁

        Args:
            lock: True=锁定, False=解锁
            layer_names: 图层名称列表（None=全部）

        Returns:
            int: 操作数量
        """
        if not self._doc:
            return 0
        count = 0
        for layer in self._doc.layers:
            if layer_names and layer.dxf.name not in layer_names:
                continue
            try:
                layer.lock = lock
                count += 1
            except Exception:
                pass
        return count

    def layer_unlock(self, layer_names: List[str] = None) -> int:
        """图层解锁"""
        return self.layer_lock(False, layer_names)

    def solo_layer(self, layer_name: str) -> int:
        """单独开启指定图层（关闭其他所有图层）

        Args:
            layer_name: 目标图层名称
        """
        if not self._doc:
            return 0
        count = 0
        for layer in self._doc.layers:
            try:
                if layer.dxf.name == layer_name:
                    layer.off = False
                else:
                    layer.off = True
                count += 1
            except Exception:
                pass
        return count

    def solo_layers(self, layer_names: List[str]) -> int:
        """单独开启指定多个图层"""
        if not self._doc:
            return 0
        count = 0
        for layer in self._doc.layers:
            try:
                layer.off = layer.dxf.name not in layer_names
                count += 1
            except Exception:
                pass
        return count

    # ========================================================================
    # 对象归层
    # ========================================================================

    def move_to_current_layer(self, entities: list, target_layer: str) -> int:
        """对象一键转当前层

        Args:
            entities: 实体列表
            target_layer: 目标图层

        Returns:
            int: 移动数量
        """
        if not self._msp:
            return 0
        count = 0
        for entity in entities:
            try:
                entity.dxf.layer = target_layer
                count += 1
            except Exception:
                pass
        return count

    def move_dim_text_to_layer(self, dim_layer: str = "DIMENSIONS",
                               text_layer: str = "TEXT") -> int:
        """标注/文字一键归DIM层

        Returns:
            int: 归层数量
        """
        if not self._msp:
            return 0
        count = 0
        for entity in self._msp:
            etype = entity.dxftype()
            try:
                if etype == "TEXT" or etype == "MTEXT":
                    entity.dxf.layer = text_layer
                    count += 1
                elif etype in ("DIMENSION", "LEADER"):
                    entity.dxf.layer = dim_layer
                    count += 1
            except Exception:
                pass
        return count

    def batch_move_to_layer(self, selections: List[Dict]) -> int:
        """批量移动图层 - 按条件批量移动实体

        Args:
            selections: [{"entities": [...], "layer": "目标图层"}, ...]

        Returns:
            int: 移动数量
        """
        if not self._msp:
            return 0
        count = 0
        for sel in selections:
            layer = sel.get("layer", "0")
            entities = sel.get("entities", [])
            for entity in entities:
                try:
                    entity.dxf.layer = layer
                    count += 1
                except Exception:
                    pass
        return count

    def move_by_type_to_layer(self, entity_type: str, target_layer: str) -> int:
        """按实体类型移动图层

        Args:
            entity_type: 实体类型（LINE, CIRCLE, LWPOLYLINE, TEXT, etc.）
            target_layer: 目标图层

        Returns:
            int: 移动数量
        """
        if not self._msp:
            return 0
        count = 0
        for entity in list(self._msp.query(entity_type)):
            try:
                entity.dxf.layer = target_layer
                count += 1
            except Exception:
                pass
        return count

    # ========================================================================
    # 图层信息
    # ========================================================================

    def get_layer_list(self) -> List[Dict]:
        """获取所有图层信息"""
        if not self._doc:
            return []
        layers = []
        for layer in self._doc.layers:
            try:
                layers.append({
                    "name": layer.dxf.name,
                    "color": layer.color,
                    "linetype": layer.dxf.linetype,
                    "on": not layer.is_off(),
                    "locked": layer.is_locked(),
                    "frozen": layer.is_frozen(),
                    "entity_count": self._count_entities_on_layer(layer.dxf.name),
                })
            except Exception:
                pass
        return layers

    def set_layer_on(self, name: str, on: bool) -> bool:
        """开关指定图层 (on=True 开 / False 关)"""
        if not self._doc:
            return False
        try:
            if name in self._doc.layers:
                self._doc.layers.get(name).off = not on
                return True
        except Exception:
            pass
        return False

    def set_layer_locked(self, name: str, locked: bool) -> bool:
        """锁定/解锁指定图层 (locked=True 锁定 / False 解锁)"""
        if not self._doc:
            return False
        try:
            if name in self._doc.layers:
                self._doc.layers.get(name).lock = locked
                return True
        except Exception:
            pass
        return False

    def _count_entities_on_layer(self, layer_name: str) -> int:
        """统计图层上的实体数量"""
        if not self._msp:
            return 0
        count = 0
        for entity in self._msp:
            if entity.dxf.layer == layer_name:
                count += 1
        return count

    def create_standard_layers(self) -> int:
        """创建端子模具标准图层"""
        if not self._doc:
            return 0
        count = 0
        for name, props in self.TERMINAL_DEFAULT_LAYERS.items():
            try:
                if name not in self._doc.layers:
                    self._doc.layers.new(name=name, dxfattribs={
                        "color": props["color"],
                        "linetype": props["linetype"],
                    })
                    count += 1
            except Exception:
                pass
        return count

    def rename_layer(self, old_name: str, new_name: str) -> bool:
        """重命名图层"""
        if not self._doc:
            return False
        try:
            if old_name in self._doc.layers:
                layer = self._doc.layers.get(old_name)
                layer.dxf.name = new_name
                return True
        except Exception:
            pass
        return False

    def delete_empty_layers(self) -> int:
        """删除空图层"""
        if not self._doc:
            return 0
        count = 0
        for layer in list(self._doc.layers):
            if layer.dxf.name in ("0", "Defpoints"):
                continue
            if self._count_entities_on_layer(layer.dxf.name) == 0:
                try:
                    self._doc.layers.remove(layer.dxf.name)
                    count += 1
                except Exception:
                    pass
        return count

    # ========================================================================
    # 快捷键映射
    # ========================================================================

    def set_shortcut(self, action: str, key_combo: str):
        """设置快捷键"""
        self._shortcuts[action] = key_combo

    def get_shortcuts(self) -> Dict[str, str]:
        """获取所有快捷键映射"""
        defaults = {
            "图层全开": "Ctrl+Shift+A",
            "图层全关": "Ctrl+Shift+D",
            "图层锁定": "Ctrl+L",
            "图层解锁": "Ctrl+Shift+L",
            "单独开启图层": "Ctrl+Alt+S",
            "归DIM层": "Ctrl+Shift+M",
            "归当前层": "Ctrl+Shift+C",
            "创建标准图层": "Ctrl+Alt+N",
        }
        defaults.update(self._shortcuts)
        return defaults

    def execute_shortcut(self, action: str) -> dict:
        """执行快捷键对应的操作"""
        actions = {
            "图层全开": self.all_layers_on,
            "图层全关": self.all_layers_off,
            "图层锁定": lambda: self.layer_lock(True),
            "图层解锁": lambda: self.layer_lock(False),
            "归DIM层": self.move_dim_text_to_layer,
            "创建标准图层": self.create_standard_layers,
        }
        func = actions.get(action)
        if func:
            result = func()
            return {"success": True, "action": action, "result": result}
        return {"success": False, "error": f"未知操作: {action}"}


# 单例
_layer_manager = None


def get_layer_manager() -> LayerManager:
    global _layer_manager
    if _layer_manager is None:
        _layer_manager = LayerManager()
    return _layer_manager