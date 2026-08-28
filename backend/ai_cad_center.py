"""
AI CAD智能能力中心 v2.0
提供NLP自然语言指令解析、Skill技能包执行、Plan/Act双安全模式、
多LLM模型调度、图纸智能审核等AI能力。
"""

import json
import re
from typing import Any, Optional, Callable

from core.logger import logger


class NLPCADParser:
    """NLP自然语言指令解析引擎 - 专为端子模具CAD场景优化"""

    # 端子行业专业词汇映射
    TERMINAL_KEYWORDS = {
        "冲裁线": {"action": "set_line_style", "category": "冲裁类"},
        "折弯线": {"action": "set_line_style", "category": "成型类"},
        "标注线": {"action": "set_line_style", "category": "标注辅助"},
        "结构线": {"action": "set_line_style", "category": "结构类"},
        "外形冲裁线": {"action": "set_line_style", "type": "外形冲裁线"},
        "内孔冲裁线": {"action": "set_line_style", "type": "内孔冲裁线"},
        "刃口线": {"action": "set_line_style", "type": "刃口线"},
        "折弯": {"action": "bend_calc", "category": "折弯计算"},
        "冲裁力": {"action": "punch_force_calc", "category": "冲裁力计算"},
        "回弹": {"action": "springback_calc", "category": "回弹计算"},
        "展开": {"action": "unfold_calc", "category": "展开计算"},
        "排样": {"action": "strip_layout", "category": "排样设计"},
        "步距": {"action": "strip_layout", "category": "排样设计"},
        "搭边": {"action": "strip_layout", "category": "排样设计"},
        "利用率": {"action": "material_utilization", "category": "材料利用率"},
        "字高": {"action": "text_height", "category": "文字处理"},
        "标注": {"action": "dimension", "category": "标注"},
        "公差": {"action": "tolerance", "category": "公差"},
        "图层": {"action": "layer", "category": "图层管理"},
        "导正孔": {"action": "insert_pilot_hole", "category": "标准件"},
        "导正针": {"action": "insert_guide_pin", "category": "标准件"},
        "冲头": {"action": "insert_punch", "category": "标准件"},
        "凹模": {"action": "insert_die", "category": "标准件"},
        "弹簧": {"action": "insert_spring", "category": "标准件"},
        "螺丝": {"action": "insert_screw", "category": "标准件"},
        "销钉": {"action": "insert_dowel", "category": "标准件"},
        "插簧": {"action": "terminal_design", "category": "端子设计", "type": "faston"},
        "FASTON": {"action": "terminal_design", "category": "端子设计", "type": "faston"},
        "快接": {"action": "terminal_design", "category": "端子设计", "type": "faston"},
        "电源插片": {"action": "terminal_design", "category": "端子设计", "type": "power_insert"},
        "冷压": {"action": "terminal_design", "category": "端子设计", "type": "crimp"},
        "弹片": {"action": "terminal_design", "category": "端子设计", "type": "spring_contact"},
        "PCB": {"action": "terminal_design", "category": "端子设计", "type": "pcb"},
        "刺破": {"action": "terminal_design", "category": "端子设计", "type": "idc"},
        "磷铜": {"action": "material_select", "category": "材料", "material": "C5191"},
        "C5191": {"action": "material_select", "category": "材料", "material": "C5191"},
        "黄铜": {"action": "material_select", "category": "材料", "material": "H62"},
        "H62": {"action": "material_select", "category": "材料", "material": "H62"},
        "H65": {"action": "material_select", "category": "材料", "material": "H65"},
        "紫铜": {"action": "material_select", "category": "材料", "material": "T2"},
        "T2": {"action": "material_select", "category": "材料", "material": "T2"},
        "不锈钢": {"action": "material_select", "category": "材料", "material": "304"},
        "304": {"action": "material_select", "category": "材料", "material": "304"},
        "SKD11": {"action": "material_select", "category": "材料", "material": "SKD11"},
        "Cr12MoV": {"action": "material_select", "category": "材料", "material": "Cr12MoV"},
        "DC53": {"action": "material_select", "category": "材料", "material": "DC53"},
        "级进模": {"action": "progressive_die", "category": "模具设计"},
        "单工序": {"action": "single_process", "category": "模具设计"},
        "复合模": {"action": "compound_die", "category": "模具设计"},
        "BOM": {"action": "bom_generate", "category": "BOM"},
        "报价": {"action": "quotation", "category": "报价"},
        "审核": {"action": "audit", "category": "审核"},
        "打印": {"action": "batch_print", "category": "批量出图"},
        "导出": {"action": "export", "category": "导出"},
        "PDF": {"action": "export_pdf", "category": "导出"},
        "DXF": {"action": "export_dxf", "category": "导出"},
    }

    # 颜色词汇映射
    COLOR_MAP = {
        "红": 1, "红色": 1,
        "黄": 2, "黄色": 2,
        "绿": 3, "绿色": 3,
        "青": 4, "青色": 4, "蓝": 4, "蓝色": 4,
        "紫": 5, "紫色": 5,
        "洋红": 6, "品红": 6,
        "白": 7, "白色": 7,
        "灰": 8, "灰色": 8,
        "黑": 0, "黑色": 0,
    }

    def parse(self, text: str) -> list:
        """解析自然语言指令，返回结构化操作列表"""
        operations = []

        # 规则1: 线条样式修改 - "把XX线改成YY色，线宽Zmm"
        style_match = re.search(r"(把|将|设置)?(.{2,10}?线)\s*(改|设置|调整)?为?\s*(\S{1,4}色?)\s*[,，]?\s*(线宽)?\s*([\d.]+)\s*mm", text)
        if style_match:
            line_type = style_match.group(2)
            color_name = style_match.group(4)
            line_width = float(style_match.group(6))
            color_idx = self.COLOR_MAP.get(color_name.replace("色", ""), 7)
            for kw, info in self.TERMINAL_KEYWORDS.items():
                if kw in line_type and info.get("action") == "set_line_style":
                    operations.append({
                        "action": "set_line_style",
                        "type": info.get("type", line_type),
                        "color": color_idx,
                        "line_width": line_width,
                        "raw": style_match.group(0)
                    })
                    break

        # 规则2: 尺寸修改 - "把字高改成Xmm" / "批量改字高Xmm"
        text_height_match = re.search(r"(字高|文字高度|标注字高)\s*(改|设置|调整)?为?\s*([\d.]+)\s*mm", text)
        if text_height_match:
            operations.append({
                "action": "set_text_height",
                "height": float(text_height_match.group(3)),
                "raw": text_height_match.group(0)
            })

        # 规则3: 冲裁力计算 - "计算冲裁力" / "冲裁力"
        if "冲裁力" in text:
            params = {}
            thickness_match = re.search(r"料厚\s*([\d.]+)\s*mm", text)
            if thickness_match:
                params["thickness"] = float(thickness_match.group(1))
            perimeter_match = re.search(r"周长\s*([\d.]+)\s*mm", text)
            if perimeter_match:
                params["perimeter"] = float(perimeter_match.group(1))
            material_match = re.search(r"材质\s*(\S+)", text)
            operations.append({
                "action": "calc_punch_force",
                "params": params,
                "raw": "计算冲裁力"
            })

        # 规则4: 回弹计算
        if "回弹" in text:
            params = {}
            angle_match = re.search(r"(\d{1,3})\s*度", text)
            if angle_match:
                params["bend_angle"] = float(angle_match.group(1))
            operations.append({
                "action": "calc_springback",
                "params": params,
                "raw": "计算回弹"
            })

        # 规则5: 插入标准件 - "在坐标(X,Y)处插入φX的导正孔"
        coord_match = re.search(r"坐标\s*\(?\s*([\d.]+)\s*[,，]\s*([\d.]+)\s*\)?", text)
        diameter_match = re.search(r"φ\s*([\d.]+)", text)
        if coord_match and diameter_match:
            x, y = float(coord_match.group(1)), float(coord_match.group(2))
            diameter = float(diameter_match.group(1))
            for kw, info in self.TERMINAL_KEYWORDS.items():
                if kw in text and info.get("action", "").startswith("insert_"):
                    operations.append({
                        "action": info["action"],
                        "position": (x, y),
                        "diameter": diameter,
                        "raw": f"在({x},{y})插入φ{diameter}{kw}"
                    })
                    break

        # 规则6: 端子设计 - "生成一套XX端子"
        terminal_match = re.search(r"生成.*?(\S{2,8}端子)", text)
        if terminal_match:
            terminal_type = terminal_match.group(1)
            for kw, info in self.TERMINAL_KEYWORDS.items():
                if kw in terminal_type and info.get("action") == "terminal_design":
                    params = {"terminal_type": info.get("type")}
                    thickness_match = re.search(r"([\d.]+)\s*mm\s*料厚", text)
                    if thickness_match:
                        params["thickness"] = float(thickness_match.group(1))
                    material_match = re.search(r"(C5191|H62|H65|T2|304|磷铜|黄铜|紫铜|不锈钢)", text)
                    if material_match:
                        params["material"] = material_match.group(1)
                    station_match = re.search(r"(\d+)\s*工位", text)
                    if station_match:
                        params["stations"] = int(station_match.group(1))
                    operations.append({
                        "action": "terminal_design",
                        "params": params,
                        "raw": terminal_match.group(0)
                    })
                    break

        # 规则7: 批量打印/导出
        if "批量打印" in text or "打印全部" in text:
            operations.append({"action": "batch_print", "raw": "批量打印"})
        if "导出PDF" in text:
            operations.append({"action": "export_pdf", "raw": "导出PDF"})
        if "导出DXF" in text:
            operations.append({"action": "export_dxf", "raw": "导出DXF"})

        # 规则8: 图层操作
        if "图层" in text:
            if "全开" in text:
                operations.append({"action": "layer_all_on", "raw": "图层全开"})
            elif "全关" in text:
                operations.append({"action": "layer_all_off", "raw": "图层全关"})
            elif "锁定" in text:
                operations.append({"action": "layer_lock", "raw": "图层锁定"})

        # 规则9: 材料利用率计算
        if "利用率" in text or "材料利用" in text:
            operations.append({"action": "calc_material_utilization", "raw": "计算材料利用率"})

        # 规则10: 生成审核清单
        if "审核" in text and ("清单" in text or "检查" in text):
            operations.append({"action": "generate_checklist", "raw": "生成审核清单"})

        # 如果没有匹配到任何规则，尝试关键词匹配
        if not operations:
            for kw, info in self.TERMINAL_KEYWORDS.items():
                if kw in text:
                    operations.append({
                        "action": info["action"],
                        "category": info.get("category", ""),
                        "type": info.get("type", ""),
                        "raw": kw
                    })
                    break

        return operations


