"""CAD 绘图服务 —— 封装 backend.auto_cad_drawer / terminal_cad_drawer / punch_die_generator / mold_base_selector / nitrogen_spring_selector / high_speed_progressive_die / mcp_3d_service"""

from __future__ import annotations

from typing import Any

from core.logger import logger


class CADService:
    """CAD 绘图服务"""

    def __init__(self) -> None:
        self._auto_drawer = None
        self._terminal_drawer = None
        self._punch_gen = None
        self._mold_base_sel = None
        self._spring_sel = None
        self._high_speed_die = None
        self._mcp_3d = None

    @property
    def auto_drawer(self):
        if self._auto_drawer is None:
            try:
                from backend.auto_cad_drawer import AutoCADDrawer
                self._auto_drawer = AutoCADDrawer()
            except Exception:
                logger.exception("初始化 AutoCADDrawer 失败")
        return self._auto_drawer

    @property
    def terminal_drawer(self):
        if self._terminal_drawer is None:
            try:
                from backend.cad.drawer import TerminalCADDrawer
                self._terminal_drawer = TerminalCADDrawer()
            except Exception:
                logger.exception("初始化 TerminalCADDrawer 失败")
        return self._terminal_drawer

    @property
    def punch_generator(self):
        if self._punch_gen is None:
            try:
                from backend.punch_die_generator import PunchDieGenerator
                self._punch_gen = PunchDieGenerator()
            except Exception:
                logger.exception("初始化 PunchDieGenerator 失败")
        return self._punch_gen

    @property
    def mold_base_selector(self):
        if self._mold_base_sel is None:
            try:
                from backend.mold_base_selector import MoldBaseSelector
                self._mold_base_sel = MoldBaseSelector()
            except Exception:
                logger.exception("初始化 MoldBaseSelector 失败")
        return self._mold_base_sel

    @property
    def nitrogen_spring_selector(self):
        if self._spring_sel is None:
            try:
                from backend.nitrogen_spring_selector import NitrogenSpringSelector
                self._spring_sel = NitrogenSpringSelector()
            except Exception:
                logger.exception("初始化 NitrogenSpringSelector 失败")
        return self._spring_sel

    @property
    def high_speed_progressive_die(self):
        if self._high_speed_die is None:
            try:
                from backend.high_speed_progressive_die import HighSpeedProgressiveDie
                self._high_speed_die = HighSpeedProgressiveDie()
            except Exception:
                logger.exception("初始化 HighSpeedProgressiveDie 失败")
        return self._high_speed_die

    @property
    def mcp_3d_service(self):
        if self._mcp_3d is None:
            try:
                from backend.mcp_3d_service import MCP3DService
                self._mcp_3d = MCP3DService()
            except Exception:
                logger.exception("初始化 MCP3DService 失败")
        return self._mcp_3d

    # ------------------------------------------------------------------
    # 自动绘图
    # ------------------------------------------------------------------
    def auto_draw(self, params: dict, output_path: str = "") -> str | None:
        try:
            if self.auto_drawer and hasattr(self.auto_drawer, "draw"):
                return self.auto_drawer.draw(params, output_path)
        except Exception as e:
            logger.warning(f"自动绘图失败: {e}")
        return None

    def generate_punch_die(self, params: dict) -> dict:
        """生成冲裁模具设计 —— 调用 PunchDieGenerator.generate_die_set()"""
        try:
            gen = self.punch_generator
            if gen is None:
                return {"error": "冲模生成器未初始化"}
            part_thickness = float(params.get("thickness", 1.0))
            part_material = str(params.get("material", "SPCC"))
            vol = params.get("production_volume", 0)
            # 生产批量映射：数值→后端期望的 low/medium/high
            if isinstance(vol, (int, float)):
                production_volume = "high" if vol >= 100000 else ("medium" if vol >= 10000 else "low")
            else:
                production_volume = str(vol)
            components = gen.generate_die_set(part_thickness, part_material, production_volume)
            # DieComponent dataclass → dict
            comp_list = []
            from dataclasses import asdict, is_dataclass
            for c in (components or []):
                if is_dataclass(c):
                    comp_list.append(asdict(c))
                elif isinstance(c, dict):
                    comp_list.append(c)
            return {
                "main_result": len(comp_list),
                "main_unit": "件",
                "main_label": "模具组件数",
                "auxiliary": {"组件清单": comp_list},
                "formula": "",
                "detail": f"材料: {part_material}, 板厚: {part_thickness}mm, 批量: {production_volume}",
                "safety_status": "",
            }
        except Exception:
            logger.exception("生成冲模失败")
            return {"error": "生成冲模失败，请稍后重试"}

    # ------------------------------------------------------------------
    # 模架/弹簧选型
    # ------------------------------------------------------------------
    def select_mold_base(self, params: dict) -> list[dict]:
        """模架选型 —— 调用 MoldBaseSelector.select_mold_base()"""
        try:
            sel = self.mold_base_selector
            if sel is None:
                return []
            die_length = float(params.get("die_length", 200))
            die_width = float(params.get("die_width", 160))
            die_height = float(params.get("die_height", params.get("thickness", 50)))
            mold_base_type = str(params.get("mold_type", "对角导柱"))
            # 中文→后端期望的英文类型
            type_map = {"对角导柱": "diagonal", "中间导柱": "center",
                        "后侧导柱": "back", "四导柱": "four_post"}
            mold_base_type = type_map.get(mold_base_type, mold_base_type)
            result = sel.select_mold_base(die_length, die_width, die_height, mold_base_type)
            return [result] if isinstance(result, dict) else (result or [])
        except Exception as e:
            logger.warning(f"模架选型失败: {e}")
            return []

    def select_nitrogen_spring(self, params: dict) -> list[dict]:
        """氮气弹簧选型 —— 调用 NitrogenSpringSelector.select_by_force()"""
        try:
            sel = self.nitrogen_spring_selector
            if sel is None:
                return []
            required_force = float(params.get("force", 5000))
            stroke = float(params.get("stroke", 20))
            results = sel.select_by_force(required_force, stroke)
            return results or []
        except Exception as e:
            logger.warning(f"氮气弹簧选型失败: {e}")
            return []

    # ------------------------------------------------------------------
    # 级进模
    # ------------------------------------------------------------------
    def design_progressive_die(self, params: dict) -> dict:
        """级进模设计 —— 调用 HighSpeedProgressiveDie.calculate_stations()"""
        try:
            die = self.high_speed_progressive_die
            if die is None:
                return {"error": "级进模引擎未初始化"}
            # 从 params 构建 operations 列表
            stations_count = int(params.get("stations", 6))
            operations = params.get("operations", [])
            if not operations:
                # 根据工位数生成默认工序列表
                default_ops = [
                    {"name": "冲孔", "type": "piercing", "description": "冲定位孔"},
                    {"name": "落料", "type": "blanking", "description": "外形落料"},
                    {"name": "成型", "type": "forming", "description": "弯曲成型"},
                    {"name": "切边", "type": "trimming", "description": "切边修整"},
                ]
                operations = default_ops[:max(1, stations_count - 2)]
            result = die.calculate_stations(operations)
            return result or {}
        except Exception:
            logger.exception("高速级进模设计失败")
            return {"error": "高速级进模设计失败，请稍后重试"}

    def calculate_strip_layout(self, params: dict) -> dict:
        """条料排样计算 —— 调用 HighSpeedProgressiveDie.generate_strip_layout()"""
        try:
            die = self.high_speed_progressive_die
            if die is None:
                return {"error": "级进模引擎未初始化"}
            part_data = {
                "width": float(params.get("part_width", 50)),
                "length": float(params.get("part_length", 100)),
                "shape": params.get("layout_type", "单排"),
            }
            strip_width = float(params.get("strip_width", 200))
            material = {
                "thickness": float(params.get("thickness", 1.0)),
                "name": str(params.get("material", "SUS304")),
            }
            result = die.generate_strip_layout(part_data, strip_width, material)
            return result or {}
        except Exception:
            logger.exception("排样计算失败")
            return {"error": "排样计算失败，请稍后重试"}

    # ------------------------------------------------------------------
    # 3D 服务
    # ------------------------------------------------------------------
    def verify_3d(self, model_path: str) -> dict:
        try:
            if self.mcp_3d_service and hasattr(self.mcp_3d_service, "verify"):
                return self.mcp_3d_service.verify(model_path) or {}
        except Exception as e:
            logger.warning(f"3D 验证失败: {e}")
        return {}

    def load_3d_model(self, model_path: str) -> bool:
        try:
            if self.mcp_3d_service and hasattr(self.mcp_3d_service, "load_model"):
                return self.mcp_3d_service.load_model(model_path)
        except Exception as e:
            logger.warning(f"加载 3D 模型失败: {e}")
        return False
