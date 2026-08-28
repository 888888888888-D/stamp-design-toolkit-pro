"""
CadRepoMixin：端子工具箱 / CAD 相关表的 CRUD 与默认数据初始化。

涉及表：
    terminal_line_style / cad_symbol_lib / skill_library / cad_block_lib
    cad_tool_history / mcp_service_config / design_session

从原 database.py 行 1182-1447 提取，方法签名与实现保持一致。
"""

from __future__ import annotations

import json

from core.sql_security import build_set_clause
from .base import logger


class CadRepoMixin:
    """CAD 工具箱仓储（线条样式 / 标注符号 / 标准块 / Skill 库 / 设计会话）。"""

    # ==================== 端子工具箱 v2.0 初始化数据 ====================

    def init_cad_toolbox_data(self):
        """初始化端子工具箱默认数据（36项线条样式+标注符号+Skill库+标准块库）"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM terminal_line_style")
        if cursor.fetchone()[0] > 0:
            return

        # 36项默认线条样式
        default_styles = [
            # 冲裁类线条（11项）
            ("冲裁类", "外形冲裁线", 0.30, 1, "CONTINUOUS", "PUNCH_OUTLINE", "通用", "零件外形冲裁轮廓线"),
            ("冲裁类", "内孔冲裁线", 0.25, 2, "CONTINUOUS", "PUNCH_HOLE", "通用", "内孔冲裁轮廓线"),
            ("冲裁类", "刃口线", 0.35, 4, "CONTINUOUS", "CUTTING_EDGE", "通用", "冲裁刃口线"),
            ("冲裁类", "废料线", 0.18, 8, "DASHED", "SCRAP", "通用", "废料区域标识线"),
            ("冲裁类", "搭边线", 0.20, 3, "CENTER", "BRIDGE", "通用", "搭边/桥接标识线"),
            ("冲裁类", "载体线", 0.25, 5, "CONTINUOUS", "CARRIER", "通用", "料带载体轮廓线"),
            ("冲裁类", "步距线", 0.20, 2, "CENTER", "STEP_LINE", "通用", "工位步距分隔线"),
            ("冲裁类", "导正孔线", 0.25, 4, "CONTINUOUS", "PILOT_HOLE", "通用", "导正孔轮廓线"),
            ("冲裁类", "定位孔线", 0.25, 6, "CONTINUOUS", "LOCATING_HOLE", "通用", "定位孔轮廓线"),
            ("冲裁类", "分模线", 0.30, 6, "DASHED", "PARTING_LINE", "通用", "上下模分型线"),
            ("冲裁类", "轮廓基准线", 0.20, 7, "CENTER", "REFERENCE", "通用", "轮廓基准线"),
            # 成型类线条（10项）
            ("成型类", "折弯线", 0.25, 1, "DASHED", "BEND_LINE", "通用", "折弯成型线"),
            ("成型类", "压筋线", 0.25, 4, "CONTINUOUS", "RIB_LINE", "通用", "压筋/加强筋线"),
            ("成型类", "凸包线", 0.25, 3, "CONTINUOUS", "EMBOSS_LINE", "通用", "凸包成型轮廓线"),
            ("成型类", "卷圆轮廓线", 0.25, 5, "CONTINUOUS", "CURLING", "通用", "卷圆成型轮廓线"),
            ("成型类", "刺破齿线", 0.20, 1, "CONTINUOUS", "IDC_TOOTH", "通用", "刺破端子齿形线"),
            ("成型类", "倒刺轮廓线", 0.20, 1, "CONTINUOUS", "BARB", "通用", "倒刺/防脱结构线"),
            ("成型类", "回弹补偿线", 0.20, 4, "DASHED", "SPRINGBACK", "通用", "回弹补偿参考线"),
            ("成型类", "成型分型线", 0.25, 6, "DASHED", "FORM_PARTING", "通用", "成型工艺分型线"),
            ("成型类", "压印线", 0.20, 7, "CONTINUOUS", "MARKING", "通用", "压印/刻字线"),
            ("成型类", "翻边线", 0.25, 3, "CONTINUOUS", "FLANGE", "通用", "翻边成型轮廓线"),
            # 标注辅助线（8项）
            ("标注辅助", "尺寸标注线", 0.18, 6, "CONTINUOUS", "DIMENSIONS", "通用", "尺寸标注线"),
            ("标注辅助", "形位公差线", 0.18, 6, "CONTINUOUS", "TOLERANCE", "通用", "形位公差标注线"),
            ("标注辅助", "剖面线", 0.18, 9, "DASHED", "SECTION_LINE", "通用", "剖面位置标识线"),
            ("标注辅助", "中心线", 0.18, 2, "CENTER", "CENTER_LINE", "通用", "中心线"),
            ("标注辅助", "虚线", 0.18, 8, "DASHED", "HIDDEN", "通用", "隐藏轮廓虚线"),
            ("标注辅助", "剖切符号线", 0.25, 4, "CONTINUOUS", "SECTION_SYMBOL", "通用", "剖切符号线"),
            ("标注辅助", "折弯角度线", 0.18, 3, "DASHED", "BEND_ANGLE", "通用", "折弯角度标注线"),
            ("标注辅助", "送料方向线", 0.25, 2, "CENTER", "FEED_DIRECTION", "通用", "送料方向指示线"),
            # 结构类线条（7项）
            ("结构类", "模板边框线", 0.35, 7, "CONTINUOUS", "PLATE_OUTLINE", "通用", "模板/镶件外框线"),
            ("结构类", "镶件分界线", 0.25, 6, "DASHED", "INSERT_LINE", "通用", "镶件分界线"),
            ("结构类", "螺丝孔线", 0.25, 4, "CONTINUOUS", "SCREW_HOLE", "通用", "螺丝孔轮廓线"),
            ("结构类", "销钉孔线", 0.25, 4, "CONTINUOUS", "DOWEL_HOLE", "通用", "销钉孔轮廓线"),
            ("结构类", "导柱孔线", 0.30, 5, "CONTINUOUS", "GUIDE_HOLE", "通用", "导柱孔轮廓线"),
            ("结构类", "弹簧孔线", 0.25, 3, "CONTINUOUS", "SPRING_HOLE", "通用", "弹簧孔轮廓线"),
            ("结构类", "浮升销孔线", 0.25, 4, "CONTINUOUS", "LIFTER_HOLE", "通用", "浮升销孔轮廓线"),
        ]
        cursor.executemany(
            """INSERT INTO terminal_line_style
               (category, type_name, line_width, color_index, linetype, target_layer, terminal_type, description)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            default_styles
        )

        # 标注符号库初始化
        default_symbols = [
            ("粗糙度符号", "标注符号", '{"type":"roughness","values":["Ra 0.8","Ra 1.6","Ra 3.2","Ra 6.3","Ra 12.5"]}', "GB/T 131", "表面粗糙度标注符号"),
            ("基准符号", "标注符号", '{"type":"datum","style":"filled_triangle"}', "GB/T 1182", "形位公差基准符号"),
            ("研磨符号", "标注符号", '{"type":"grinding","text":"研磨"}', "", "研磨加工面标识"),
            ("剖切符号", "标注符号", '{"type":"section","arrow_style":"filled"}', "GB/T 4458.6", "剖视图剖切位置符号"),
            ("球形序号", "标注符号", '{"type":"balloon","diameter":8}', "GB/T 4458.2", "零件序号球形标注"),
            ("直径符号", "标注符号", '{"type":"diameter","prefix":"φ"}', "GB/T 4458.4", "直径尺寸前缀符号"),
            ("焊接符号", "标注符号", '{"type":"weld","styles":["角焊","点焊","缝焊"]}', "GB/T 324", "焊接符号标注"),
            ("锥度符号", "标注符号", '{"type":"taper","symbol":"▷"}', "GB/T 15754", "锥度/斜度符号"),
        ]
        cursor.executemany(
            """INSERT INTO cad_symbol_lib
               (symbol_name, category, params, standard_code, description)
               VALUES (?, ?, ?, ?, ?)""",
            default_symbols
        )

        # Skill库初始化
        default_skills = [
            ("端子品类设计-电源插片", "端子设计", "电源插片端子标准化设计流程", "skills/power_insert_skill", "1.0", 1),
            ("端子品类设计-FASTON快接", "端子设计", "FASTON快接端子标准化设计流程", "skills/faston_skill", "1.0", 1),
            ("端子品类设计-冷压端子", "端子设计", "冷压接线端子标准化设计流程", "skills/crimp_skill", "1.0", 1),
            ("端子品类设计-弹片接触", "端子设计", "弹片接触端子标准化设计流程", "skills/spring_contact_skill", "1.0", 1),
            ("端子品类设计-PCB焊接", "端子设计", "PCB焊接端子标准化设计流程", "skills/pcb_solder_skill", "1.0", 1),
            ("模具结构-级进模排样", "模具设计", "级进模排样设计Skill", "skills/progressive_die_layout_skill", "1.0", 1),
            ("模具结构-模架选型", "模具设计", "模架标准选型Skill", "skills/mold_base_selection_skill", "1.0", 1),
            ("模具结构-BOM生成", "模具设计", "模具BOM自动生成Skill", "skills/bom_generation_skill", "1.0", 1),
            ("出图规范-国标制图", "出图规范", "国标制图规范Skill", "skills/gb_drawing_standard_skill", "1.0", 1),
            ("出图规范-企业标准", "出图规范", "企业标准标注规范Skill", "skills/enterprise_standard_skill", "1.0", 1),
        ]
        cursor.executemany(
            """INSERT INTO skill_library
               (skill_name, category, description, file_path, version, is_enabled)
               VALUES (?, ?, ?, ?, ?, ?)""",
            default_skills
        )

        # 标准块库初始化
        default_blocks = [
            # 模架标准件
            ("模架标准件", "导柱", "精密导柱，带滚珠保持架", '{"spec":"φ20×150","material":"GCr15","hardness":"HRC60-62"}', '{"PART_NO":"GD-001","MATERIAL":"GCr15","SPEC":"φ20×150","HARDNESS":"HRC60-62"}', ""),
            ("模架标准件", "导套", "精密导套，带滚珠保持架", '{"spec":"φ20×80","material":"GCr15","hardness":"HRC58-60"}', '{"PART_NO":"GD-002","MATERIAL":"GCr15","SPEC":"φ20×80","HARDNESS":"HRC58-60"}', ""),
            ("模架标准件", "上模座", "标准上模座板", '{"spec":"300×200×35","material":"HT250"}', '{"PART_NO":"MB-001","MATERIAL":"HT250","SPEC":"300×200×35"}', ""),
            ("模架标准件", "下模座", "标准下模座板", '{"spec":"300×200×40","material":"HT250"}', '{"PART_NO":"MB-002","MATERIAL":"HT250","SPEC":"300×200×40"}', ""),
            ("模架标准件", "上垫板", "上垫板，淬火处理", '{"spec":"300×200×10","material":"45#淬火","hardness":"HRC45-50"}', '{"PART_NO":"PL-001","MATERIAL":"45#淬火","SPEC":"300×200×10","HARDNESS":"HRC45-50"}', ""),
            ("模架标准件", "凸模固定板", "凸模固定板，淬火处理", '{"spec":"300×200×25","material":"45#淬火","hardness":"HRC45-50"}', '{"PART_NO":"PL-002","MATERIAL":"45#淬火","SPEC":"300×200×25","HARDNESS":"HRC45-50"}', ""),
            ("模架标准件", "卸料板", "卸料板，Cr12材质", '{"spec":"300×200×15","material":"Cr12","hardness":"HRC50-55"}', '{"PART_NO":"PL-003","MATERIAL":"Cr12","SPEC":"300×200×15","HARDNESS":"HRC50-55"}', ""),
            ("模架标准件", "凹模板", "凹模板，SKD11材质", '{"spec":"300×200×30","material":"SKD11","hardness":"HRC60-62"}', '{"PART_NO":"PL-004","MATERIAL":"SKD11","SPEC":"300×200×30","HARDNESS":"HRC60-62"}', ""),
            ("模架标准件", "下垫板", "下垫板，淬火处理", '{"spec":"300×200×10","material":"45#淬火","hardness":"HRC45-50"}', '{"PART_NO":"PL-005","MATERIAL":"45#淬火","SPEC":"300×200×10","HARDNESS":"HRC45-50"}', ""),
            # 工作零件
            ("工作零件", "圆凸模", "标准圆凸模，带挂台", '{"spec":"φ8×60","material":"SKD11","hardness":"HRC60-62"}', '{"PART_NO":"PU-001","MATERIAL":"SKD11","SPEC":"φ8×60","HARDNESS":"HRC60-62"}', ""),
            ("工作零件", "异形凸模", "异形凸模，线切割加工", '{"spec":"定制","material":"SKD11","hardness":"HRC60-62"}', '{"PART_NO":"PU-002","MATERIAL":"SKD11","SPEC":"定制","HARDNESS":"HRC60-62"}', ""),
            ("工作零件", "凹模镶件", "标准凹模镶件", '{"spec":"30×30×25","material":"SKD11","hardness":"HRC60-62"}', '{"PART_NO":"DI-001","MATERIAL":"SKD11","SPEC":"30×30×25","HARDNESS":"HRC60-62"}', ""),
            ("工作零件", "成型镶件", "成型镶件", '{"spec":"定制","material":"DC53","hardness":"HRC58-60"}', '{"PART_NO":"FI-001","MATERIAL":"DC53","SPEC":"定制","HARDNESS":"HRC58-60"}', ""),
            ("工作零件", "折弯凸模", "折弯成型凸模", '{"spec":"定制","material":"SKD11","hardness":"HRC60-62"}', '{"PART_NO":"BP-001","MATERIAL":"SKD11","SPEC":"定制","HARDNESS":"HRC60-62"}', ""),
            ("工作零件", "折弯凹模", "折弯成型凹模", '{"spec":"定制","material":"SKD11","hardness":"HRC60-62"}', '{"PART_NO":"BD-001","MATERIAL":"SKD11","SPEC":"定制","HARDNESS":"HRC60-62"}', ""),
            # 弹性元件
            ("弹性元件", "矩形弹簧", "标准矩形截面弹簧", '{"spec":"φ32×80","material":"65Mn","color":"蓝色(轻载)"}', '{"PART_NO":"SP-001","MATERIAL":"65Mn","SPEC":"φ32×80"}', ""),
            ("弹性元件", "矩形弹簧(中载)", "中载矩形弹簧", '{"spec":"φ25×60","material":"65Mn","color":"红色(中载)"}', '{"PART_NO":"SP-002","MATERIAL":"65Mn","SPEC":"φ25×60"}', ""),
            ("弹性元件", "矩形弹簧(重载)", "重载矩形弹簧", '{"spec":"φ20×50","material":"65Mn","color":"黄色(重载)"}', '{"PART_NO":"SP-003","MATERIAL":"65Mn","SPEC":"φ20×50"}', ""),
            ("弹性元件", "氮气弹簧", "氮气弹簧，高寿命", '{"spec":"φ25×80","pressure":"150N"}', '{"PART_NO":"GS-001","MATERIAL":"合金钢","SPEC":"φ25×80"}', ""),
            ("弹性元件", "浮升销", "浮升销组件", '{"spec":"φ8×30","material":"SKD11","hardness":"HRC58-60"}', '{"PART_NO":"LP-001","MATERIAL":"SKD11","SPEC":"φ8×30","HARDNESS":"HRC58-60"}', ""),
            # 紧固件
            ("紧固件", "内六角螺丝M6", "内六角圆柱头螺丝", '{"spec":"M6×20","material":"12.9级","standard":"GB/T 70.1"}', '{"PART_NO":"SC-001","MATERIAL":"12.9级","SPEC":"M6×20"}', ""),
            ("紧固件", "内六角螺丝M8", "内六角圆柱头螺丝", '{"spec":"M8×30","material":"12.9级","standard":"GB/T 70.1"}', '{"PART_NO":"SC-002","MATERIAL":"12.9级","SPEC":"M8×30"}', ""),
            ("紧固件", "内六角螺丝M10", "内六角圆柱头螺丝", '{"spec":"M10×40","material":"12.9级","standard":"GB/T 70.1"}', '{"PART_NO":"SC-003","MATERIAL":"12.9级","SPEC":"M10×40"}', ""),
            ("紧固件", "圆柱销φ6", "标准圆柱销", '{"spec":"φ6×20","material":"45#","standard":"GB/T 119.1"}', '{"PART_NO":"DW-001","MATERIAL":"45#","SPEC":"φ6×20"}', ""),
            ("紧固件", "圆柱销φ8", "标准圆柱销", '{"spec":"φ8×25","material":"45#","standard":"GB/T 119.1"}', '{"PART_NO":"DW-002","MATERIAL":"45#","SPEC":"φ8×25"}', ""),
            ("紧固件", "导正针", "精密导正针", '{"spec":"φ2.5×15","material":"SKH51","hardness":"HRC62-64"}', '{"PART_NO":"GP-001","MATERIAL":"SKH51","SPEC":"φ2.5×15","HARDNESS":"HRC62-64"}', ""),
            ("紧固件", "导正针(大)", "精密导正针", '{"spec":"φ4×20","material":"SKH51","hardness":"HRC62-64"}', '{"PART_NO":"GP-002","MATERIAL":"SKH51","SPEC":"φ4×20","HARDNESS":"HRC62-64"}', ""),
        ]
        cursor.executemany(
            """INSERT INTO cad_block_lib (category, block_name, description, param_def, attributes, file_path)
               VALUES (?, ?, ?, ?, ?, ?)""",
            default_blocks
        )

        conn.commit()

    # ==================== 端子工具箱 CRUD ====================

    def get_line_styles(self, category: str = None) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        if category:
            cursor.execute(
                "SELECT * FROM terminal_line_style WHERE category = ? ORDER BY id",
                (category,)
            )
        else:
            cursor.execute("SELECT * FROM terminal_line_style ORDER BY category, id")
        return [dict(row) for row in cursor.fetchall()]

    def update_line_style(self, style_id: int, data: dict) -> bool:
        conn = self._get_connection()
        cursor = conn.cursor()
        clause, values = build_set_clause(
            ["line_width", "color_index", "linetype", "target_layer", "description"], data
        )
        if not clause:
            return False
        values.append(style_id)
        cursor.execute(f"UPDATE terminal_line_style SET {clause} WHERE id = ?", values)
        conn.commit()
        return cursor.rowcount > 0

    def save_line_styles_batch(self, styles: list) -> int:
        conn = self._get_connection()
        cursor = conn.cursor()
        count = 0
        for s in styles:
            cursor.execute(
                "UPDATE terminal_line_style SET line_width=?, color_index=?, linetype=?, target_layer=? WHERE id=?",
                (s.get("line_width"), s.get("color_index"), s.get("linetype"), s.get("target_layer"), s.get("id"))
            )
            count += cursor.rowcount
        conn.commit()
        return count

    def get_cad_blocks(self, category: str = None) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        if category:
            cursor.execute("SELECT * FROM cad_block_lib WHERE category = ? ORDER BY block_name", (category,))
        else:
            cursor.execute("SELECT * FROM cad_block_lib ORDER BY category, block_name")
        return [dict(row) for row in cursor.fetchall()]

    def add_cad_block(self, block_data: dict) -> int:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO cad_block_lib (category, block_name, description, param_def, attributes, file_path)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (block_data.get("category"), block_data.get("block_name"),
             block_data.get("description"), json.dumps(block_data.get("param_def", {}), ensure_ascii=False),
             json.dumps(block_data.get("attributes", {}), ensure_ascii=False),
             block_data.get("file_path"))
        )
        conn.commit()
        return cursor.lastrowid

    def get_cad_symbols(self, category: str = None) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        if category:
            cursor.execute("SELECT * FROM cad_symbol_lib WHERE category = ? ORDER BY symbol_name", (category,))
        else:
            cursor.execute("SELECT * FROM cad_symbol_lib ORDER BY category, symbol_name")
        return [dict(row) for row in cursor.fetchall()]

    def save_cad_tool_history(self, operation_type: str, params: dict = None, result: dict = None) -> int:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO cad_tool_history (operation_type, params, result) VALUES (?, ?, ?)",
            (operation_type, json.dumps(params or {}, ensure_ascii=False),
             json.dumps(result or {}, ensure_ascii=False))
        )
        conn.commit()
        return cursor.lastrowid

    def get_cad_tool_history(self, limit: int = 50) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM cad_tool_history ORDER BY created_at DESC LIMIT ?", (limit,))
        return [dict(row) for row in cursor.fetchall()]

    def get_skills(self, category: str = None) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        if category:
            cursor.execute("SELECT * FROM skill_library WHERE category = ? ORDER BY skill_name", (category,))
        else:
            cursor.execute("SELECT * FROM skill_library ORDER BY category, skill_name")
        return [dict(row) for row in cursor.fetchall()]

    def toggle_skill(self, skill_id: int, enabled: bool) -> bool:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE skill_library SET is_enabled = ? WHERE id = ?", (1 if enabled else 0, skill_id))
        conn.commit()
        return cursor.rowcount > 0

    def get_mcp_services(self) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM mcp_service_config ORDER BY id")
        return [dict(row) for row in cursor.fetchall()]

    def save_design_session(self, session_name: str, context_data: dict) -> int:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO design_session (session_name, context_data) VALUES (?, ?)",
            (session_name, json.dumps(context_data, ensure_ascii=False))
        )
        conn.commit()
        return cursor.lastrowid

    def get_design_sessions(self, limit: int = 20) -> list:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM design_session ORDER BY updated_at DESC LIMIT ?", (limit,))
        return [dict(row) for row in cursor.fetchall()]
