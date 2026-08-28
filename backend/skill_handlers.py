"""
Skill技能包处理器 v2.0
提供7大类端子设计Skill、模具结构Skill、出图规范Skill的执行逻辑。
每个Skill对应一个处理函数，通过SkillExecutor注册和调用。
"""

from typing import Any, Dict


class SkillHandlers:
    """Skill技能包处理器集合"""

    def __init__(self):
        self._handlers = {
            # 端子品类设计
            "端子品类设计-电源插片": self._handle_power_insert_design,
            "端子品类设计-FASTON快接": self._handle_faston_design,
            "端子品类设计-冷压端子": self._handle_crimp_design,
            "端子品类设计-弹片接触": self._handle_spring_contact_design,
            "端子品类设计-PCB焊接": self._handle_pcb_solder_design,
            # 模具结构
            "模具结构-级进模排样": self._handle_progressive_die_layout,
            "模具结构-模架选型": self._handle_mold_base_selection,
            "模具结构-BOM生成": self._handle_bom_generation,
            # 出图规范
            "出图规范-国标制图": self._handle_gb_drawing_standard,
            "出图规范-企业标准": self._handle_enterprise_standard,
        }

    def get_handler(self, skill_name: str):
        """获取Skill处理器"""
        return self._handlers.get(skill_name)

    def execute(self, skill_name: str, params: dict = None) -> dict:
        """执行Skill"""
        handler = self._handlers.get(skill_name)
        if handler:
            return handler(params or {})
        return {"success": False, "error": f"未找到Skill处理器: {skill_name}"}

    # ========================================================================
    # 端子品类设计 Skill
    # ========================================================================

    def _handle_power_insert_design(self, params: dict) -> dict:
        """电源插片端子标准化设计"""
        insert_width = params.get("insert_width", 6.3)
        insert_length = params.get("insert_length", 20)
        thickness = params.get("thickness", 0.5)
        material = params.get("material", "H62")

        design = {
            "terminal_type": "电源插片端子",
            "specification": f"{insert_width}mm插片",
            "insert": {
                "width": insert_width,
                "length": insert_length,
                "thickness": thickness,
                "chamfer": "C0.5",
            },
            "body": {
                "width": insert_width + 4,
                "length": 15,
                "crimp_height": 3.5,
                "crimp_width": 8,
                "insulation_crimp_height": 4.5,
            },
            "material": material,
            "strip_layout": {
                "strip_width": (insert_width + 4) * 3 + 10,
                "step_distance": insert_length + 20,
                "stations": 10,
                "edge_margin": 2.5,
                "bridge_width": 3.0,
                "pilot_hole_diameter": 2.5,
            },
            "die_config": {
                "length": 300,
                "width": 200,
                "upper_base": 35, "upper_pad": 10,
                "punch_plate": 25, "stripper": 15,
                "die": 30, "lower_pad": 10, "lower_base": 40,
                "closing_height": 200,
                "guide_diameter": 25, "guide_count": 4,
            },
            "key_processes": [
                "冲导正孔", "冲插片外形", "冲裁切口",
                "折弯成型", "卷圆预弯", "卷圆成型",
                "切断", "压平",
            ],
            "quality_checks": [
                "插片宽度公差 ±0.05mm",
                "卷圆内径 φ4.0±0.05mm",
                "插拔力 3-8N",
                "接触电阻 ≤10mΩ",
            ],
        }
        return {"success": True, "design": design, "message": "电源插片端子设计方案已生成"}

    def _handle_faston_design(self, params: dict) -> dict:
        """FASTON快接端子标准化设计"""
        tab_width = params.get("tab_width", 6.3)
        thickness = params.get("thickness", 0.3)
        material = params.get("material", "C5191")

        design = {
            "terminal_type": "FASTON快接端子",
            "specification": f"{tab_width}mm系列",
            "tab": {
                "width": tab_width,
                "length": 8.0,
                "thickness": thickness,
                "hole_diameter": 1.8,
            },
            "spring": {
                "type": "弹爪式",
                "contact_length": 5.0,
                "contact_width": 3.0,
                "spring_angle": 15,
                "preload": 0.3,
            },
            "body": {
                "width": tab_width + 6,
                "length": 20,
                "crimp_height": 2.5,
                "crimp_width": 6,
            },
            "material": material,
            "strip_layout": {
                "strip_width": (tab_width + 6) * 3 + 8,
                "step_distance": 30,
                "stations": 8,
                "edge_margin": 2.0,
                "pilot_hole_diameter": 2.0,
            },
            "die_config": {
                "length": 250,
                "width": 150,
                "upper_base": 30, "upper_pad": 8,
                "punch_plate": 20, "stripper": 12,
                "die": 25, "lower_pad": 8, "lower_base": 35,
                "closing_height": 170,
                "guide_diameter": 20, "guide_count": 4,
            },
            "key_processes": [
                "冲导正孔", "冲弹爪预切", "冲外形",
                "弹爪成型", "卷圆预弯", "卷圆成型",
                "切断",
            ],
            "quality_checks": [
                "弹爪弹性 ≥1000次",
                "插拔力 5-15N",
                "接触电阻 ≤5mΩ",
                "保持力 ≥30N",
            ],
        }
        return {"success": True, "design": design, "message": "FASTON快接端子设计方案已生成"}

    def _handle_crimp_design(self, params: dict) -> dict:
        """冷压接线端子标准化设计"""
        wire_range = params.get("wire_range", "0.5-1.5mm²")
        thickness = params.get("thickness", 0.4)
        material = params.get("material", "C5191")

        design = {
            "terminal_type": "冷压接线端子",
            "specification": f"适用{wire_range}导线",
            "crimp_barrel": {
                "inner_diameter": 2.0,
                "wall_thickness": thickness,
                "length": 6.0,
                "serration": "内齿防滑",
            },
            "insulation_barrel": {
                "inner_diameter": 3.5,
                "wall_thickness": thickness,
                "length": 4.0,
            },
            "material": material,
            "strip_layout": {
                "strip_width": 35,
                "step_distance": 18,
                "stations": 6,
                "edge_margin": 2.0,
                "pilot_hole_diameter": 1.5,
            },
            "die_config": {
                "length": 200,
                "width": 120,
                "upper_base": 25, "upper_pad": 8,
                "punch_plate": 20, "stripper": 10,
                "die": 20, "lower_pad": 8, "lower_base": 30,
                "closing_height": 150,
                "guide_diameter": 16, "guide_count": 4,
            },
            "key_processes": [
                "冲导正孔", "冲外形", "预弯",
                "卷圆成型", "压齿", "切断",
            ],
            "quality_checks": [
                "卷圆内径公差 ±0.05mm",
                "压接拉力 ≥50N",
                "接触电阻 ≤10mΩ",
            ],
        }
        return {"success": True, "design": design, "message": "冷压接线端子设计方案已生成"}

    def _handle_spring_contact_design(self, params: dict) -> dict:
        """弹片接触端子标准化设计"""
        contact_force = params.get("contact_force", 2.0)
        deflection = params.get("deflection", 0.5)
        thickness = params.get("thickness", 0.25)
        material = params.get("material", "C5191")

        # 悬臂梁弹片计算
        beam_length = params.get("beam_length", 12)
        beam_width = params.get("beam_width", 3.0)
        elastic_modulus = 105000  # C5191 弹性模量 MPa
        moment_of_inertia = beam_width * thickness**3 / 12
        # F = 3EIδ/L³
        required_force = 3 * elastic_modulus * moment_of_inertia * deflection / (beam_length**3)

        design = {
            "terminal_type": "弹片接触端子",
            "specification": f"接触力{contact_force}N",
            "spring_beam": {
                "length": beam_length,
                "width": beam_width,
                "thickness": thickness,
                "deflection": deflection,
                "calculated_force": round(required_force, 2),
                "target_force": contact_force,
            },
            "contact": {
                "type": "点接触",
                "contact_point_radius": 0.5,
                "wipe_distance": 1.0,
            },
            "material": material,
            "strip_layout": {
                "strip_width": 30,
                "step_distance": 22,
                "stations": 7,
                "edge_margin": 1.5,
                "pilot_hole_diameter": 1.5,
            },
            "die_config": {
                "length": 200,
                "width": 120,
                "upper_base": 25, "upper_pad": 8,
                "punch_plate": 18, "stripper": 10,
                "die": 20, "lower_pad": 8, "lower_base": 30,
                "closing_height": 150,
                "guide_diameter": 16, "guide_count": 4,
            },
            "key_processes": [
                "冲导正孔", "冲弹片外形", "冲裁切口",
                "弹片预弯", "弹片成型", "接触点成型",
                "切断",
            ],
            "quality_checks": [
                f"接触力 {contact_force}±0.3N",
                "弹片弹性 ≥5000次",
                "接触电阻 ≤20mΩ",
            ],
        }
        return {"success": True, "design": design, "message": "弹片接触端子设计方案已生成"}

    def _handle_pcb_solder_design(self, params: dict) -> dict:
        """PCB焊接端子标准化设计"""
        pin_count = params.get("pin_count", 3)
        pin_pitch = params.get("pin_pitch", 2.54)
        pin_size = params.get("pin_size", (0.64, 0.64))
        thickness = params.get("thickness", 0.4)
        material = params.get("material", "C5191")

        design = {
            "terminal_type": "PCB焊接端子",
            "specification": f"{pin_count}Pin, Pitch {pin_pitch}mm",
            "pins": {
                "count": pin_count,
                "pitch": pin_pitch,
                "cross_section": f"{pin_size[0]}×{pin_size[1]}",
                "length": 4.0,
                "standoff": 1.0,
            },
            "body": {
                "width": pin_pitch * (pin_count + 1),
                "length": 12,
                "thickness": thickness,
            },
            "material": material,
            "plating": "镀锡",
            "strip_layout": {
                "strip_width": pin_pitch * (pin_count + 1) * 2 + 10,
                "step_distance": 20,
                "stations": 6,
                "edge_margin": 2.0,
                "pilot_hole_diameter": 1.5,
            },
            "die_config": {
                "length": 200,
                "width": 120,
                "upper_base": 25, "upper_pad": 8,
                "punch_plate": 18, "stripper": 10,
                "die": 20, "lower_pad": 8, "lower_base": 30,
                "closing_height": 150,
                "guide_diameter": 16, "guide_count": 4,
            },
            "key_processes": [
                "冲导正孔", "冲引脚外形", "冲裁",
                "折弯引脚", "切断",
            ],
            "quality_checks": [
                f"引脚间距公差 ±0.1mm",
                "引脚共面性 ≤0.1mm",
                "可焊性 ≥95%",
            ],
        }
        return {"success": True, "design": design, "message": "PCB焊接端子设计方案已生成"}

    # ========================================================================
    # 模具结构 Skill
    # ========================================================================

    def _handle_progressive_die_layout(self, params: dict) -> dict:
        """级进模排样设计Skill"""
        part_length = params.get("part_length", 25)
        part_width = params.get("part_width", 10)
        strip_width = params.get("strip_width", 50)
        thickness = params.get("thickness", 0.5)
        material = params.get("material", "C5191")

        # 搭边值计算（按料厚）
        edge_margin = max(1.5, thickness * 3)
        bridge_width = max(1.5, thickness * 2)
        step_distance = part_length + bridge_width

        # 材料利用率
        part_area = part_length * part_width
        utilization = part_area / (step_distance * strip_width) * 100

        return {
            "success": True,
            "layout": {
                "strip_width": strip_width,
                "step_distance": round(step_distance, 2),
                "edge_margin": round(edge_margin, 2),
                "bridge_width": round(bridge_width, 2),
                "part_width": part_width,
                "part_length": part_length,
                "material_utilization": round(utilization, 1),
                "pilot_hole_diameter": max(1.5, thickness * 3),
                "pilot_hole_position": 5.0,
                "recommended_stations": max(5, int(part_length / 5)),
            },
            "message": f"排样方案: 料宽{strip_width}mm, 步距{round(step_distance, 2)}mm, 利用率{round(utilization, 1)}%"
        }

    def _handle_mold_base_selection(self, params: dict) -> dict:
        """模架选型Skill"""
        die_length = params.get("die_length", 300)
        die_width = params.get("die_width", 200)
        closing_height = params.get("closing_height", 200)

        # 模架标准选型
        mold_bases = [
            {"size": "200×150", "min_length": 150, "max_length": 250, "min_width": 100, "max_width": 180},
            {"size": "250×200", "min_length": 200, "max_length": 300, "min_width": 150, "max_width": 250},
            {"size": "300×250", "min_length": 250, "max_length": 350, "min_width": 200, "max_width": 300},
            {"size": "350×300", "min_length": 300, "max_length": 400, "min_width": 250, "max_width": 350},
            {"size": "400×350", "min_length": 350, "max_length": 500, "min_width": 300, "max_width": 400},
        ]

        selected = None
        for mb in mold_bases:
            if mb["min_length"] <= die_length <= mb["max_length"] and mb["min_width"] <= die_width <= mb["max_width"]:
                selected = mb
                break

        if not selected:
            selected = mold_bases[-1]  # 默认最大

        guide_diameter = 20 if closing_height < 200 else 25
        guide_count = 4

        return {
            "success": True,
            "mold_base": {
                "size": selected["size"],
                "die_length": die_length,
                "die_width": die_width,
                "closing_height": closing_height,
                "guide_diameter": guide_diameter,
                "guide_count": guide_count,
                "guide_type": "滚珠导柱导套",
                "upper_base": 35,
                "upper_pad": 10,
                "punch_plate": 25,
                "stripper": 15,
                "die": 30,
                "lower_pad": 10,
                "lower_base": 40,
            },
            "message": f"推荐模架规格: {selected['size']}, 导柱φ{guide_diameter}×{guide_count}"
        }

    def _handle_bom_generation(self, params: dict) -> dict:
        """BOM自动生成Skill"""
        die_config = params.get("die_config", {})
        terminal_type = params.get("terminal_type", "通用")

        bom_items = [
            {"序号": 1, "零件号": "UP-001", "名称": "上模座", "规格": "300×200×35", "材质": "HT250", "数量": 1, "备注": ""},
            {"序号": 2, "零件号": "UP-002", "名称": "上垫板", "规格": "300×200×10", "材质": "45#淬火", "数量": 1, "备注": "HRC45-50"},
            {"序号": 3, "零件号": "UP-003", "名称": "凸模固定板", "规格": "300×200×25", "材质": "45#淬火", "数量": 1, "备注": "HRC45-50"},
            {"序号": 4, "零件号": "UP-004", "名称": "卸料板", "规格": "300×200×15", "材质": "Cr12", "数量": 1, "备注": "HRC50-55"},
            {"序号": 5, "零件号": "LP-001", "名称": "凹模板", "规格": "300×200×30", "材质": "SKD11", "数量": 1, "备注": "HRC60-62"},
            {"序号": 6, "零件号": "LP-002", "名称": "下垫板", "规格": "300×200×10", "材质": "45#淬火", "数量": 1, "备注": "HRC45-50"},
            {"序号": 7, "零件号": "LP-003", "名称": "下模座", "规格": "300×200×40", "材质": "HT250", "数量": 1, "备注": ""},
            {"序号": 8, "零件号": "GD-001", "名称": "导柱", "规格": "φ25×180", "材质": "GCr15", "数量": 4, "备注": "HRC60-62"},
            {"序号": 9, "零件号": "GD-002", "名称": "导套", "规格": "φ25×80", "材质": "GCr15", "数量": 4, "备注": "HRC58-60"},
            {"序号": 10, "零件号": "PU-001", "名称": "冲头", "规格": "φ8×60", "材质": "SKD11", "数量": 5, "备注": "HRC60-62"},
            {"序号": 11, "零件号": "SC-001", "名称": "内六角螺丝", "规格": "M8×30", "材质": "12.9级", "数量": 20, "备注": "GB/T 70.1"},
            {"序号": 12, "零件号": "SC-002", "名称": "内六角螺丝", "规格": "M6×20", "材质": "12.9级", "数量": 16, "备注": "GB/T 70.1"},
            {"序号": 13, "零件号": "DW-001", "名称": "圆柱销", "规格": "φ8×25", "材质": "45#", "数量": 8, "备注": "GB/T 119.1"},
            {"序号": 14, "零件号": "SP-001", "名称": "矩形弹簧", "规格": "φ32×80", "材质": "65Mn", "数量": 8, "备注": "蓝色轻载"},
            {"序号": 15, "零件号": "GP-001", "名称": "导正针", "规格": "φ2.5×15", "材质": "SKH51", "数量": 2, "备注": "HRC62-64"},
        ]

        return {
            "success": True,
            "bom": bom_items,
            "total_items": len(bom_items),
            "message": f"BOM已生成，共{len(bom_items)}项"
        }

    # ========================================================================
    # 出图规范 Skill
    # ========================================================================

    def _handle_gb_drawing_standard(self, params: dict) -> dict:
        """国标制图规范Skill"""
        return {
            "success": True,
            "standards": {
                "图纸幅面": "GB/T 14689",
                "比例": "GB/T 14690",
                "字体": "GB/T 14691",
                "图线": "GB/T 4457.4",
                "剖面符号": "GB/T 4457.5",
                "尺寸标注": "GB/T 4458.4",
                "公差与配合": "GB/T 1800",
                "形位公差": "GB/T 1182",
                "表面粗糙度": "GB/T 131",
                "装配图": "GB/T 4458.2",
            },
            "defaults": {
                "text_height": "3.5mm",
                "arrow_size": "3.0mm",
                "line_width_thick": "0.5mm",
                "line_width_thin": "0.25mm",
                "dimension_unit": "mm",
                "precision": "2位小数",
                "title_block": "标准标题栏",
            },
            "message": "国标制图规范已加载"
        }

    def _handle_enterprise_standard(self, params: dict) -> dict:
        """企业标准标注规范Skill"""
        return {
            "success": True,
            "standards": {
                "图层命名": "符合企业端子模具图层规范",
                "颜色规范": "冲裁线-红, 成型线-蓝, 标注-品红, 文字-白",
                "线宽规范": "外形线0.3mm, 内孔线0.25mm, 标注线0.18mm",
                "标注规范": "关键尺寸标注公差, 参考尺寸标注括号",
                "BOM规范": "零件号编码规则: 模块-序号",
                "技术要求": "热处理、表面处理、未注公差按GB/T 1804-m",
            },
            "message": "企业标准标注规范已加载"
        }


# 单例
_skill_handlers = None


def get_skill_handlers() -> SkillHandlers:
    global _skill_handlers
    if _skill_handlers is None:
        _skill_handlers = SkillHandlers()
    return _skill_handlers


def register_skill_handlers():
    """将Skill处理器注册到SkillExecutor"""
    from backend.ai_cad_center import get_ai_center
    ai_center = get_ai_center()
    handlers = get_skill_handlers()

    for skill_name in [
        "端子品类设计-电源插片", "端子品类设计-FASTON快接",
        "端子品类设计-冷压端子", "端子品类设计-弹片接触",
        "端子品类设计-PCB焊接",
        "模具结构-级进模排样", "模具结构-模架选型", "模具结构-BOM生成",
        "出图规范-国标制图", "出图规范-企业标准",
    ]:
        handler = handlers.get_handler(skill_name)
        if handler:
            ai_center.skills.register_handler(skill_name, handler)