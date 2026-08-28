"""计算引擎服务 —— 封装 backend.calculation_engine / validation_engine / unfold_calculation_engine / springback_model / terminal_calculation_engine

为 ViewModel 提供：
  - 13 项冲压计算（冲裁力/弯曲力/拉伸力/...）
  - 输入验证
  - 展开计算
  - 回弹预测
"""

from __future__ import annotations

import math
from typing import Any, Optional

from core.logger import logger


# ==============================================================================
# 材料属性转换辅助函数（前端 material 字符串 → 后端期望的数值/中文类型）
# ==============================================================================

def _get_material_shear(material: str) -> float:
    """从 MATERIAL_DB 获取抗剪强度 (MPa)"""
    try:
        from core.common_data import MATERIAL_DB
        mat = MATERIAL_DB.get(str(material), {})
        return float(mat.get("shear_strength", 300))
    except Exception:
        return 300.0


def _get_material_tensile(material: str) -> float:
    """估算抗拉强度 (MPa) —— τ ≈ 0.7×σb → σb ≈ τ/0.7"""
    try:
        from core.common_data import MATERIAL_DB
        mat = MATERIAL_DB.get(str(material), {})
        shear = float(mat.get("shear_strength", 300))
        return round(shear / 0.7, 1)
    except Exception:
        return 420.0


# MATERIAL_DB category → springback_model 期望的中文材料类型
_CATEGORY_TO_TYPE = {
    "碳钢": "碳钢", "冷轧钢": "碳钢", "碳素结构钢": "碳钢", "热轧钢": "碳钢",
    "不锈钢": "不锈钢", "奥氏体不锈钢": "不锈钢", "马氏体不锈钢": "不锈钢",
    "铝合金": "铝合金", "铝": "铝合金",
    "铜合金": "铜合金", "铜": "铜合金", "磷青铜": "铜合金", "黄铜": "铜合金",
}


def _get_material_type_cn(material: str) -> str:
    """将材料牌号(如SUS304)转为后端期望的中文类型(如不锈钢)"""
    try:
        from core.common_data import MATERIAL_DB
        mat = MATERIAL_DB.get(str(material), {})
        category = str(mat.get("category", ""))
        for kw, tp in _CATEGORY_TO_TYPE.items():
            if kw in category:
                return tp
        return "碳钢"
    except Exception:
        return "碳钢"