class SkillExecutor:
    """Skill技能包执行器"""

    def __init__(self):
        self._skills = {}
        self._handlers = {}
        self._load_builtin_skills()

    def _load_builtin_skills(self):
        """加载内置Skill"""
        from backend.database import get_db
        db = get_db()
        skills = db.get_skills()
        for skill in skills:
            if skill["is_enabled"]:
                self._skills[skill["skill_name"]] = skill

    def register_handler(self, skill_name: str, handler: Callable):
        """注册Skill执行处理器"""
        self._handlers[skill_name] = handler

    def execute(self, skill_name: str, params: dict = None) -> dict:
        """执行Skill"""
        skill = self._skills.get(skill_name)
        if not skill:
            return {"success": False, "error": f"Skill未找到: {skill_name}"}

        if skill_name in self._handlers:
            try:
                result = self._handlers[skill_name](params or {})
                return {"success": True, "skill": skill_name, "result": result}
            except Exception:
                logger.exception("技能 %s 执行失败", skill_name)
                return {"success": False, "skill": skill_name, "error": "技能执行失败，请稍后重试"}

        return {"success": False, "error": f"Skill无执行器: {skill_name}"}

    def get_available_skills(self, category: str = None) -> list:
        """获取可用Skill列表"""
        from backend.database import get_db
        return get_db().get_skills(category)

    def toggle_skill(self, skill_id: int, enabled: bool) -> bool:
        """启用/禁用Skill"""
        from backend.database import get_db
        return get_db().toggle_skill(skill_id, enabled)


