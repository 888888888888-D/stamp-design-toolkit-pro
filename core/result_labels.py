# -*- coding: utf-8 -*-
"""计算结果字段中文标签映射。

将计算引擎返回的英文 key（如 ``punch_force``）映射为用户友好的中文标签
（如 ``冲裁力``），供所有页面在展示计算结果/历史记录/参数摘要时统一使用，
避免把代码变量名直接显示给用户。

用法::

    from core.result_labels import label_for
    text = f"{label_for(k)}: {v}"
"""

from __future__ import annotations

# ==============================================================================
# 计算结果字段 → 中文标签映射表
# ==============================================================================
_RESULT_LABELS: dict[str, str] = {
    # ---- 冲裁力计算 ----
    "punch_force": "冲裁力",
    "punch_force_unit": "单位",
    "unload_force": "卸料力",
    "eject_force": "推件力",
    "total_force": "总冲压力",
    "total_force_kN": "总冲压力",

    # ---- 弯曲力计算 ----
    "bend_force": "弯曲力",
    "bend_force_unit": "单位",
    "bend_type": "弯曲类型",

    # ---- 拉伸力计算 ----
    "draw_force": "拉伸力",
    "draw_force_unit": "单位",
    "draw_ratio": "拉伸系数",
    "k_factor": "中性层系数",

    # ---- 回弹计算 ----
    "springback_angle": "回弹角",
    "springback_angle_unit": "单位",
    "actual_angle": "实际角度",
    "actual_angle_unit": "单位",
    "rt_ratio": "相对弯曲半径",
    "material_type": "材料类型",

    # ---- 排样计算 ----
    "step_distance": "步距",
    "parts_per_row": "每排件数",
    "utilization_rate": "利用率",
    "material_utilization": "材料利用率",
    "utilization_rate_unit": "单位",
    "part_area": "零件面积",
    "total_area": "总面积",

    # ---- 模具结构计算 ----
    "die_diameter": "凹模直径",
    "unilateral_gap": "单边间隙",
    "die_wall_thickness": "凹模壁厚",
    "punch_length": "凸模长度",
    "closing_height": "闭合高度",
    "is_safe": "是否安全",
    "compressive_stress": "压应力",
    "compressive_stress_unit": "单位",
    "allowable_stress": "许用应力",
    "punch_material": "凸模材料",
    "slenderness_ratio": "长细比",
    "min_clearance": "最小间隙",
    "max_clearance": "最大间隙",
    "fit_type": "配合类型",

    # ---- 材料属性 ----
    "name": "名称",
    "density": "密度",
    "shear_strength": "抗剪强度",
    "elastic_modulus": "弹性模量",
    "yield_strength": "屈服强度",
    "springback_factor": "回弹系数",
    "hardness": "硬度",
    "category": "类别",
    "conductivity": "导电率",
    "elongation": "延伸率",

    # ---- 计算输入参数 ----
    "material_shear_strength": "抗剪强度",
    "material_tensile": "抗拉强度",
    "thickness": "材料厚度",
    "perimeter": "冲裁周长",
    "safety_factor": "安全系数",
    "width": "板料宽度",
    "die_opening": "凹模开口",

    # ---- 弹簧计算 ----
    "spring_force": "弹簧力",
    "spring_force_unit": "单位",
    "preload": "预压量",
    "spring_constant": "弹簧常数",
    "spring_constant_unit": "单位",
    "spring_type": "弹簧类型",
    "required_force": "需求力",
    "stroke": "行程",

    # ---- 卸料板 ----
    "stripper_thickness": "卸料板厚度",
    "stripper_type": "卸料板类型",
    "recommended": "推荐值",

    # ---- 导柱间隙 ----
    "guide_diameter": "导柱直径",
    "standard": "标准",

    # ---- 压印力 ----
    "coining_force": "压印力",
    "coining_force_unit": "单位",
    "unit_pressure": "单位压力",
    "unit_pressure_unit": "单位",
    "depth_factor": "深度系数",
    "coining_ratio": "压印深度比",

    # ---- 翻边力 ----
    "flange_force": "翻边力",
    "flange_force_unit": "单位",
    "flange_ratio": "翻边系数",
    "flange_diameter": "翻边直径",
    "process_quality": "工艺质量",

    # ---- 压筋力 ----
    "rib_force": "压筋力",
    "rib_force_unit": "单位",
    "rib_section_area": "筋截面积",
    "rib_section_area_unit": "单位",
    "height_ratio": "高度比",
    "form_factor": "成形系数",

    # ---- 端子设计 ----
    "unfold": "展开计算",
    "unfold_length": "展开长度",
    "process_route": "工艺路线",
    "params_snapshot": "参数快照",
    "terminal_name": "端子名称",
    "terminal_type": "端子类型",
    "hole_diameter": "孔径",
    "tolerance": "公差",
    "bend_count": "弯曲数",

    # ---- 通用结果字段 ----
    "unit": "单位",
    "formula": "计算公式",
    "parameters": "计算参数",
    "components": "组成件",
    "result": "结果",
    "main_result": "主要结果",
    "main_unit": "单位",
    "main_label": "主要标签",
    "force": "力",
    "detail": "详细说明",
    "description": "描述",

    # ---- 历史记录字段 ----
    "time": "时间",
    "created_at": "创建时间",
    "calc_type": "计算类型",
    "params": "参数",
    "design_done": "设计完成",

    # ---- 通用元信息 ----
    "status": "状态",
    "message": "消息",
    "tool": "工具",
    "id": "编号",
    "date": "日期",
    "value": "数值",
    "count": "数量",
    "total": "合计",
    "remark": "备注",
    "note": "备注",
    "source": "来源",
    "type": "类型",
    "level": "等级",
    "grade": "级别",
    "version": "版本",
}


def label_for(key: str) -> str:
    """返回计算结果字段的中文标签。

    已知 key 返回映射的中文标签；未知 key 原样返回（保底，避免遗漏字段无显示）。

    Args:
        key: 计算结果字典的英文 key（如 ``"punch_force"``）

    Returns:
        中文标签（如 ``"冲裁力"``）；未收录的 key 原样返回。
    """
    return _RESULT_LABELS.get(key, key)


def format_item(key: str, value) -> str:
    """格式化单个结果项为 ``中文标签: 值`` 形式。

    Args:
        key: 计算结果字典的英文 key
        value: 对应的值

    Returns:
        形如 ``"冲裁力: 120.5"`` 的字符串
    """
    return f"{label_for(key)}: {value}"