class CalculationService:
    """计算引擎服务（单例，通过 ServiceLocator 获取）"""

    def __init__(self) -> None:
        self._engine = None
        self._validator = None
        self._unfold_engine = None
        self._springback_model = None
        self._terminal_engine = None

    # ------------------------------------------------------------------
    # 延迟初始化 backend
    # ------------------------------------------------------------------
    @property
    def engine(self):
        if self._engine is None:
            try:
                from backend.calculation_engine import get_engine
                self._engine = get_engine()
            except Exception:
                logger.exception("初始化 CalculationEngine 失败")
        return self._engine

    @property
    def validator(self):
        if self._validator is None:
            try:
                from backend.validation_engine import ValidationEngine
                self._validator = ValidationEngine()
            except Exception:
                logger.exception("初始化 ValidationEngine 失败")
        return self._validator

    @property
    def unfold_engine(self):
        if self._unfold_engine is None:
            try:
                from backend.unfold_calculation_engine import UnfoldCalculationEngine
                self._unfold_engine = UnfoldCalculationEngine()
            except Exception:
                logger.exception("初始化 UnfoldCalculationEngine 失败")
        return self._unfold_engine

    @property
    def springback_model(self):
        if self._springback_model is None:
            try:
                from backend.springback_model import SpringbackModel
                self._springback_model = SpringbackModel()
            except Exception:
                logger.exception("初始化 SpringbackModel 失败")
        return self._springback_model

    @property
    def terminal_engine(self):
        if self._terminal_engine is None:
            try:
                from backend.calculation.engine import get_terminal_engine
                self._terminal_engine = get_terminal_engine()
            except Exception:
                logger.exception("初始化 TerminalCalculationEngine 失败")
        return self._terminal_engine

    # ------------------------------------------------------------------
    # 计算类型枚举
    # ------------------------------------------------------------------
    def get_calc_types(self) -> list[dict]:
        """获取所有计算类型（前端可用）

        返回 _adapter 支持的 14 个类型 + 4 个特殊类型，共 18 个。
        key 与 _adapter 字典 / calculate() 特殊分支完全一致，
        label 为中文友好名称。
        """
        return [
            # 通用冲压计算（_adapter 支持）
            {"key": "punch_force",        "label": "冲裁力"},
            {"key": "bending_force",      "label": "弯曲力"},
            {"key": "drawing_force",      "label": "拉伸力"},
            {"key": "springback",         "label": "回弹预测"},
            {"key": "punch_strength",     "label": "凸模强度校核"},
            {"key": "die_size",           "label": "凹模尺寸"},
            {"key": "punch_length",       "label": "凸模长度"},
            {"key": "spring_selection",   "label": "弹簧选型"},
            {"key": "guide_clearance",    "label": "导柱间隙"},
            {"key": "stripper_thickness", "label": "卸料板厚度"},
            {"key": "closing_height",     "label": "闭合高度"},
            {"key": "coining_force",      "label": "压印力"},
            {"key": "flange_force",       "label": "翻边力"},
            {"key": "rib_force",          "label": "压筋力"},
            # 特殊类型（calculate() 中直接处理）
            {"key": "die_life",           "label": "模具寿命"},
            {"key": "bend_unfold",        "label": "折弯展开"},
            {"key": "draw_unfold",        "label": "拉伸展开"},
            {"key": "expression",         "label": "表达式计算"},
        ]

    # ------------------------------------------------------------------
    # 统一计算入口
    # ------------------------------------------------------------------
    # ------------------------------------------------------------------
    # 前端→后端适配映射表（首次调用时延迟构建）
    # ------------------------------------------------------------------
    _adapter: dict[str, dict] = {}

    def _get_adapter(self) -> dict[str, dict]:
        """构建前端 calc_type 字符串 → 后端 CalcType 枚举 + params 转换 + 主结果字段的映射"""
        if self._adapter:
            return self._adapter
        from backend.calculation_engine import CalcType

        # 弹簧类型中文→英文
        _spring_type_map = {
            "矩形螺旋弹簧": "rectangular", "聚氨酯弹簧": "polyurethane",
            "氮气弹簧": "nitrogen", "矩形": "rectangular",
        }

        self._adapter = {
            # 1. 冲压力
            "punch_force": {
                "calc_type": CalcType.PUNCH_FORCE,
                "main_field": "punch_force", "main_unit": "kN", "main_label": "冲裁力",
                "param_fn": lambda p: {
                    "material_shear_strength": _get_material_shear(p.get("material", "SPCC")),
                    "thickness": float(p.get("thickness", 1.0)),
                    "perimeter": float(p.get("perimeter", 100)),
                    "safety_factor": float(p.get("safety_factor", 1.3)),
                },
            },
            # 2. 弯曲力
            "bending_force": {
                "calc_type": CalcType.BEND_FORCE,
                "main_field": "bend_force", "main_unit": "kN", "main_label": "弯曲力",
                "param_fn": lambda p: {
                    "material_tensile": _get_material_tensile(p.get("material", "SPCC")),
                    "thickness": float(p.get("thickness", 1.0)),
                    "width": float(p.get("bend_length", p.get("width", 50))),
                    "die_opening": float(p.get("die_opening", 8)),
                    "bend_type": str(p.get("bend_type", "V")),
                },
            },
            # 3. 拉伸力
            "drawing_force": {
                "calc_type": CalcType.DRAW_FORCE,
                "main_field": "draw_force", "main_unit": "kN", "main_label": "拉伸力",
                "param_fn": lambda p: {
                    "material_tensile": _get_material_tensile(p.get("material", "SPCC")),
                    "thickness": float(p.get("thickness", 1.0)),
                    "punch_diameter": float(p.get("draw_diameter", 50)),
                    "blank_diameter": math.sqrt(
                        float(p.get("draw_diameter", 50)) ** 2
                        + 4 * float(p.get("draw_diameter", 50)) * float(p.get("draw_depth", 30))
                    ),
                },
            },
            # 4. 回弹
            "springback": {
                "calc_type": CalcType.SPRINGBACK,
                "main_field": "springback_angle", "main_unit": "°", "main_label": "回弹角度",
                "param_fn": lambda p: {
                    "material_type": _get_material_type_cn(p.get("material", "SPCC")),
                    "thickness": float(p.get("thickness", 1.0)),
                    "inner_radius": float(p.get("bend_radius", p.get("inner_radius", 2.0))),
                    "bend_angle": float(p.get("bend_angle", 90)),
                },
            },
            # 5. 凸模强度校核
            "punch_strength": {
                "calc_type": CalcType.PUNCH_STRENGTH,
                "main_field": "is_safe", "main_unit": "", "main_label": "强度校核",
                "param_fn": lambda p: {
                    "punch_diameter": math.sqrt(4 * float(p.get("punch_area", 50)) / math.pi),
                    "punch_length": float(p.get("punch_length", 60)),
                    "material_shear": float(p.get("material_shear", 300)),
                    "punching_force": float(p.get("force", 30)),
                    "punch_material": str(p.get("material", "默认")),
                },
            },
            # 6. 凹模尺寸
            "die_size": {
                "calc_type": CalcType.DIE_SIZE,
                "main_field": "die_diameter", "main_unit": "mm", "main_label": "凹模直径",
                "param_fn": lambda p: {
                    "punch_diameter": float(p.get("edge_perimeter", 200)) / math.pi,
                    "thickness": float(p.get("thickness", 1.0)),
                    "material_type": _get_material_type_cn(p.get("material", "SPCC")),
                },
            },
            # 7. 凸模长度与闭合高度
            "punch_length": {
                "calc_type": CalcType.PUNCH_LENGTH,
                "main_field": "punch_length", "main_unit": "mm", "main_label": "凸模长度",
                "param_fn": lambda p: {
                    "fixed_plate_thickness": float(p.get("die_thickness", 30)),
                    "pad_plate_thickness": float(p.get("pad_plate_thickness", 10)),
                    "stripper_thickness": float(p.get("stripper_thickness", 15)),
                    "safety_distance": float(p.get("guide_length", 10)),
                },
            },
            # 8. 弹簧选型
            "spring_selection": {
                "calc_type": CalcType.SPRING_FORCE,
                "main_field": "spring_force", "main_unit": "N", "main_label": "弹簧力",
                "param_fn": lambda p: {
                    "required_force": float(p.get("force", 500)),
                    "stroke": float(p.get("stroke", 10)),
                    "spring_type": _spring_type_map.get(str(p.get("spring_type", "")), "rectangular"),
                },
            },
            # 9. 导柱间隙
            "guide_clearance": {
                "calc_type": CalcType.GUIDE_CLEARANCE,
                "main_field": "min_clearance", "main_unit": "mm", "main_label": "最小间隙",
                "param_fn": lambda p: {
                    "guide_diameter": float(p.get("post_diameter", 32)),
                    "fit_type": str(p.get("fit_type", "H7/h6")),
                },
            },
            # 10. 卸料板厚度
            "stripper_thickness": {
                "calc_type": CalcType.STRIPPER_THICKNESS,
                "main_field": "stripper_thickness", "main_unit": "mm", "main_label": "卸料板厚度",
                "param_fn": lambda p: {
                    "punching_force": float(p.get("force", 5000)) / 1000,  # N→kN
                    "stripper_type": str(p.get("stripper_type", "fixed")),
                },
            },
            # 11. 闭合高度
            "closing_height": {
                "calc_type": CalcType.CLOSING_HEIGHT,
                "main_field": "closing_height", "main_unit": "mm", "main_label": "闭合高度",
                "param_fn": lambda p: {
                    "die_height": float(p.get("die_height", 50)),
                    "punch_height": float(p.get("punch_height", 40)),
                    "stripper_height": float(p.get("stripper_height", 15)),
                },
            },
            # 12. 压印力
            "coining_force": {
                "calc_type": CalcType.COINING_FORCE,
                "main_field": "coining_force", "main_unit": "kN", "main_label": "压印力",
                "param_fn": lambda p: {
                    "material_tensile": _get_material_tensile(p.get("material", "SPCC")),
                    "thickness": float(p.get("thickness", 1.0)),
                    "coining_area": float(p.get("coining_area", 100)),
                    "coining_depth": float(p.get("coining_depth", 0.5)),
                    "coining_ratio": float(p.get("coining_ratio", 0.3)),
                },
            },
            # 13. 翻边力
            "flange_force": {
                "calc_type": CalcType.FLANGE_FORCE,
                "main_field": "flange_force", "main_unit": "kN", "main_label": "翻边力",
                "param_fn": lambda p: {
                    "material_tensile": _get_material_tensile(p.get("material", "SPCC")),
                    "thickness": float(p.get("thickness", 1.0)),
                    "hole_diameter": float(p.get("hole_diameter", 20)),
                    "flange_height": float(p.get("flange_height", 5)),
                    "safety_factor": float(p.get("safety_factor", 1.3)),
                },
            },
            # 14. 压筋力
            "rib_force": {
                "calc_type": CalcType.RIB_FORCE,
                "main_field": "rib_force", "main_unit": "kN", "main_label": "压筋力",
                "param_fn": lambda p: {
                    "material_tensile": _get_material_tensile(p.get("material", "SPCC")),
                    "thickness": float(p.get("thickness", 1.0)),
                    "rib_width": float(p.get("rib_width", 5)),
                    "rib_length": float(p.get("rib_length", 50)),
                    "rib_height": float(p.get("rib_height", 1.0)),
                    "safety_factor": float(p.get("safety_factor", 1.3)),
                },
            },
        }
        return self._adapter

    def calculate(self, calc_type: str, params: dict) -> dict:
        """统一计算入口 —— 完成前端→后端的完整适配

        Args:
            calc_type: 前端计算类型 key（如 "punch_force"）
            params: 前端计算参数字典

        Returns:
            标准化 dict: {main_result, main_unit, main_label, auxiliary, formula, detail, safety_status}
            或 {error: "..."}
        """
        try:
            # 特殊类型：折弯展开
            if calc_type == "bend_unfold":
                return self._calc_bend_unfold(params)
            # 特殊类型：拉伸展开
            if calc_type == "draw_unfold":
                return self._calc_draw_unfold(params)
            # 特殊类型：表达式计算
            if calc_type == "expression":
                return self._calc_expression(params)
            # 特殊类型：模具寿命预测
            if calc_type == "die_life":
                return self._calc_die_life(params)

            adapter = self._get_adapter()
            cfg = adapter.get(calc_type)
            if cfg is None:
                return {"error": f"不支持的计算类型: {calc_type}"}

            if self.engine is None:
                return {"error": "计算引擎未初始化"}

            # 1. 前端 params → 后端 params
            backend_params = cfg["param_fn"](params or {})

            # 2. 调用后端统一计算入口（传 CalcType 枚举）
            calc_result = self.engine.calculate(cfg["calc_type"], backend_params)

            # 3. CalcResult 对象 → 前端标准化 dict
            return self._format_result(calc_result, cfg)
        except Exception:
            logger.exception(f"计算失败 [{calc_type}]")
            return {"error": "计算失败，请稍后重试"}

    def _format_result(self, calc_result: Any, cfg: dict) -> dict:
        """将后端 CalcResult 对象转为前端期望的标准化 dict"""
        # 检查是否成功
        success = getattr(calc_result, "success", None)
        if success is False:
            return {"error": getattr(calc_result, "error", "") or "计算失败"}

        values = getattr(calc_result, "values", None)
        if values is None and isinstance(calc_result, dict):
            # 兼容：后端直接返回 dict 的情况
            values = calc_result
        if not isinstance(values, dict):
            values = {}

        main_field = cfg["main_field"]
        main_val = values.get(main_field, "--")
        main_unit = values.get(f"{main_field}_unit", values.get("unit", cfg["main_unit"]))
        main_label = cfg["main_label"]

        # 辅助结果：排除主结果、单位、公式、参数、警告等元字段
        # 动态构建 skip_keys，避免硬编码特定字段名
        skip_keys = {main_field, f"{main_field}_unit", "unit", "formula",
                     "parameters", "warning"}
        # 额外跳过所有以 _kN 结尾的变体字段（如 total_force_kN）
        aux: dict[str, Any] = {}
        for k, v in values.items():
            if k in skip_keys:
                continue
            if k.endswith("_unit"):
                continue
            if k.endswith("_kN"):
                continue
            if k == "bend_type" or k == "material_type":
                continue
            aux[k] = v

        formula = values.get("formula", "")

        # 安全状态（凸模强度校核等）
        safety = ""
        if "is_safe" in values:
            safety = "安全 ✓" if values["is_safe"] else "不安全 ✗"

        # 详情
        detail_parts = []
        warning = values.get("warning", "")
        if warning:
            detail_parts.append(str(warning))

        return {
            "main_result": main_val,
            "main_unit": main_unit,
            "main_label": main_label,
            "auxiliary": aux,
            "formula": formula,
            "detail": "\n".join(detail_parts),
            "safety_status": safety,
        }

    def _calc_bend_unfold(self, params: dict) -> dict:
        """折弯展开计算 —— 调用 UnfoldCalculationEngine.calc_v_bend()"""
        try:
            if self.unfold_engine is None:
                return {"error": "展开引擎未初始化"}
            material = params.get("material", "SPCC")
            thickness = float(params.get("thickness", 1.0))
            inner_radius = float(params.get("bend_radius", 2.0))
            bend_angle = float(params.get("bend_angle", 90))
            # leg1/leg2 默认值（前端未提供直边长度时）
            leg1 = float(params.get("leg1", params.get("bend_length", 50)))
            leg2 = float(params.get("leg2", 50))

            # calc_v_bend 返回 dict（不是 UnfoldResult）
            result = self.unfold_engine.calc_v_bend(
                material, thickness, leg1, leg2, inner_radius, bend_angle
            )
            if isinstance(result, dict):
                unfolded = result.get("unfolded_length", 0.0)
                aux = {k: v for k, v in result.items()
                       if k not in ("unfolded_length", "formula")}
                formula = result.get("formula", "L = A + B - BD")
            else:
                unfolded = getattr(result, "unfolded_length", 0.0)
                aux = {}
                formula = "L = A + B - BD"

            return {
                "main_result": round(float(unfolded), 2),
                "main_unit": "mm",
                "main_label": "展开长度",
                "auxiliary": aux,
                "formula": formula,
                "detail": f"直边1={leg1}mm, 直边2={leg2}mm",
                "safety_status": "",
            }
        except Exception:
            logger.exception("折弯展开计算失败")
            return {"error": "折弯展开计算失败，请稍后重试"}

    def _calc_draw_unfold(self, params: dict) -> dict:
        """拉伸展开计算 —— 圆筒拉伸毛坯直径 D = sqrt(d² + 4×d×h)"""
        try:
            diameter = float(params.get("draw_diameter", 50))
            depth = float(params.get("draw_depth", 30))
            # 简化毛坯直径公式（圆筒形拉伸件）
            blank_diameter = math.sqrt(diameter ** 2 + 4 * diameter * depth)
            return {
                "main_result": round(blank_diameter, 2),
                "main_unit": "mm",
                "main_label": "毛坯直径",
                "auxiliary": {
                    "拉伸直径": f"{diameter} mm",
                    "拉伸深度": f"{depth} mm",
                    "拉伸比": round(blank_diameter / diameter, 2),
                },
                "formula": "D = √(d² + 4×d×h)",
                "detail": "圆筒形拉伸件毛坯直径简化公式",
                "safety_status": "",
            }
        except Exception:
            logger.exception("拉伸展开计算失败")
            return {"error": "拉伸展开计算失败，请稍后重试"}

    def _calc_die_life(self, params: dict) -> dict:
        """模具寿命预测 —— 基于材料、速度、料厚等参数的综合估算

        参数字段（与前端 die_life 页面对齐）:
          die_material:    模具材料牌号（Cr12MoV/SKD11/DC53/SKH51/ASP-60/YG15）
          sheet_material:  被冲材料牌号（SPCC/Q235/SUS304/C5191/H62/AL5052 等）
          thickness:       料厚 mm
          speed:           冲压速度 次/分
          die_type:        模具类型（blanking/bending/drawing/forming/progressive）
          hardness:        刃口硬度 HRC（可选,默认 0=不参与计算）
          lubrication:     润滑条件（none/light/standard/good,可选）
        """
        try:
            import math as _math
            # 兼容旧字段名:前端 die_life 页面可能传 material 而非 die_material
            die_material = str(params.get("die_material", params.get("material", "Cr12MoV")))
            speed = float(params.get("speed", 30))
            sheet_material = str(params.get("sheet_material", "SPCC"))
            thickness = float(params.get("thickness", 1.0))
            die_type = str(params.get("die_type", "blanking"))
            # 扩展参数(可选,提升预测精度)
            hardness = float(params.get("hardness", 0) or 0)  # HRC, 0=未提供
            lubrication = str(params.get("lubrication", "standard"))

            # 模具材料基准寿命
            _MATERIAL_BASE = {
                "Cr12MoV": 200_000, "SKD11": 250_000, "DC53": 300_000,
                "SKH51": 400_000, "ASP-60": 500_000, "YG15": 800_000,
                "D2": 220_000, "SKH9": 380_000, "YG20": 700_000,
            }
            # 冲压材料硬度因子
            _SHEET_FACTOR = {
                "SPCC": 1.0, "Q235": 0.85, "SUS304": 0.6, "SUS301": 0.55,
                "C5191": 0.7, "H62": 0.9, "AL5052": 1.3, "AL6061": 1.1,
                "SUS316": 0.55, "C2680": 0.85,
            }
            # 模具类型因子
            _DIE_TYPE_FACTOR = {
                "blanking": 1.0, "bending": 1.3, "drawing": 0.8,
                "forming": 1.1, "progressive": 0.7,
            }
            # 润滑条件因子
            _LUB_FACTOR = {
                "none": 0.7, "light": 0.85, "standard": 1.0, "good": 1.2,
            }

            base = _MATERIAL_BASE.get(die_material, 200_000)
            sheet_f = _SHEET_FACTOR.get(sheet_material, 1.0)
            die_f = _DIE_TYPE_FACTOR.get(die_type, 1.0)
            speed_f = max(0.3, 1.0 - max(0, (speed - 30)) * 0.005)
            thick_f = max(0.3, 1.0 - max(0, (thickness - 1.0)) * 0.16)
            lub_f = _LUB_FACTOR.get(lubrication, 1.0)
            # 硬度因子:基准 60 HRC,每 ±1 HRC 寿命 ±5%（仅在 hardness > 0 时启用）
            hard_f = 1.0
            if hardness > 0:
                hard_f = max(0.5, min(1.5, 1.0 + (hardness - 60) * 0.05))

            life = int(base * sheet_f * die_f * speed_f * thick_f * lub_f * hard_f)
            if life < 1:
                life = 0

            # 磨损曲线里程碑 [(strokes, pct), ...]
            milestones: list[tuple[int, int]] = []
            for pct in [25, 50, 75, 100]:
                t = -_math.log(1 - pct / 100) / 3 if pct < 100 else 1.0
                strokes = int(life * t)
                milestones.append((strokes, pct))

            # 维护建议
            suggestions = []
            if life < 100_000:
                suggestions.append("建议选用更耐磨的模具材料（如 DC53 或 SKH51）")
            if speed > 200:
                suggestions.append("高速冲压建议增加冷却润滑频次")
            if thickness > 2.0:
                suggestions.append("厚板冲压建议每 5 万次检查刃口磨损")
            if lubrication == "none":
                suggestions.append("无润滑工况会显著降低寿命,建议至少采用轻度润滑")
            if hardness > 0 and hardness < 55:
                suggestions.append(f"刃口硬度 {hardness:.0f} HRC 偏低,建议提升至 58 HRC 以上")
            suggestions.append(f"建议每 {max(10000, life // 10):,} 次进行刃口研磨")
            suggestions.append(f"预计总寿命约 {life:,} 次冲压")

            # 辅助结果字典（展开为 key-value 展示）
            auxiliary = {
                "模具材料": die_material,
                "冲压材料": sheet_material,
                "料厚": f"{thickness} mm",
                "冲压速度": f"{speed} 次/分",
                "模具类型": die_type,
                "润滑条件": lubrication,
            }
            if hardness > 0:
                auxiliary["刃口硬度"] = f"{hardness:.0f} HRC"

            return {
                "main_result": life,
                "main_unit": "次",
                "main_label": "预测寿命",
                "auxiliary": auxiliary,
                "formula": "寿命 = 基准 × 材料因子 × 类型因子 × 速度因子 × 料厚因子 × 润滑因子 × 硬度因子",
                "detail": "\n".join(suggestions),
                "safety_status": "需关注" if life < 100_000 else "正常",
                # 磨损曲线（前端 _renderChart 解析）
                "wear_curve": milestones,
                # 维护建议（字符串形式,前端可拆分展示）
                "maintenance": "\n".join(suggestions),
                # 同时提供 list 形式,方便前端直接遍历
                "maintenances": suggestions,
            }
        except Exception:
            logger.exception("寿命预测失败")
            return {"error": "寿命预测失败，请稍后重试"}

    def _calc_expression(self, params: dict) -> dict:
        """表达式计算 —— 调用 ExpressionParser"""
        try:
            from backend.expression_parser import ExpressionParser
            parser = ExpressionParser()
            expr = str(params.get("expression", "0"))
            result = parser.evaluate(expr)
            return {
                "main_result": round(float(result), 4),
                "main_unit": "",
                "main_label": "计算结果",
                "auxiliary": {"表达式": expr},
                "formula": expr,
                "detail": "",
                "safety_status": "",
            }
        except Exception:
            logger.exception("表达式计算失败")
            return {"error": "表达式计算失败，请稍后重试"}

    # ------------------------------------------------------------------
    # 验证
    # ------------------------------------------------------------------
    def validate_value(self, value: float, min_val: float, max_val: float, name: str = "") -> tuple[bool, str]:
        """验证数值范围"""
        if self.validator is None:
            return True, ""
        try:
            if hasattr(self.validator, "validate_value"):
                return self.validator.validate_value(value, min_val, max_val, name)
            if value < min_val:
                return False, f"{name} 不能小于 {min_val}"
            if value > max_val:
                return False, f"{name} 不能大于 {max_val}"
            return True, ""
        except Exception:
            logger.exception("数值验证失败")
            return False, "数值验证失败，请稍后重试"

    def validate_material(self, material: str) -> tuple[bool, str]:
        if self.validator is None:
            return True, ""
        try:
            if hasattr(self.validator, "validate_material"):
                return self.validator.validate_material(material)
            return True, ""
        except Exception:
            return True, ""

    # ------------------------------------------------------------------
    # 展开计算
    # ------------------------------------------------------------------
    def calculate_unfold(self, params: dict) -> dict:
        """展开计算 —— 根据 scenario 分派到具体折弯类型"""
        try:
            if self.unfold_engine is None:
                return {"error": "展开引擎未初始化"}
            material = params.get("material", "SPCC")
            thickness = float(params.get("thickness", 1.0))
            inner_radius = float(params.get("bend_radius", params.get("inner_radius", 2.0)))
            bend_angle = float(params.get("bend_angle", 90))
            scenario = str(params.get("scenario", params.get("bend_type", "V")))
            leg1 = float(params.get("leg1", params.get("bend_length", 50)))
            leg2 = float(params.get("leg2", 50))

            # 根据场景分派（各方法签名不同，需分别处理参数）
            scenario_lower = scenario.upper()
            if scenario_lower in ("L", "L型", "L_BEND"):
                result = self.unfold_engine.calc_l_bend(material, thickness, leg1, leg2, inner_radius, bend_angle)
            elif scenario_lower in ("U", "U型", "U_BEND"):
                base = float(params.get("base", leg1))
                legs = float(params.get("legs", leg2))
                result = self.unfold_engine.calc_u_bend(material, thickness, base, legs, inner_radius)
            elif scenario_lower in ("Z", "Z型", "Z_BEND"):
                top = float(params.get("top", leg1))
                middle = float(params.get("middle", 20))
                bottom = float(params.get("bottom", leg2))
                result = self.unfold_engine.calc_z_bend(material, thickness, top, middle, bottom, inner_radius)
            elif scenario_lower in ("卷边", "HEM"):
                hem_type = str(params.get("hem_type", "flat"))
                result = self.unfold_engine.calc_hem_bend(material, thickness, leg1, hem_type)
            else:
                # 默认 V 型折弯
                result = self.unfold_engine.calc_v_bend(material, thickness, leg1, leg2, inner_radius, bend_angle)

            # 统一提取结果（可能是 dict 或 UnfoldResult 对象）
            if isinstance(result, dict):
                unfolded = result.get("unfolded_length", 0.0)
                aux = {k: v for k, v in result.items() if k != "unfolded_length"}
                formula = result.get("formula", "L = A + B - BD")
            else:
                unfolded = getattr(result, "unfolded_length", 0.0)
                details = getattr(result, "details", {})
                aux = dict(details) if isinstance(details, dict) else {}
                formula = "L = A + B - BD"

            return {
                "main_result": round(float(unfolded), 2),
                "main_unit": "mm",
                "main_label": "展开长度",
                "auxiliary": aux,
                "formula": formula,
                "detail": "",
                "safety_status": "",
            }
        except Exception:
            logger.exception("展开计算失败")
            return {"error": "展开计算失败，请稍后重试"}

    # ------------------------------------------------------------------
    # 回弹预测
    # ------------------------------------------------------------------
    def predict_springback(self, params: dict) -> dict:
        """回弹预测 —— 调用 SpringbackModel.predict_springback()"""
        try:
            if self.springback_model is None:
                return {"error": "回弹模型未初始化"}
            material_type = _get_material_type_cn(params.get("material", "SPCC"))
            thickness = float(params.get("thickness", 1.0))
            inner_radius = float(params.get("bend_radius", params.get("inner_radius", 2.0)))
            bend_angle = float(params.get("bend_angle", 90))
            tensile_strength = _get_material_tensile(params.get("material", "SPCC"))

            angle = self.springback_model.predict_springback(
                material_type, thickness, inner_radius, bend_angle, tensile_strength
            )
            return {
                "main_result": float(angle) if angle is not None else 0.0,
                "main_unit": "°",
                "main_label": "回弹角度",
                "auxiliary": {
                    "材料类型": material_type,
                    "板厚": f"{thickness} mm",
                    "弯曲半径": f"{inner_radius} mm",
                    "弯曲角度": f"{bend_angle}°",
                    "实际角度": round(bend_angle - float(angle or 0), 3),
                },
                "formula": "Δα = 0.4×理论 + 0.6×经验",
                "detail": "",
                "safety_status": "",
            }
        except Exception:
            logger.exception("回弹预测失败")
            return {"error": "回弹预测失败，请稍后重试"}

    # ------------------------------------------------------------------
    # 历史记录
    # ------------------------------------------------------------------
    def save_history(self, calc_type: str, params: dict, result: dict) -> bool:
        """保存计算历史"""
        try:
            from backend.database import get_db
            db = get_db()
            if db and hasattr(db, "save_calculation_history"):
                db.save_calculation_history(calc_type, params, result)
                return True
        except Exception as e:
            logger.warning(f"保存计算历史失败: {e}")
        return False

    def get_history(self, limit: int = 50, calc_type: str = "") -> list[dict]:
        """获取计算历史"""
        try:
            from backend.database import get_db
            db = get_db()
            if db and hasattr(db, "get_calculation_history"):
                return db.get_calculation_history(limit=limit, calc_type=calc_type) or []
        except Exception as e:
            logger.warning(f"获取计算历史失败: {e}")
        return []