class PlanActExecutor:
    """Plan/Act双安全执行模式

    Plan模式（默认）：AI先生成执行步骤，用户确认后执行
    Act模式：直接执行，适合简单高频场景
    """

    def __init__(self):
        self._plan_mode = True  # 默认Plan模式
        self._current_plan = None
        self._execution_history = []

    @property
    def is_plan_mode(self) -> bool:
        return self._plan_mode

    def set_mode(self, plan_mode: bool):
        self._plan_mode = plan_mode

    def create_plan(self, operations: list) -> dict:
        """创建执行计划"""
        steps = []
        for i, op in enumerate(operations):
            step = {
                "step": i + 1,
                "action": op.get("action", ""),
                "description": op.get("raw", ""),
                "params": op.get("params", {}),
                "risk": self._assess_risk(op),
                "status": "pending"
            }
            steps.append(step)

        self._current_plan = {
            "total_steps": len(steps),
            "steps": steps,
            "status": "pending"
        }
        return self._current_plan

    def _assess_risk(self, operation: dict) -> str:
        """评估操作风险等级"""
        high_risk_actions = {"batch_print", "export_pdf", "export_dxf",
                             "delete_all", "clear_drawing"}
        medium_risk_actions = {"set_line_style", "set_text_height",
                               "layer_all_off", "layer_lock"}

        action = operation.get("action", "")
        if action in high_risk_actions:
            return "high"
        elif action in medium_risk_actions:
            return "medium"
        return "low"

    def execute_step(self, step_index: int) -> dict:
        """执行单个步骤"""
        if not self._current_plan:
            return {"success": False, "error": "无执行计划"}

        steps = self._current_plan["steps"]
        if step_index < 0 or step_index >= len(steps):
            return {"success": False, "error": "步骤索引超出范围"}

        step = steps[step_index]
        step["status"] = "executing"
        # 实际执行由调用方通过回调完成
        step["status"] = "completed"
        self._execution_history.append(step)
        return {"success": True, "step": step}

    def rollback_step(self, step_index: int) -> dict:
        """回退步骤"""
        if not self._current_plan:
            return {"success": False, "error": "无执行计划"}
        steps = self._current_plan["steps"]
        if step_index < 0 or step_index >= len(steps):
            return {"success": False, "error": "步骤索引超出范围"}
        steps[step_index]["status"] = "pending"
        return {"success": True, "step": steps[step_index]}

    def get_plan_summary(self) -> dict:
        """获取计划摘要"""
        if not self._current_plan:
            return {"total_steps": 0, "steps": [], "status": "none"}
        return self._current_plan


