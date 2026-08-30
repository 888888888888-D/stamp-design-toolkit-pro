"""
AI智能工作台模块
提供Function Calling工具调度、自定义命令管理和工作台聊天功能
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable

from core.logger import logger


@dataclass
class WorkbenchContext:
    session_id: str = ""
    current_project: dict = field(default_factory=dict)
    current_material: dict = field(default_factory=dict)
    calculation_results: dict = field(default_factory=dict)
    design_params: dict = field(default_factory=dict)
    active_tools: list = field(default_factory=list)


class ToolDispatcher:
    """Function Calling 工具调度器 - 单例模式"""

    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls, *args, **kwargs)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._tools = {}
        self._register_default_tools()
        self._initialized = True

    def _register_default_tools(self):
        self.register_tool("calculate", self._tool_calculate,
                           "执行冲压模具计算", {
                               "type": {"type": "string", "enum": ["punch_force", "bend_force", "draw_force", "springback", "layout", "die_size", "punch_length", "closing_height"], "description": "计算类型"},
                               "params": {"type": "object", "description": "计算参数"}
                           })
        self.register_tool("search_material", self._tool_search_material,
                           "搜索材料数据", {
                               "keyword": {"type": "string", "description": "搜索关键词"}
                           })
        self.register_tool("get_standard", self._tool_get_standard,
                           "查询标准数据", {
                               "standard_type": {"type": "string", "description": "标准类型"},
                               "query": {"type": "string", "description": "查询内容"}
                           })
        self.register_tool("estimate_cost", self._tool_estimate_cost,
                           "估算成本", {
                               "material": {"type": "string", "description": "材料名称"},
                               "thickness": {"type": "number", "description": "板厚"},
                               "area": {"type": "number", "description": "面积"},
                               "quantity": {"type": "integer", "description": "数量"}
                           })
        self.register_tool("generate_design", self._tool_generate_design,
                           "生成模具设计", {
                               "part_thickness": {"type": "number", "description": "零件厚度"},
                               "part_material": {"type": "string", "description": "零件材料"},
                               "production_volume": {"type": "string", "enum": ["low", "medium", "high"], "description": "生产批量"}
                           })
        # ========== 端子专属 Function Calling 工具 ==========
        self._register_terminal_tools()

    def _register_terminal_tools(self):
        """注册端子专属 Function Calling 工具"""
        self.register_tool("terminal_unfold_calc", self._tool_terminal_unfold_calc,
                           "端子展开计算 - 计算端子折弯展开长度、回弹补偿量、冲压力等", {
                               "terminal_type": {"type": "string", "enum": ["faston", "power_insert", "crimp", "spring_contact", "idc", "ground", "thermostat", "general"], "description": "端子类型"},
                               "material": {"type": "string", "description": "材料牌号，如C5191、H62、T2等"},
                               "thickness": {"type": "number", "description": "材料厚度(mm)"},
                               "bend_angle": {"type": "number", "description": "折弯角度(度)"},
                               "bend_radius": {"type": "number", "description": "折弯内半径(mm)"},
                               "leg1_length": {"type": "number", "description": "第一段长度(mm)"},
                               "leg2_length": {"type": "number", "description": "第二段长度(mm)"},
                               "contact_width": {"type": "number", "description": "接触宽度(mm)，仅快接端子/弹片端子需要"},
                               "spring_length": {"type": "number", "description": "弹簧/弹片长度(mm)，仅快接端子/弹片端子需要"},
                               "slot_width": {"type": "number", "description": "槽宽/挠度(mm)，仅快接端子/弹片端子需要"},
                               "num_contacts": {"type": "integer", "description": "接触点数，仅快接端子需要"}
                           })
        self.register_tool("terminal_layout_generate", self._tool_terminal_layout_generate,
                           "端子排样生成 - 根据端子参数自动生成排样方案，含利用率、工位数、成本对比", {
                               "terminal_type": {"type": "string", "description": "端子类型"},
                               "material_thickness": {"type": "number", "description": "材料厚度(mm)"},
                               "part_width": {"type": "number", "description": "零件宽度(mm)"},
                               "part_length": {"type": "number", "description": "零件长度(mm)"},
                               "strip_width": {"type": "number", "description": "料宽(mm)"},
                               "layout_type": {"type": "string", "enum": ["single", "double", "staggered", "flip", "multi_row"], "description": "排样方式"},
                               "stations": {"type": "integer", "description": "工位数"},
                               "press_speed": {"type": "integer", "description": "冲速(SPM)"}
                           })
        self.register_tool("terminal_defect_diagnosis", self._tool_terminal_defect_diagnosis,
                           "端子缺陷排查 - 根据症状诊断端子冲压缺陷，输出模具调整方案和工艺优化建议", {
                               "terminal_type": {"type": "string", "description": "端子类型"},
                               "symptoms": {"type": "string", "description": "缺陷症状描述，用逗号分隔，如：毛刺,回弹,裂纹"}
                           })
        self.register_tool("terminal_cost_calc", self._tool_terminal_cost_calc,
                           "端子成本核算 - 计算端子产品材料成本、电镀成本、加工成本、模具报价及盈亏平衡点", {
                               "terminal_type": {"type": "string", "description": "端子类型"},
                               "material": {"type": "string", "description": "材料牌号"},
                               "length": {"type": "number", "description": "端子长度(mm)"},
                               "width": {"type": "number", "description": "端子宽度(mm)"},
                               "thickness": {"type": "number", "description": "材料厚度(mm)"},
                               "plating": {"type": "string", "description": "电镀工艺，如Sn、SnCu、Au、Ag、Ni"},
                               "plating_thickness": {"type": "number", "description": "电镀厚度(μm)"},
                               "units": {"type": "number", "description": "产量(万件)"},
                               "stations": {"type": "integer", "description": "模具工位数"}
                           })

    def register_tool(self, name: str, handler: Callable, description: str,
                      parameters: dict):
        self._tools[name] = {
            "name": name,
            "description": description,
            "parameters": parameters,
            "handler": handler
        }

    def get_tool_definitions(self) -> list:
        return [
            {
                "type": "function",
                "function": {
                    "name": info["name"],
                    "description": info["description"],
                    "parameters": {
                        "type": "object",
                        "properties": info["parameters"],
                        "required": list(info["parameters"].keys())
                    }
                }
            }
            for info in self._tools.values()
        ]

    def dispatch(self, tool_name: str, arguments: dict) -> dict:
        if tool_name not in self._tools:
            return {"error": f"未知工具: {tool_name}"}
        try:
            return self._tools[tool_name]["handler"](**arguments)
        except Exception:
            logger.exception("AI 工作台操作失败")
            return {"error": "AI 工作台操作失败，请稍后重试"}

    def _tool_calculate(self, type: str, params: dict) -> dict:
        from backend.calculation_engine import CalcType, get_engine
        engine = get_engine()
        calc_type = CalcType[type.upper()]
        result = engine.calculate(calc_type, params)
        return {"success": result.success, "values": result.values, "error": result.error}

    def _tool_search_material(self, keyword: str) -> dict:
        from backend.database import get_db
        db = get_db()
        materials = db.search_materials(keyword)
        return {"count": len(materials), "materials": materials}

    def _tool_get_standard(self, standard_type: str, query: str) -> dict:
        from backend.handbook_knowledge import HandbookKnowledge
        hb = HandbookKnowledge()
        st = (standard_type or "").lower()
        data = "请参考模具设计手册"
        try:
            if "tolerance" in st or "公差" in st:
                # query 形如 "IT7 50"（等级 + 基本尺寸）
                parts = (query or "").replace(",", " ").split()
                grade = next((p for p in parts if p.upper().startswith("IT")), "IT7")
                size = next((p for p in parts
                             if any(c.isdigit() for c in p) and not p.upper().startswith("IT")), "10")
                data = {"tolerance": hb.get_tolerance(grade.upper(), float(size))}
            elif "steel" in st or "模具钢" in st:
                data = hb.get_die_steel(query or "SKD11")
            elif "part" in st or "标准件" in st:
                data = hb.get_standard_parts(query or None)
            elif "k_factor" in st or "k因子" in st or "中性层" in st:
                data = {"k_factor": hb.get_k_factor(query or "SPCC")}
            elif "gap" in st or "间隙" in st:
                # query 形如 "SPCC 1.0"（材料 + 料厚）
                parts = (query or "").split()
                mat_name = parts[0] if parts else "SPCC"
                thick = next((float(p) for p in parts[1:] if p.replace(".", "").isdigit()), 1.0)
                data = {"punching_gap": hb.get_punching_gap(mat_name, thick)}
            elif "press" in st or "压力机" in st or "设备" in st:
                data = hb.get_press_params()
            elif "bend" in st or "折弯" in st or "弯曲" in st:
                data = hb.get_bend_force_formula(query or "V_bend")
            elif "layout" in st or "排样" in st:
                data = {"layout_types": hb.get_layout_types()}
            elif "carrier" in st or "载体" in st:
                data = {"carrier_types": hb.get_carrier_types()}
        except Exception:
            logger.exception("[ai_workbench] 标准查询失败")
            data = "查询失败，请参考模具设计手册"
        return {"type": standard_type, "query": query, "data": data}

    def _tool_estimate_cost(self, material: str, thickness: float,
                            area: float, quantity: int) -> dict:
        from backend.cost_estimator import CostEstimator
        estimator = CostEstimator()
        mat = {"density": 7.85, "unit_price": 8.0, "utilization": 0.75}
        material_cost = estimator.estimate_material_cost(mat, thickness, area, quantity)
        processing_cost = estimator.estimate_processing_cost("CNC加工", "medium", quantity)
        result = estimator.estimate_total_cost(material_cost, processing_cost)
        return {
            "material_cost": result.material_cost,
            "processing_cost": result.processing_cost,
            "total_cost": result.total_cost
        }

    def _tool_generate_design(self, part_thickness: float, part_material: str,
                              production_volume: str) -> dict:
        from backend.punch_die_generator import PunchDieGenerator
        generator = PunchDieGenerator()
        components = generator.generate_die_set(part_thickness, part_material, production_volume)
        return {
            "component_count": len(components),
            "components": [
                {"name": c.name, "type": c.component_type, "material": c.material}
                for c in components
            ]
        }

    # ========== 端子专属工具处理函数 ==========

    def _tool_terminal_unfold_calc(self, terminal_type: str, material: str,
                                    thickness: float, bend_angle: float = 90,
                                    bend_radius: float = 0.3, leg1_length: float = 10,
                                    leg2_length: float = 8, contact_width: float = 5,
                                    spring_length: float = 10, slot_width: float = 2,
                                    num_contacts: int = 2) -> dict:
        """端子展开计算"""
        try:
            from backend.calculation.engine import TerminalCalculationEngine
            engine = TerminalCalculationEngine()

            if terminal_type == "faston":
                result = engine.calc_faston_terminal(
                    material, thickness, contact_width, spring_length, slot_width, num_contacts
                )
                return {"type": "faston_terminal", "results": result}
            elif terminal_type == "power_insert":
                result = engine.calc_power_insert(
                    material, thickness, leg2_length, leg1_length,
                    [bend_angle, bend_angle], [bend_radius, bend_radius]
                )
                return {"type": "power_insert", "results": result}
            elif terminal_type == "crimp":
                result = engine.calc_crimp_terminal(
                    material, thickness, slot_width / 2, slot_width, spring_length
                )
                return {"type": "crimp_terminal", "results": result}
            elif terminal_type == "spring_contact":
                result = engine.calc_spring_contact(
                    material, thickness, spring_length, contact_width, slot_width
                )
                return {"type": "spring_contact", "results": result}
            elif terminal_type == "idc":
                result = engine.calc_idc_terminal(material, thickness, 0.8, num_contacts)
                return {"type": "idc_terminal", "results": result}
            elif terminal_type == "ground":
                result = engine.calc_ground_terminal(
                    material, thickness, 4.0, leg1_length * leg2_length / 100
                )
                return {"type": "ground_terminal", "results": result}
            elif terminal_type == "thermostat":
                result = engine.calc_thermostat_terminal(material, thickness, 10.0)
                return {"type": "thermostat_terminal", "results": result}
            else:
                result = engine.calc_l_bend(material, thickness, leg1_length, leg2_length, bend_radius, bend_angle)
                springback = engine.calc_springback(material, thickness, bend_radius, bend_angle)
                return {
                    "type": "general_bend",
                    "unfolded_length": round(result.unfolded_length, 3),
                    "k_factor": round(result.details.get("k_factor", 0), 3),
                    "springback_angle": round(springback.springback_angle, 2),
                    "compensated_angle": round(springback.compensated_angle, 2),
                }
        except Exception:
            logger.exception("端子展开计算失败")
            return {"error": "端子展开计算失败，请稍后重试"}

    def _tool_terminal_layout_generate(self, terminal_type: str, material_thickness: float,
                                        part_width: float, part_length: float,
                                        strip_width: float = 50, layout_type: str = "single",
                                        stations: int = 5, press_speed: int = 400) -> dict:
        """端子排样生成"""
        try:
            from backend.design.strip_layout import StripLayoutConfig, TerminalStripLayout
            layout = TerminalStripLayout()
            config = StripLayoutConfig(
                material_thickness=material_thickness,
                part_width=part_width,
                part_length=part_length,
                strip_width=strip_width,
                layout_type=layout_type,
                stations=stations,
                press_speed=press_speed,
            )
            result = layout.calculate_layout(config)
            recommendation = layout.recommend_best_layout(config)

            return {
                "best_layout": {
                    "type": result.layout_type,
                    "utilization_rate": round(result.utilization_rate, 1),
                    "step_distance": round(result.step_distance, 2),
                    "strip_width": round(result.strip_width, 2),
                    "edge_margin": round(result.edge_margin, 2),
                    "parts_per_row": result.parts_per_row,
                    "total_stations": result.total_stations,
                    "warnings": result.warnings,
                },
                "recommendation": {
                    "recommended_type": recommendation.get("recommendation", layout_type),
                    "score": round(recommendation.get("score_details", {}).get("score", 0), 2),
                }
            }
        except Exception:
            logger.exception("排样生成失败")
            return {"error": "排样生成失败，请稍后重试"}

    def _tool_terminal_defect_diagnosis(self, terminal_type: str, symptoms: str) -> dict:
        """端子缺陷排查"""
        try:
            from backend.quality.control import TerminalQualityControl
            qc = TerminalQualityControl()
            symptom_list = [s.strip() for s in symptoms.split(",") if s.strip()]
            results = qc.diagnose_defect(symptom_list)

            if not results:
                return {"message": "未找到匹配的缺陷诊断结果，建议提供更多症状描述"}

            return {
                "diagnosis_count": len(results),
                "top_diagnosis": results[0] if results else None,
                "all_diagnoses": results[:3],
            }
        except Exception:
            logger.exception("缺陷诊断失败")
            return {"error": "缺陷诊断失败，请稍后重试"}

    def _tool_terminal_cost_calc(self, terminal_type: str, material: str,
                                   length: float, width: float, thickness: float,
                                   plating: str = "Sn", plating_thickness: float = 2.0,
                                   units: float = 100, stations: int = 5) -> dict:
        """端子成本核算"""
        try:
            from backend.cost.calculator import TerminalCostCalculator
            calc = TerminalCostCalculator()
            actual_units = int(units * 10000)

            surface_area = (length * width * 2 + length * thickness * 2 + width * thickness * 2) / 100
            material_cost = calc.calculate_material_cost(material, length, width, thickness, actual_units)
            plating_cost = calc.calculate_plating_cost(plating, plating_thickness, surface_area, actual_units)
            process_cost = calc.calculate_process_cost(
                [{"type": "blanking"}, {"type": "bending"}, {"type": "forming"}, {"type": "cutting"}],
                actual_units
            )
            packaging_cost = calc.calculate_packaging_cost(actual_units)
            total_cost = calc.calculate_total_product_cost(material_cost, plating_cost, process_cost, packaging_cost)
            unit_price = calc.calculate_unit_price(total_cost, actual_units)
            die_cost = calc.calculate_die_cost(stations, width * 2, length * stations, "standard", "SKD11", "TiN")
            die_quotation = calc.calculate_die_quotation(die_cost)
            break_even = calc.calculate_break_even(die_cost, unit_price * 0.8)

            return {
                "terminal_type": terminal_type,
                "cost_breakdown": {
                    "material_cost": round(material_cost, 2),
                    "plating_cost": round(plating_cost, 2),
                    "process_cost": round(process_cost, 2),
                    "packaging_cost": round(packaging_cost, 2),
                    "total_cost": round(total_cost, 2),
                },
                "unit_price": round(unit_price, 4),
                "die_cost": round(die_cost, 2),
                "die_quotation": round(die_quotation, 2),
                "break_even_units": break_even,
            }
        except Exception:
            logger.exception("成本核算失败")
            return {"error": "成本核算失败，请稍后重试"}


class CustomCommandManager:
    """自定义命令管理器 - 单例模式"""

    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls, *args, **kwargs)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._commands = {}
        self._register_default_commands()
        self._initialized = True

    def _register_default_commands(self):
        self.register_command("计算冲裁力", "快速计算冲裁力，参数：材料抗剪强度(MPa), 板厚(mm), 周长(mm)")
        self.register_command("查询材料", "查询材料库中的材料信息，参数：关键词")
        self.register_command("成本估算", "估算模具制造成本，参数：材料, 厚度, 面积, 数量")
        self.register_command("设计报告", "生成模具设计报告，参数：项目名称")
        self.register_command("图纸审核", "对图纸进行AI审核，参数：图纸路径")
        # ========== 端子专属命令 ==========
        self.register_command("端子工艺评审", "对端子工艺方案进行专业评审，参数：端子类型, 材料, 厚度, 工艺方案描述")
        self.register_command("端子排样设计", "根据端子参数设计排样方案，参数：端子类型, 零件尺寸, 料宽, 排样方式")
        self.register_command("端子缺陷排查", "诊断端子冲压缺陷，参数：端子类型, 缺陷症状描述")
        self.register_command("端子成本核算", "计算端子产品成本和模具报价，参数：端子类型, 材料, 尺寸, 产量")
        self.register_command("端子材料选型", "根据性能要求推荐端子材料，参数：导电率要求, 弹性要求, 成本要求")
        self.register_command("端子图纸审核", "审核端子模具图纸，参数：端子类型, 图纸参数描述")

    def register_command(self, name: str, description: str):
        self._commands[name] = {
            "name": name,
            "description": description,
            "created_at": datetime.now().isoformat()
        }

    def get_command(self, name: str) -> dict:
        return self._commands.get(name, {})

    def get_all_commands(self) -> list:
        return list(self._commands.values())

    def execute_command(self, name: str, params: dict = None) -> dict:
        command = self._commands.get(name)
        if not command:
            return {"error": f"未知命令: {name}"}
        return {
            "command": name,
            "params": params,
            "result": "命令已执行",
            "timestamp": datetime.now().isoformat()
        }


class WorkbenchChatManager:
    """工作台聊天管理器"""

    def __init__(self):
        self._conversations = {}

    def start_conversation(self, session_id: str, title: str = "新对话") -> str:
        self._conversations[session_id] = {
            "id": session_id,
            "title": title,
            "messages": [],
            "context": WorkbenchContext(session_id=session_id),
            "created_at": datetime.now().isoformat()
        }
        return session_id

    def add_message(self, session_id: str, role: str, content: str):
        if session_id not in self._conversations:
            self.start_conversation(session_id)
        self._conversations[session_id]["messages"].append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })

    def get_context(self, session_id: str) -> WorkbenchContext:
        if session_id not in self._conversations:
            self.start_conversation(session_id)
        return self._conversations[session_id]["context"]

    def update_context(self, session_id: str, **kwargs):
        ctx = self.get_context(session_id)
        for key, value in kwargs.items():
            if hasattr(ctx, key):
                setattr(ctx, key, value)

    def get_history(self, session_id: str) -> list:
        if session_id not in self._conversations:
            return []
        return self._conversations[session_id]["messages"]


class AIWorkbench:
    """AI智能工作台统一入口 - 单例模式"""

    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls, *args, **kwargs)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.tool_dispatcher = ToolDispatcher()
        self.command_manager = CustomCommandManager()
        self.chat_manager = WorkbenchChatManager()
        self._active_session = None
        self._initialized = True

    def start_session(self, title: str = "新对话") -> str:
        session_id = f"wb_{int(datetime.now().timestamp() * 1000)}"
        self._active_session = session_id
        return self.chat_manager.start_conversation(session_id, title)

    def process_message(self, message: str, session_id: str = None) -> dict:
        """处理用户消息"""
        if session_id is None:
            session_id = self._active_session
        if session_id is None:
            session_id = self.start_session()

        self.chat_manager.add_message(session_id, "user", message)

        tools = self.tool_dispatcher.get_tool_definitions()

        return {
            "session_id": session_id,
            "message": message,
            "available_tools": tools,
            "context": self.chat_manager.get_context(session_id)
        }

    def execute_tool(self, tool_name: str, arguments: dict) -> dict:
        return self.tool_dispatcher.dispatch(tool_name, arguments)

    def execute_command(self, command_name: str, params: dict = None) -> dict:
        return self.command_manager.execute_command(command_name, params)

    # ------------------------------------------------------------------
    # 模具设计建议（基于本地设计知识库，不依赖 LLM）
    # ------------------------------------------------------------------
    _CALC_TYPE_NAMES = {
        "punch_force": "冲裁力计算",
        "bend_force": "弯曲力计算",
        "draw_force": "拉伸力计算",
        "springback": "回弹补偿计算",
        "layout": "排样设计",
        "die_size": "凹模尺寸计算",
        "punch_length": "凸模长度计算",
        "closing_height": "闭合高度计算",
        "die_life": "模具寿命估算",
    }

    def suggest(self, params: dict) -> dict:
        """基于本地设计知识库生成模具设计建议。

        Args:
            params: {"calc_type": "punch_force", "params": {material, thickness, ...}}

        Returns:
            {"suggestion": Markdown 建议文本, "suggestions": [备选方案...]}
        """
        params = params or {}
        calc_type = str(params.get("calc_type", "")).lower()
        # 兼容两种入参格式：
        #   嵌套：{"calc_type": ..., "params": {...}}（前端原始格式）
        #   扁平：{material, thickness, ...}（API 层展开后格式）
        if isinstance(params.get("params"), dict):
            calc_params = params["params"]
        else:
            calc_params = {k: v for k, v in params.items() if k != "calc_type"}

        material = str(
            calc_params.get("material")
            or calc_params.get("material_name")
            or calc_params.get("material_type")
            or "SPCC"
        )
        thickness = self._to_float(
            calc_params.get("thickness")
            or calc_params.get("t")
            or calc_params.get("material_thickness")
            or calc_params.get("板厚")
        ) or 1.0

        calc_name = self._CALC_TYPE_NAMES.get(calc_type, calc_type or "模具设计")

        # ---- 收集手册知识（单项失败不影响整体） ----
        facts: list[str] = []
        alternatives: list[str] = []

        gap_pct = self._safe(lambda: self._handbook().get_punching_gap(material, thickness))
        if gap_pct:
            gap_mm = round(thickness * gap_pct / 100, 3)
            facts.append(f"- **冲裁间隙（单边）**：{gap_pct:.1f}% × t = **{gap_mm} mm**")
            alternatives.append(
                f"间隙方案 A（标准）：单边间隙 {gap_mm} mm（{gap_pct:.1f}%t），"
                f"适用于普通冲裁，刃磨寿命均衡"
            )
            alternatives.append(
                f"间隙方案 B（精密）：单边间隙取 {round(gap_mm * 0.7, 3)} mm（约 {gap_pct * 0.7:.1f}%t），"
                f"毛刺更小但刃磨寿命略降，适合外观要求高的零件"
            )

        k_factor = self._safe(lambda: self._handbook().get_k_factor(material, thickness))
        if k_factor:
            facts.append(f"- **弯曲中性层 K 因子**：{k_factor:.3f}")

        min_r = self._safe(lambda: self._handbook().get_min_bend_radius(material))
        if min_r:
            facts.append(f"- **最小弯曲半径**：{min_r:.1f} × t = {round(min_r * thickness, 2)} mm")

        bridge = self._safe(lambda: self._handbook().get_bridge_and_edge(thickness))
        if isinstance(bridge, dict):
            facts.append(
                f"- **排样搭边**：工件间 {bridge.get('between')} mm / 边缘 {bridge.get('edge')} mm"
            )

        shear = self._safe(lambda: self._handbook().get_shear_strength(material))
        if shear:
            facts.append(f"- **材料抗剪强度**：{shear:.0f} MPa")

        speed = self._safe(lambda: self._handbook().get_punching_speed(thickness))
        if speed:
            facts.append(f"- **推荐冲裁速度**：{speed} SPM")

        lube = self._safe(lambda: self._handbook().get_lubrication_recommendation(material))
        if isinstance(lube, dict):
            facts.append(
                f"- **润滑建议**：{lube.get('method')}（粘度 {lube.get('viscosity')}）"
            )

        # ---- 模具结构推荐（复用本地工具链） ----
        design = self.tool_dispatcher.dispatch("generate_design", {
            "part_thickness": thickness,
            "part_material": material,
            "production_volume": "medium",
        })
        design_lines: list[str] = []
        if isinstance(design, dict) and design.get("components"):
            for c in design["components"][:6]:
                design_lines.append(
                    f"  - {c.get('name')}（{c.get('type')}，{c.get('material')}）"
                )
            alternatives.append(
                "模具钢方案：凸模/凹模推荐 SKD11（HRC58-62，高耐磨冷作模具）；"
                "批量大于 50 万件时建议升级 DC53 或硬质合金 YG15"
            )

        # ---- 组装 Markdown 建议 ----
        parts = [f"### {calc_name} · 设计建议", ""]
        parts.append(f"基于材料 **{material}**（厚度 {thickness} mm）的工艺参数建议：")
        parts.append("")
        if facts:
            parts.append("#### 关键工艺参数")
            parts.extend(facts)
            parts.append("")

        if design_lines:
            parts.append("#### 推荐模具结构")
            parts.extend(design_lines)
            parts.append("")

        # 按计算类型补充针对性建议
        type_tip = self._type_specific_tip(calc_type, thickness)
        if type_tip:
            parts.append("#### 工艺要点")
            parts.append(type_tip)
            parts.append("")

        parts.append(
            "> 以上建议由本地设计知识库（模具设计手册数据）生成，"
            "配置 AI 密钥后可获得结合具体参数的 LLM 深度分析。"
        )

        return {
            "suggestion": "\n".join(parts),
            "suggestions": alternatives,
            "calc_type": calc_type,
            "material": material,
            "thickness": thickness,
        }

    def _type_specific_tip(self, calc_type: str, thickness: float) -> str:
        tips = {
            "punch_force": (
                "- 冲裁力建议按 1.3 倍安全系数选择压力机吨位\n"
                "- 卸料力约为冲裁力的 5%~8%，顶件力约 4%~6%，需一并计入设备吨位"
            ),
            "bend_force": (
                f"- V 弯时凹模开口宽度建议取 8t~12t（当前约 {round(thickness * 8, 1)}~{round(thickness * 12, 1)} mm）\n"
                f"- 弯曲件直边高度应 ≥ 2t + 凹模圆角，否则需增加工艺余料后切除"
            ),
            "draw_force": (
                "- 拉伸系数建议逐次递减，首次拉伸取 0.5~0.6，后续每次 0.75~0.85\n"
                "- 相对厚度 t/D×100 < 1.5 时必须使用压边圈"
            ),
            "springback": (
                f"- 回弹补偿常用手段：凸模 R 减小一个回弹量、或角度预偏 1°~3°\n"
                f"- 厚度 {thickness} mm 板料建议优先采用校正弯曲替代自由弯曲以减小回弹"
            ),
            "layout": (
                "- 排样优先考虑双排或对排以提高材料利用率（目标 ≥ 75%）\n"
                "- 载体形式：精密零件用双边载体，普通件可用单边载体"
            ),
            "die_size": (
                "- 凹模刃口直壁高度建议 3~8 mm，锥面后角 0.5°~1.5°（线切割常用 0.5°）\n"
                "- 凹模壁厚按冲裁力校核，最小壁厚 ≥ 1.5 倍刃口直壁高度"
            ),
            "punch_length": (
                "- 凸模总长 = 固定板厚 + 卸料板厚 + 导板厚 + 工件厚 + 修磨量(3~5 mm)\n"
                "- 细长凸模（长径比 > 10）需加护套保护防失稳"
            ),
            "closing_height": (
                "- 模具闭合高度应介于压力机最大/最小装模高度之间，并留 5~10 mm 调整余量\n"
                "- 优先通过垫板调节，避免依赖压力机螺杆极限行程"
            ),
            "die_life": (
                "- 提升寿命三板斧：合理间隙（偏精密侧）、刃口涂层 TiN/TiCN、定期刃磨\n"
                "- 建议建立刃磨档案，按冲次（而非按毛刺目测）安排刃磨周期"
            ),
        }
        return tips.get(calc_type, "")

    def _handbook(self):
        from backend.handbook_knowledge import HandbookKnowledge
        return HandbookKnowledge()

    @staticmethod
    def _to_float(v) -> float | None:
        try:
            return float(v)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _safe(fn) -> object:
        try:
            return fn()
        except Exception:
            return None