class AICADCenter:
    """AI CAD智能能力中心 - 统一调度入口"""

    def __init__(self):
        self._nlp_parser = NLPCADParser()
        self._skill_executor = SkillExecutor()
        self._plan_act = PlanActExecutor()

    @property
    def nlp(self) -> NLPCADParser:
        return self._nlp_parser

    @property
    def skills(self) -> SkillExecutor:
        return self._skill_executor

    @property
    def plan_act(self) -> PlanActExecutor:
        return self._plan_act

    def process_nlp_command(self, text: str, auto_execute: bool = False) -> dict:
        """处理自然语言指令"""
        operations = self._nlp_parser.parse(text)
        if not operations:
            return {"success": False, "error": "无法解析指令，请尝试更明确的表述", "raw_text": text}

        if self._plan_act.is_plan_mode and not auto_execute:
            plan = self._plan_act.create_plan(operations)
            return {"success": True, "mode": "plan", "plan": plan,
                    "message": f"已生成{len(operations)}步执行计划，请确认后执行"}

        return {"success": True, "mode": "act", "operations": operations,
                "message": f"已解析{len(operations)}条操作，正在执行..."}

    def execute_skill(self, skill_name: str, params: dict = None) -> dict:
        """执行Skill技能包"""
        return self._skill_executor.execute(skill_name, params)

    def get_available_skills(self, category: str = None) -> list:
        """获取可用Skill列表"""
        return self._skill_executor.get_available_skills(category)

    def set_plan_mode(self, enabled: bool):
        """设置Plan/Act模式"""
        self._plan_act.set_mode(enabled)

    def generate_design_by_image(self, image_description: dict) -> dict:
        """图片转端子设计（基于视觉识别结果）"""
        # 根据识别的轮廓和尺寸生成设计参数
        design_params = {
            "terminal_type": image_description.get("terminal_type", "faston"),
            "width": image_description.get("width", 8.0),
            "length": image_description.get("length", 25.0),
            "thickness": image_description.get("thickness", 0.3),
            "material": image_description.get("material", "C5191"),
        }
        return {
            "success": True,
            "design_params": design_params,
            "message": "已根据图像识别结果生成初步设计参数，可进入设计流程继续修改"
        }

    def self_correct(self, error_info: dict, max_retries: int = 3) -> dict:
        """错误自修正机制"""
        attempts = []
        for i in range(max_retries):
            attempt = {
                "attempt": i + 1,
                "error": error_info.get("error", ""),
                "correction": self._generate_correction(error_info, i),
                "status": "retry" if i < max_retries - 1 else "failed"
            }
            attempts.append(attempt)
            if attempt["correction"].get("resolved"):
                attempt["status"] = "resolved"
                return {"success": True, "attempts": attempts,
                        "message": f"第{i + 1}次尝试修正成功"}
        return {"success": False, "attempts": attempts,
                "message": f"经过{max_retries}次尝试仍无法修正，建议手动处理",
                "suggestion": "请检查输入参数是否正确，或联系技术支持"}

    def _generate_correction(self, error_info: dict, attempt: int) -> dict:
        """生成修正方案"""
        error_type = error_info.get("type", "unknown")
        corrections = {
            "param_out_of_range": {
                "action": "clip_to_range",
                "message": "参数超出范围，已自动修正到合理值",
                "resolved": True
            },
            "material_not_found": {
                "action": "use_default",
                "message": "材料未找到，使用默认材料C5191",
                "resolved": True
            },
            "calculation_error": {
                "action": "retry_with_defaults",
                "message": "计算失败，使用默认参数重试",
                "resolved": attempt >= 1
            },
        }
        return corrections.get(error_type, {
            "action": "manual_review",
            "message": "未知错误类型，需人工审核",
            "resolved": False
        })

    # ------------------------------------------------------------------
    # 适配方法（Sprint 2 功能恢复）
    # ------------------------------------------------------------------
    # Service 层（ai_service.py）期望调用 generate_command(intent) -> str，
    # 但本类原生方法是 process_nlp_command(text) -> dict。
    # 此处添加适配层，桥接两者。
    def generate_command(self, intent: str) -> str:
        """根据自然语言意图生成 CAD 命令（适配 Service 层调用）

        Args:
            intent: 自然语言指令（如 "把外形冲裁线改成红色，线宽0.5mm"）

        Returns:
            JSON 字符串，包含解析出的操作列表。
            格式：``{"success": bool, "operations": [...], "message": str}``
            失败时返回 ``{"success": false, "error": "..."}``。
        """
        try:
            result = self.process_nlp_command(intent or "", auto_execute=False)
            return json.dumps(result, ensure_ascii=False)
        except Exception:
            logger.exception("指令解析失败")
            return json.dumps(
                {"success": False, "error": "指令解析失败，请稍后重试"},
                ensure_ascii=False
            )


# 兼容别名：Service 层使用驼峰式 AICadCenter 导入，
# 实际类名为全大写 AICADCenter。两者等价。
AICadCenter = AICADCenter


# 单例
_ai_center = None


def get_ai_center() -> AICADCenter:
    global _ai_center
    if _ai_center is None:
        _ai_center = AICADCenter()
    return _ai_center