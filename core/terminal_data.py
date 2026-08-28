"""
小家电五金冲压端子完整知识库 v2.0
纯数据模块，无 GUI 依赖，包含端子分类、材料库、电镀工艺、
缺陷知识库、冲裁间隙表、回弹系数表、安规参数表等全部业务数据。
嵌入 7 大类 30+ 细分端子类型的完整业务知识。
"""

from typing import Any

# ==============================================================================
# 一、端子分类体系（7大类）
# ==============================================================================

TERMINAL_CATEGORIES = [
    {
        "id": "power_input",
        "name": "电源输入类端子",
        "code": "PWR",
        "description": "用于家电电源输入接口的端子，承载交流电流",
        "applications": ["电饭煲", "电水壶", "电磁炉", "破壁机", "电吹风", "电烤箱", "微波炉"],
        "children": [
            {
                "id": "power_insert_2pin",
                "name": "国标两插电源插片",
                "spec": "10A/250V",
                "structure": "扁平插片，尾部带倒刺与接线耳",
                "material": "H62/H65黄铜、T2紫铜、镀锡钢带",
                "thickness": "1.0~1.5mm",
                "performance": {
                    "rated_current": "10A/16A",
                    "rated_voltage": "250V",
                    "planarity": "≤0.03mm",
                    "contact_resistance": "≤0.5mΩ",
                    "insertion_force": "10~30N",
                    "withdrawal_force": "≤30N",
                    "temperature_rise": "≤30K",
                },
                "surface_treatment": "滚镀亮锡3~8μm",
                "stamping_process": "8~12工位级进模",
                "die_key_points": [
                    "多折弯工位需精确控制折弯角度",
                    "倒刺成型需锋利刃口，保证倒刺与护套配合",
                    "平面度要求严格，需增加整形工位",
                    "插片端部需倒圆角R0.5防止刮伤",
                ],
                "common_defects": [
                    "插片平面度超差",
                    "倒刺拉脱力不足",
                    "插片端部毛刺",
                    "电镀厚度不均匀",
                    "折弯处裂纹",
                ],
            },
            {
                "id": "power_insert_3pin",
                "name": "国标三插电源插片",
                "spec": "16A/250V",
                "structure": "L/N/E三极插片，E极更长",
                "material": "H62/H65黄铜、T2紫铜",
                "thickness": "1.2~1.5mm",
                "performance": {
                    "rated_current": "16A",
                    "rated_voltage": "250V",
                    "planarity": "≤0.03mm",
                    "contact_resistance": "≤0.5mΩ",
                    "earth_contact_resistance": "≤0.1Ω",
                },
                "surface_treatment": "滚镀亮锡3~8μm",
                "stamping_process": "10~14工位级进模",
                "die_key_points": [
                    "E极需比L/N极长3~5mm",
                    "三极共面度要求一致",
                    "接地端子需单独校核接地电阻",
                ],
            },
            {
                "id": "figure8_tail",
                "name": "八字尾/品字尾公母插片",
                "spec": "10A/250V，6.3mm插片",
                "structure": "公端6.3mm扁平插片，母端弹性夹持",
                "material": "公端H62黄铜，母端C5191磷铜",
                "thickness": "0.5~0.8mm（母端弹性片）",
                "performance": {
                    "rated_current": "10A",
                    "rated_voltage": "250V",
                    "insertion_life": "≥1000次",
                    "contact_resistance": "≤1mΩ",
                    "insertion_force": "15~35N",
                },
                "surface_treatment": "滚镀亮锡或镀镍",
                "die_key_points": [
                    "母端弹性片需精确控制回弹",
                    "6.3mm插片宽度公差±0.05mm",
                    "插拔寿命测试需做1000次验证",
                ],
            },
            {
                "id": "earth_terminal",
                "name": "输入接地端子片",
                "spec": "接地电阻≤0.1Ω",
                "structure": "环形或叉形，带螺栓安装孔",
                "material": "H62黄铜、T2紫铜",
                "thickness": "0.8~1.2mm",
                "performance": {
                    "ground_resistance": "≤0.1Ω",
                    "mechanical_strength": "≥50N拉力",
                },
                "surface_treatment": "镀镍或镀锡",
                "die_key_points": [
                    "接地接触面积需≥20mm²",
                    "螺栓孔需倒角去毛刺",
                    "需做盐雾试验验证耐腐蚀",
                ],
            },
        ],
    },
    {
        "id": "quick_connect",
        "name": "内部快速连接类端子",
        "code": "QCN",
        "description": "用于家电内部线束快速插拔连接的端子",
        "applications": ["电饭煲内部线束", "洗衣机控制板", "空调内机", "微波炉高压线"],
        "children": [
            {
                "id": "faston_2.8",
                "name": "FASTON快接端子 2.8mm",
                "spec": "2.8×0.5/0.8mm",
                "structure": "插簧+插片公母套，弹爪夹持结构",
                "material": "公端H62黄铜，母端C5191磷铜",
                "thickness": "0.25~0.3mm",
                "performance": {
                    "rated_current": "5A",
                    "insertion_force": "5~15N",
                    "retention_force": "≥30N",
                    "contact_resistance": "≤2mΩ",
                    "insertion_life": "≥500次",
                },
                "surface_treatment": "滚镀亮锡3~5μm",
                "stamping_process": "12~16工位级进模",
                "die_key_points": [
                    "弹爪成型角度18~22°",
                    "回弹补偿2~4°",
                    "弹爪根部R角≥0.3mm防应力集中",
                    "夹持力需逐件SPC管控",
                ],
                "springback_compensation": "2°~4°",
            },
            {
                "id": "faston_4.8",
                "name": "FASTON快接端子 4.8mm",
                "spec": "4.8×0.5/0.8mm",
                "structure": "插簧+插片公母套",
                "material": "公端H62黄铜，母端C5191磷铜",
                "thickness": "0.3~0.4mm",
                "performance": {
                    "rated_current": "10A",
                    "insertion_force": "10~25N",
                    "retention_force": "≥50N",
                    "contact_resistance": "≤1.5mΩ",
                },
                "stamping_process": "12~18工位级进模",
                "springback_compensation": "2°~4°",
            },
            {
                "id": "faston_6.3",
                "name": "FASTON快接端子 6.3mm",
                "spec": "6.3×0.8mm",
                "structure": "插簧+插片公母套",
                "material": "公端H62黄铜，母端C5191磷铜",
                "thickness": "0.4~0.5mm",
                "performance": {
                    "rated_current": "16A",
                    "insertion_force": "15~35N",
                    "retention_force": "≥80N",
                    "contact_resistance": "≤1mΩ",
                },
                "stamping_process": "14~20工位级进模",
                "springback_compensation": "2°~4°",
            },
            {
                "id": "bullet_terminal",
                "name": "子弹头公母对插端子",
                "spec": "φ2.5~φ4.0mm",
                "structure": "公端子弹头锥形，母端卷圆夹持",
                "material": "公端H62黄铜，母端C5191磷铜",
                "thickness": "0.3~0.5mm",
                "performance": {
                    "rated_current": "5~15A",
                    "insertion_force": "8~20N",
                },
                "stamping_process": "卷圆成型+整形",
                "die_key_points": [
                    "卷圆成型需4~6步渐进",
                    "圆度公差±0.05mm",
                    "需整形工位保证圆度",
                ],
            },
            {
                "id": "flag_terminal",
                "name": "旗型/L型快接端子",
                "spec": "90°折弯结构",
                "structure": "90°折弯插片，节省空间",
                "material": "H62黄铜",
                "thickness": "0.4~0.8mm",
                "performance": {
                    "rated_current": "10A",
                    "90deg_bend": "R角≥0.5mm",
                },
                "die_key_points": [
                    "90°折弯需控制折弯R角",
                    "折弯处需增加应力释放槽",
                    "需防折弯处裂纹",
                ],
            },
            {
                "id": "idc_terminal",
                "name": "刺破式IDC端子",
                "spec": "适配AWG18~AWG28",
                "structure": "V型刃口刺破线皮与导体接触",
                "material": "C5191磷铜、C5210磷铜",
                "thickness": "0.3~0.5mm",
                "performance": {
                    "piercing_force": "50~150N",
                    "wire_retention": "≥30N",
                    "blade_gap": "双边3%~4%料厚",
                },
                "die_key_points": [
                    "刃口间隙双边3%~4%料厚",
                    "镶件精度±0.005mm",
                    "刺破齿硬度HRC58~62",
                    "刃口需镜面抛光Ra≤0.1μm",
                ],
            },
            {
                "id": "multi_pin_terminal",
                "name": "条形连接器多Pin端子",
                "spec": "2.54mm/3.96mm间距",
                "structure": "多Pin并排，带定位结构",
                "material": "C5191磷铜、H62黄铜",
                "thickness": "0.25~0.4mm",
                "performance": {
                    "pin_pitch_tolerance": "±0.05mm",
                    "coplanarity": "≤0.1mm",
                    "pin_count": "2~40Pin",
                },
                "die_key_points": [
                    "多Pin并排冲压需保证Pin距精度",
                    "共面度需增加整形工位",
                    "定位孔需精确导正",
                ],
            },
            # ===== 新增：快插式端子补充类型（带锁/耐高温/双线/焊板/防呆） =====
            {
                "id": "faston_locked",
                "name": "带锁插簧端子",
                "spec": "4.8/6.3mm，带倒扣锁扣",
                "structure": "插簧+倒扣锁扣，防脱落",
                "material": "C5191磷铜",
                "thickness": "0.4~0.6mm",
                "performance": {
                    "rated_current": "10~16A",
                    "retention_force": "≥100N",
                    "vibration_resistance": "≥10G",
                    "insertion_life": "≥500次",
                },
                "surface_treatment": "滚镀亮锡3~5μm",
                "stamping_process": "14~18工位级进模",
                "national_code": "DJ621-L系列",
                "process_route": "automatic",
                "sub_group": "母端",
                "app_scene": ["电机", "震动类家电", "汽车线束"],
                "die_key_points": [
                    "倒扣成型角度30~35°",
                    "倒扣根部R角≥0.3mm防应力集中",
                    "倒扣高度公差±0.02mm",
                    "锁扣需做插拔寿命验证",
                ],
                "common_defects": ["锁扣失效", "倒扣高度超差", "插拔力异常"],
            },
            {
                "id": "faston_high_temp",
                "name": "耐高温插簧端子",
                "spec": "4.8/6.3mm，耐温200℃以上",
                "structure": "不锈钢基材/镀镍层，耐高温回弹",
                "material": "SUS301不锈钢、C17200铍铜",
                "thickness": "0.4~0.6mm",
                "performance": {
                    "rated_current": "10~16A",
                    "max_temp": 200,
                    "thermal_deformation": "≤0.05mm",
                    "contact_resistance": "≤2mΩ",
                },
                "surface_treatment": "镀镍2~5μm",
                "stamping_process": "14~18工位级进模",
                "national_code": "DJ621-H系列",
                "process_route": "automatic",
                "sub_group": "母端",
                "app_scene": ["发热盘", "温控器高温区", "电烤箱", "电陶炉"],
                "die_key_points": [
                    "不锈钢回弹大，需补偿3~6°",
                    "高温下接触压力需保持",
                    "镀层需耐高温不扩散",
                ],
                "common_defects": ["高温回弹", "镀层扩散", "接触压力衰减"],
            },
            {
                "id": "faston_dual_wire",
                "name": "双线管型插簧端子",
                "spec": "4.8/6.3mm，双压线筒",
                "structure": "插簧+双压线筒，支持双线并接",
                "material": "C5191磷铜、H62黄铜",
                "thickness": "0.4~0.6mm",
                "performance": {
                    "rated_current": "10~16A",
                    "wire_count": 2,
                    "pullout_force": "≥50N/线",
                },
                "stamping_process": "16~20工位级进模",
                "national_code": "DJ621-D系列",
                "process_route": "automatic",
                "sub_group": "母端",
                "app_scene": ["电源分线", "并线场景", "多灯并接"],
                "die_key_points": [
                    "双压线筒导电面积需均衡",
                    "压接筒内壁需滚花增强摩擦力",
                    "双线压接力需匹配",
                ],
                "common_defects": ["压接不平衡", "压线筒裂纹"],
            },
            {
                "id": "blade_solder_pcb",
                "name": "焊板式插片端子",
                "spec": "2.8/4.8/6.3mm，直脚/弯脚",
                "structure": "插片+焊接引脚，板端对线束对插",
                "material": "H62黄铜、C5191磷铜",
                "thickness": "0.5~0.8mm",
                "performance": {
                    "rated_current": "10~16A",
                    "perpendicularity": "≤0.05mm",
                    "solderability": "≥95%润湿面积",
                },
                "surface_treatment": "滚镀亮锡5~8μm",
                "stamping_process": "10~14工位级进模",
                "national_code": "DJ611-W系列",
                "process_route": "solder",
                "sub_group": "公端",
                "sub_types": ["直脚", "弯脚"],
                "app_scene": ["PCB板端", "电源板输入输出", "控制板焊接"],
                "die_key_points": [
                    "引脚垂直度需严格控制",
                    "共面度影响焊接质量",
                    "插片宽度公差±0.05mm",
                ],
                "common_defects": ["引脚共面度超差", "可焊性不良", "插片宽度超差"],
            },
            {
                "id": "blade_polarized",
                "name": "防呆插片端子",
                "spec": "2.8/4.8/6.3mm，带定位凸点",
                "structure": "插片+定位凸点，防止插反插错",
                "material": "H62黄铜",
                "thickness": "0.5~0.8mm",
                "performance": {
                    "rated_current": "10~16A",
                    "polarization": "单向插接",
                },
                "stamping_process": "12~16工位级进模",
                "national_code": "DJ611-P系列",
                "process_route": "automatic",
                "sub_group": "公端",
                "app_scene": ["防呆要求场景", "安规认证产品", "消费者可接触接口"],
                "die_key_points": [
                    "定位凸点高度公差±0.02mm",
                    "凸点位置需精确",
                    "防呆结构需做插反测试",
                ],
                "common_defects": ["凸点高度超差", "防呆失效"],
            },
        ],
    },
    {
        "id": "crimp_terminal",
        "name": "冷压接线类端子",
        "code": "CRP",
        "description": "通过冷压接方式连接导线的端子",
        "applications": ["家电内部接线", "配电箱", "控制柜", "电机接线"],
        "children": [
            {
                "id": "o_type_terminal",
                "name": "O型圆形冷压端子(RV系列)",
                "spec": "RV1.25~RV8",
                "structure": "圆形压接筒+螺栓安装孔",
                "material": "T2紫铜、H62黄铜",
                "thickness": "0.5~1.2mm",
                "performance": {
                    "wire_range": "0.5~8mm²",
                    "bolt_size": "M3~M8",
                    "pullout_force": "≥50N(1.25mm²)~≥300N(8mm²)",
                },
                "stamping_process": "4~6步卷圆成型",
                "die_key_points": [
                    "卷圆展开需精确计算",
                    "圆度公差±0.02mm",
                    "压接筒内壁需滚花增强摩擦力",
                    "螺栓孔需倒角去毛刺",
                ],
            },
            {
                "id": "u_type_terminal",
                "name": "叉型/U型冷压端子(SV系列)",
                "spec": "SV1.25~SV5.5",
                "structure": "U型开口+压接筒",
                "material": "T2紫铜",
                "thickness": "0.5~1.0mm",
                "performance": {
                    "wire_range": "0.5~5.5mm²",
                },
                "die_key_points": [
                    "U型开口宽度需与螺栓匹配",
                    "开口处需倒角防刮伤",
                ],
            },
            {
                "id": "pin_type_terminal",
                "name": "针型/管型冷压端子",
                "spec": "φ1.0~φ3.0mm",
                "structure": "管状压接筒",
                "material": "T2紫铜",
                "thickness": "0.3~0.6mm",
                "performance": {
                    "roundness": "±0.02mm",
                },
                "stamping_process": "卷圆+焊接或无缝管",
                "die_key_points": [
                    "圆度公差±0.02mm",
                    "管壁需均匀无裂纹",
                ],
            },
            {
                "id": "copper_nose_terminal",
                "name": "大电流铜鼻子端子",
                "spec": "10~300mm²",
                "structure": "厚壁铜管+平板安装孔",
                "material": "T2紫铜",
                "thickness": "1.0~3.0mm",
                "performance": {
                    "rated_current": "30~500A",
                },
                "stamping_process": "厚料冲压+锻压",
                "die_key_points": [
                    "厚料冲裁需大吨位冲床",
                    "安装孔需精冲保证尺寸",
                ],
            },
            # ===== 新增：冷压端子补充类型（并线扣） =====
            {
                "id": "parallel_crimp_terminal",
                "name": "并线扣端子",
                "spec": "0.5~2.5mm²双线并接",
                "structure": "U型压线筒+并线槽，两根线并联压接",
                "material": "T2紫铜、H62黄铜",
                "thickness": "0.5~1.0mm",
                "performance": {
                    "wire_count": 2,
                    "wire_range": "0.5~2.5mm²",
                    "pullout_force": "≥50N",
                },
                "stamping_process": "8~12工位级进模",
                "national_code": "BXL系列",
                "process_route": "manual",
                "sub_group": "其他",
                "app_scene": ["电源分线", "多灯并接", "线束并联"],
                "die_key_points": [
                    "压线筒内壁需滚花",
                    "并线槽需保证两线均匀受力",
                    "压接后需做拉力测试",
                ],
                "common_defects": ["压接不紧", "并线受力不均"],
            },
        ],
    },
    {
        "id": "spring_contact",
        "name": "弹性接触类端子",
        "code": "SPC",
        "description": "依靠弹性变形提供接触压力的端子",
        "applications": ["开关", "温控器", "继电器", "电池座", "碳刷架"],
        "children": [
            {
                "id": "switch_contact",
                "name": "开关动/静接触端子",
                "spec": "接触压力0.5~3N",
                "structure": "动片弹片+静触点",
                "material": "C5191磷铜、SUS301不锈钢、C17200铍铜",
                "thickness": "0.15~0.3mm",
                "performance": {
                    "contact_force": "0.5~3N",
                    "fatigue_life": "≥100000次",
                    "contact_resistance": "≤10mΩ",
                },
                "die_key_points": [
                    "凸点成型需精确控制高度和R角",
                    "悬臂梁应力控制在屈服强度80%以内",
                    "疲劳寿命需做加速寿命测试",
                    "回弹补偿需精确计算",
                ],
            },
            {
                "id": "thermostat_terminal",
                "name": "温控器/热保护器专用端子",
                "spec": "工作温度-20℃~180℃",
                "structure": "双金属片+端子组合",
                "material": "C17200铍铜、SUS301不锈钢",
                "thickness": "0.15~0.3mm",
                "performance": {
                    "operating_temp": "-20℃~180℃",
                    "thermal_deformation": "≤0.05mm",
                    "contact_resistance": "≤5mΩ",
                },
                "die_key_points": [
                    "高温下热变形量需控制",
                    "材料需耐高温不软化",
                    "接触点在高温下需保持压力",
                ],
            },
            {
                "id": "relay_contact",
                "name": "继电器接触弹片端子",
                "spec": "载流1~30A",
                "structure": "动簧片+静触点",
                "material": "C5191磷铜、C17200铍铜",
                "thickness": "0.15~0.4mm",
                "performance": {
                    "rated_current": "1~30A",
                    "mechanical_life": "≥10000000次",
                    "electrical_life": "≥100000次",
                },
                "die_key_points": [
                    "簧片刚度需精确控制",
                    "触点焊接/铆接需可靠",
                    "疲劳寿命是关键指标",
                ],
            },
            {
                "id": "battery_contact",
                "name": "电池接触弹片端子",
                "spec": "正向力2~8N",
                "structure": "悬臂梁弹片+触点",
                "material": "C5191磷铜、SUS301不锈钢",
                "thickness": "0.2~0.4mm",
                "performance": {
                    "normal_force": "2~8N",
                    "contact_resistance": "≤30mΩ",
                    "insertion_life": "≥5000次",
                },
                "die_key_points": [
                    "弹片弹性需长期稳定",
                    "镀层耐磨性要求高",
                    "需做盐雾试验",
                ],
            },
            {
                "id": "carbon_brush_terminal",
                "name": "碳刷架导电端子",
                "spec": "夹持力1~5N",
                "structure": "弹簧夹持+导电片",
                "material": "C5191磷铜、H62黄铜",
                "thickness": "0.3~0.6mm",
                "performance": {
                    "clamping_force": "1~5N",
                    "wear_resistance": "≥2000h",
                },
                "die_key_points": [
                    "夹持力需稳定不衰减",
                    "耐磨性要求高",
                    "导电片需低电阻",
                ],
            },
        ],
    },
    {
        "id": "pcb_solder",
        "name": "PCB焊接类端子",
        "code": "PCB",
        "description": "用于PCB板焊接安装的端子",
        "applications": ["家电控制板", "电源板", "显示板", "传感器板"],
        "children": [
            {
                "id": "dip_solder_terminal",
                "name": "直插式焊接端子片",
                "spec": "引脚φ0.6~φ1.2mm",
                "structure": "插片+焊接引脚",
                "material": "H62黄铜、C5191磷铜",
                "thickness": "0.4~0.8mm",
                "performance": {
                    "perpendicularity": "≤0.05mm",
                    "coplanarity": "≤0.1mm",
                    "solderability": "≥95%润湿面积",
                },
                "die_key_points": [
                    "引脚垂直度需严格控制",
                    "共面度影响焊接质量",
                    "需做可焊性测试",
                ],
            },
            {
                "id": "smd_terminal",
                "name": "贴片式SMD端子",
                "spec": "共面度≤0.02mm",
                "structure": "平面焊接脚+SMT贴装",
                "material": "C5191磷铜、C7025铜镍硅",
                "thickness": "0.15~0.3mm",
                "performance": {
                    "coplanarity": "≤0.02mm",
                    "solderability": "≥95%",
                },
                "stamping_process": "薄料精密冲压，高速冲500~800次/分钟",
                "die_key_points": [
                    "共面度是SMD端子最关键指标",
                    "薄料冲压需极小间隙",
                    "需高速冲压保证产能",
                ],
            },
            {
                "id": "pin_header",
                "name": "PCB排针/排母端子",
                "spec": "2.54mm/2.0mm/1.27mm间距",
                "structure": "方形/圆形引脚阵列",
                "material": "H62黄铜、C5191磷铜",
                "thickness": "0.25~0.4mm",
                "performance": {
                    "pitch_tolerance": "±0.05mm",
                    "pin_straightness": "≤0.05mm",
                },
                "die_key_points": [
                    "引脚间距精度关键",
                    "多Pin同时冲压需保证一致性",
                ],
            },
            {
                "id": "transformer_pin",
                "name": "变压器/电感引脚端子",
                "spec": "引脚φ0.8~φ2.0mm",
                "structure": "扁平引脚+焊接面",
                "material": "T2紫铜、H62黄铜",
                "thickness": "0.5~1.0mm",
                "performance": {
                    "tensile_strength": "≥200MPa",
                    "solderability": "≥95%",
                },
                "die_key_points": [
                    "引脚强度和可焊性并重",
                    "需做拉力测试",
                ],
            },
            # ===== 新增：PCB控制板专用端子补充类型 =====
            {
                "id": "locked_socket_terminal",
                "name": "卧式带锁插座端子",
                "spec": "2.54/3.96mm间距，带卡扣",
                "structure": "卧式插座+卡扣锁紧，强电区专用",
                "material": "C5191磷铜、H62黄铜",
                "thickness": "0.3~0.5mm",
                "performance": {
                    "rated_current": "5~16A",
                    "retention_force": "≥50N",
                    "insertion_life": "≥500次",
                },
                "stamping_process": "12~16工位级进模",
                "national_code": "DJ441系列",
                "process_route": "solder",
                "sub_group": "板对线插接座",
                "app_scene": ["电源板输入输出", "强电区", "防松动场景"],
                "die_key_points": [
                    "卡扣成型需精确控制回弹",
                    "锁紧力需稳定可靠",
                    "插座共面度需严格控制",
                ],
                "common_defects": ["卡扣失效", "共面度超差"],
            },
            {
                "id": "ultrathin_header",
                "name": "超薄针座端子",
                "spec": "1.0~2.0mm间距，高度≤3mm",
                "structure": "超薄立式针座，低高度设计",
                "material": "C5191磷铜、C7025铜镍硅",
                "thickness": "0.15~0.3mm",
                "performance": {
                    "pin_height": "≤3mm",
                    "pitch_tolerance": "±0.05mm",
                    "coplanarity": "≤0.05mm",
                },
                "stamping_process": "薄料精密冲压，高速冲500~800次/分钟",
                "national_code": "DJ431系列",
                "process_route": "solder",
                "sub_group": "板对线插接座",
                "app_scene": ["LED灯板", "薄型控制板", "显示屏驱动板"],
                "die_key_points": [
                    "薄料冲压需极小间隙",
                    "针高一致性需整形工位",
                    "共面度要求严格",
                ],
                "common_defects": ["针高超差", "共面度超差"],
            },
            {
                "id": "barrier_terminal_block",
                "name": "栅栏式接线端子台",
                "spec": "螺丝压线，强电输入",
                "structure": "PCB焊接式，螺丝压线，强电电源输入",
                "material": "H62黄铜、T2紫铜",
                "thickness": "0.8~1.5mm",
                "performance": {
                    "rated_current": "16~30A",
                    "rated_voltage": "300/600V",
                    "wire_range": "0.5~6mm²",
                    "torque": "0.5~1.2N·m",
                },
                "stamping_process": "厚料冲压+攻丝",
                "national_code": "JXB系列",
                "process_route": "solder",
                "sub_group": "螺丝式端子台",
                "app_scene": ["电源板强电输入", "逆变器", "电机驱动板"],
                "die_key_points": [
                    "螺丝孔需精冲并攻丝",
                    "压线面需平整无毛刺",
                    "强电爬电距离需满足安规",
                ],
                "common_defects": ["螺丝滑丝", "爬电距离不足", "压线面毛刺"],
            },
            {
                "id": "spring_terminal_block",
                "name": "弹簧式接线端子台",
                "spec": "免螺丝，按压式快速接线",
                "structure": "弹簧夹持+按压释放，免螺丝快速接线",
                "material": "C5191磷铜、SUS301不锈钢",
                "thickness": "0.3~0.6mm",
                "performance": {
                    "rated_current": "10~20A",
                    "wire_range": "0.5~2.5mm²",
                    "push_force": "10~30N",
                    "retention_force": "≥30N",
                },
                "stamping_process": "16~20工位级进模",
                "national_code": "JHT系列",
                "process_route": "solder",
                "sub_group": "螺丝式端子台",
                "app_scene": ["提升装配效率场景", "自动化产线", "批量接线"],
                "die_key_points": [
                    "弹簧片成型需精确控制回弹",
                    "夹持力需长期稳定",
                    "按压释放需顺畅无卡滞",
                ],
                "common_defects": ["夹持力衰减", "按压卡滞"],
            },
            {
                "id": "pluggable_terminal_block",
                "name": "插拔式接线端子台",
                "spec": "公母分体，板与外部线路快速插拔",
                "structure": "PCB焊接母座+插针公端，分体可拆",
                "material": "C5191磷铜、H62黄铜",
                "thickness": "0.4~0.8mm",
                "performance": {
                    "rated_current": "10~20A",
                    "insertion_life": "≥200次",
                    "retention_force": "≥30N",
                },
                "stamping_process": "12~16工位级进模",
                "national_code": "JFK系列",
                "process_route": "solder",
                "sub_group": "螺丝式端子台",
                "app_scene": ["需频繁拆装场景", "维护便利设备", "模块化设计"],
                "die_key_points": [
                    "公母对插需精确导向",
                    "插拔力需控制在规格内",
                    "锁扣需可靠防脱落",
                ],
                "common_defects": ["插拔力超差", "锁扣失效"],
            },
            {
                "id": "pin_array_female",
                "name": "排母端子",
                "spec": "2.54mm间距，单排/双排",
                "structure": "方形插座阵列，与排针对插",
                "material": "C5191磷铜、H62黄铜",
                "thickness": "0.25~0.4mm",
                "performance": {
                    "pitch_tolerance": "±0.05mm",
                    "insertion_force": "0.3~1N/pin",
                    "retention_force": "≥0.5N/pin",
                },
                "stamping_process": "12~16工位级进模",
                "national_code": "DJ403系列",
                "process_route": "solder",
                "sub_group": "板对板连接",
                "app_scene": ["主控板与功能板连接", "模块化扩展", "板间堆叠"],
                "die_key_points": [
                    "弹爪成型需精确控制回弹",
                    "共面度需整形工位",
                    "Pin距精度关键",
                ],
                "common_defects": ["插拔力异常", "弹爪疲劳"],
            },
            {
                "id": "locked_bull_cow_terminal",
                "name": "带锁简牛端子",
                "spec": "2.0/2.54mm间距，带扣锁",
                "structure": "简牛+扣锁结构，板间连接更稳固",
                "material": "C5191磷铜、H62黄铜",
                "thickness": "0.3~0.5mm",
                "performance": {
                    "insertion_life": "≥500次",
                    "retention_force": "≥50N",
                    "vibration_resistance": "≥5G",
                },
                "stamping_process": "14~18工位级进模",
                "national_code": "DJ415系列",
                "process_route": "solder",
                "sub_group": "板对板连接",
                "app_scene": ["汽车电子", "震动场景", "工业控制"],
                "die_key_points": [
                    "扣锁结构需精确成型",
                    "扣锁根部需R角防应力",
                    "插拔力需匹配扣锁",
                ],
                "common_defects": ["扣锁失效", "扣锁根部裂纹"],
            },
        ],
    },
    {
        "id": "function_special",
        "name": "功能专用类端子",
        "code": "FNC",
        "description": "特定功能场景专用的端子",
        "applications": ["LED照明", "加热管", "保险丝座", "传感器", "电机"],
        "children": [
            {
                "id": "led_terminal",
                "name": "LED照明专用端子",
                "spec": "超薄尺寸，毛刺≤0.01mm",
                "structure": "超薄弹片+焊接脚",
                "material": "C5191磷铜、C7025铜镍硅",
                "thickness": "0.1~0.25mm",
                "performance": {
                    "burr": "≤0.01mm",
                    "stamping_speed": "500~800次/分钟",
                    "contact_resistance": "≤5mΩ",
                },
                "die_key_points": [
                    "超薄材料需极小冲裁间隙",
                    "毛刺控制要求极高",
                    "高速冲压需精密导向",
                ],
            },
            {
                "id": "heater_terminal",
                "name": "加热管接线端子",
                "spec": "耐温200℃以上",
                "structure": "大电流接线耳+耐高温绝缘",
                "material": "SUS301不锈钢、T2紫铜",
                "thickness": "0.8~1.5mm",
                "performance": {
                    "rated_current": "10~30A",
                    "max_temp": "200℃",
                },
                "die_key_points": [
                    "材料需耐高温不氧化",
                    "大电流需大接触面积",
                ],
            },
            {
                "id": "fuse_terminal",
                "name": "保险丝/保险管座端子",
                "spec": "夹持力1~5N",
                "structure": "弹性夹持+导电连接",
                "material": "C5191磷铜、SUS301不锈钢",
                "thickness": "0.3~0.5mm",
                "performance": {
                    "clamping_force": "1~5N",
                    "rated_current": "1~30A",
                },
                "die_key_points": [
                    "夹持力需稳定可靠",
                    "需过安规认证",
                    "保险管需方便更换",
                ],
            },
            {
                "id": "sensor_terminal",
                "name": "传感器信号端子",
                "spec": "低接触电阻",
                "structure": "精密接触弹片",
                "material": "C17200铍铜、C5191磷铜",
                "thickness": "0.15~0.3mm",
                "performance": {
                    "contact_resistance": "≤1mΩ",
                    "signal_stability": "波动≤0.1%",
                },
                "die_key_points": [
                    "接触电阻需极低且稳定",
                    "信号稳定性是关键",
                    "需防氧化和腐蚀",
                ],
            },
            {
                "id": "motor_terminal",
                "name": "电机绕组接线端子",
                "spec": "耐温150℃抗振",
                "structure": "接线耳+绝缘套",
                "material": "H62黄铜、T2紫铜",
                "thickness": "0.8~1.2mm",
                "performance": {
                    "rated_current": "5~30A",
                    "vibration_resistance": "≥10G",
                    "max_temp": 150,
                },
                "die_key_points": [
                    "需抗振动不松动",
                    "耐高温不氧化",
                    "接线可靠不脱落",
                ],
            },
            # ===== 新增：小家电专用功能端子补充类型 =====
            {
                "id": "switch_terminal",
                "name": "开关专用端子",
                "spec": "船型/微动/按键开关配套",
                "structure": "按开关类型配套插片/插簧",
                "material": "C5191磷铜、H62黄铜",
                "thickness": "0.4~0.8mm",
                "performance": {
                    "rated_current": "5~16A",
                    "insertion_life": "≥10000次",
                    "contact_resistance": "≤5mΩ",
                },
                "stamping_process": "10~14工位级进模",
                "national_code": "KGD系列",
                "process_route": "automatic",
                "sub_group": "开关配套",
                "sub_types": ["船型开关", "微动开关", "按键开关"],
                "app_scene": ["电源开关", "功能按键", "限位开关"],
                "die_key_points": [
                    "插片宽度匹配开关引脚",
                    "插拔力需匹配开关规格",
                    "镀层需耐磨抗插拔磨损",
                ],
                "common_defects": ["插拔磨损", "接触不良"],
            },
            {
                "id": "power_inlet_socket_terminal",
                "name": "电源输入插座端子",
                "spec": "品字尾/八字尾插座内部接线",
                "structure": "品字/八字尾插座内部接线端子",
                "material": "H62黄铜、T2紫铜",
                "thickness": "0.8~1.2mm",
                "performance": {
                    "rated_current": "10~16A",
                    "rated_voltage": "250V",
                    "insertion_life": "≥5000次",
                    "contact_resistance": "≤0.5mΩ",
                },
                "stamping_process": "10~14工位级进模",
                "national_code": "C13/C19系列",
                "process_route": "automatic",
                "sub_group": "电源接入",
                "sub_types": ["品字尾", "八字尾"],
                "app_scene": ["整机电源接入", "电饭煲", "电水壶", "电磁炉"],
                "die_key_points": [
                    "插套弹爪需精确控制回弹",
                    "插拔力需满足安规要求",
                    "爬电距离需满足GB4706.1",
                ],
                "common_defects": ["插拔力异常", "弹爪疲劳", "爬电距离不足"],
            },
            {
                "id": "safety_ground_terminal",
                "name": "安规接地端子片",
                "spec": "接地电阻≤0.1Ω，GB4706.1合规",
                "structure": "多触点接地端子片，整机接地专用",
                "material": "H62黄铜、T2紫铜",
                "thickness": "0.8~1.2mm",
                "performance": {
                    "ground_resistance": "≤0.1Ω",
                    "pullout_force": "≥50N",
                    "mechanical_strength": "≥100N拉力",
                    "standard": "GB4706.1",
                },
                "stamping_process": "8~12工位级进模",
                "national_code": "GAD系列",
                "process_route": "automatic",
                "sub_group": "安规接地",
                "app_scene": ["整机接地", "安规认证产品", "金属壳体家电"],
                "die_key_points": [
                    "接地接触面积需≥20mm²",
                    "螺栓孔需倒角去毛刺",
                    "需做盐雾试验验证耐腐蚀",
                    "满足GB4706.1接地连续性要求",
                ],
                "common_defects": ["接地电阻超差", "盐雾试验不合格"],
            },
        ],
    },
    {
        "id": "structure_conductive",
        "name": "结构固定兼导电类端子",
        "code": "STC",
        "description": "兼具结构固定和导电功能的端子",
        "applications": ["家电壳体", "接地系统", "结构连接"],
        "children": [
            {
                "id": "snap_fit_terminal",
                "name": "卡扣式固定端子",
                "spec": "扣合力5~20N",
                "structure": "卡扣+导电接触面",
                "material": "SUS301不锈钢、C5191磷铜",
                "thickness": "0.3~0.6mm",
                "performance": {
                    "snap_force": "5~20N",
                    "insertion_life": "≥500次",
                },
                "die_key_points": [
                    "卡扣回弹需精确控制",
                    "扣合力需在规格范围内",
                    "多次插拔不能塑性变形",
                ],
            },
            {
                "id": "rivet_terminal",
                "name": "铆接式导电端子",
                "spec": "铆接强度≥100N",
                "structure": "铆接柱+导电片",
                "material": "H62黄铜、T2紫铜",
                "thickness": "0.5~1.0mm",
                "performance": {
                    "rivet_strength": "≥100N",
                    "pullout_force": "≥50N",
                },
                "die_key_points": [
                    "铆接柱尺寸需精确",
                    "铆接后需无裂纹",
                    "拉脱力需满足要求",
                ],
            },
            {
                "id": "ground_washer",
                "name": "接地垫片/接地爪端子",
                "spec": "多触点接地",
                "structure": "多爪接地垫片",
                "material": "SUS301不锈钢、H62黄铜",
                "thickness": "0.3~0.5mm",
                "performance": {
                    "ground_resistance": "≤0.05Ω",
                    "contact_points": "≥3点",
                },
                "die_key_points": [
                    "多触点需均匀接触",
                    "接地电阻需极低",
                    "弹爪需长期保持弹性",
                ],
            },
        ],
    },
    # ===== 新增大类：线束对插连接器端子（按用户清单第四类独立成类） =====
    {
        "id": "harness_connector",
        "name": "线束对插连接器端子",
        "code": "HNS",
        "description": "内部整组线束对接的端子，带塑胶胶壳配套",
        "applications": ["内部线束中转", "电机线束", "显示面板线束", "潮湿环境家电"],
        "children": [
            {
                "id": "wire_to_board_pair",
                "name": "线对板配套端子",
                "spec": "2.0/2.54/3.96mm间距",
                "structure": "压接在线束上，与PCB针座配对使用",
                "material": "C5191磷铜、H62黄铜",
                "thickness": "0.3~0.5mm",
                "performance": {
                    "pitch_tolerance": "±0.05mm",
                    "retention_force": "≥30N",
                    "insertion_life": "≥500次",
                },
                "stamping_process": "14~18工位级进模",
                "national_code": "DJ412系列",
                "process_route": "inline",
                "sub_group": "线对板",
                "sub_types": ["2.0mm间距", "2.54mm间距", "3.96mm间距"],
                "app_scene": ["线束与PCB对接", "内部线束组装"],
                "die_key_points": [
                    "压接筒与端子主体同心度需保证",
                    "插入胶壳需有锁扣声",
                    "拔出力需满足规格",
                ],
                "common_defects": ["压接不良", "锁扣失效"],
            },
            {
                "id": "in_line_pair",
                "name": "空中对接端子",
                "spec": "公母对插，无需焊板",
                "structure": "两束线直接对插，无需焊板，内部线束中转",
                "material": "C5191磷铜、H62黄铜",
                "thickness": "0.3~0.5mm",
                "performance": {
                    "rated_current": "5~16A",
                    "insertion_life": "≥200次",
                    "retention_force": "≥30N",
                },
                "stamping_process": "12~16工位级进模",
                "national_code": "DJF系列",
                "process_route": "inline",
                "sub_group": "线对线",
                "app_scene": ["内部线束中转", "线束维修更换"],
                "die_key_points": [
                    "公母对插需精确导向",
                    "锁扣需可靠防脱落",
                    "插拔力需控制在规格内",
                ],
                "common_defects": ["插拔力超差", "锁扣失效"],
            },
            {
                "id": "multi_core_housing",
                "name": "多芯护套端子",
                "spec": "2~12芯，带塑胶胶壳",
                "structure": "多根线同时对接，带塑胶胶壳",
                "material": "C5191磷铜、H62黄铜",
                "thickness": "0.3~0.5mm",
                "performance": {
                    "core_count": "2~12芯",
                    "pitch_tolerance": "±0.05mm",
                    "insertion_life": "≥200次",
                },
                "stamping_process": "14~18工位级进模",
                "national_code": "DJH系列",
                "process_route": "inline",
                "sub_group": "多芯护套",
                "app_scene": ["电机线束", "显示面板线束", "多信号传输"],
                "die_key_points": [
                    "多Pin同时冲压需保证一致性",
                    "胶壳定位需精确",
                    "盲插结构需做防呆设计",
                ],
                "common_defects": ["Pin距超差", "盲插困难"],
            },
            {
                "id": "waterproof_connector",
                "name": "防水连接器端子",
                "spec": "IP67防护，带防水密封圈",
                "structure": "端子+防水密封圈+胶壳，潮湿环境专用",
                "material": "C5191磷铜、SUS301不锈钢",
                "thickness": "0.3~0.5mm",
                "performance": {
                    "ip_rating": "IP67",
                    "rated_current": "5~16A",
                    "insertion_life": "≥100次",
                    "water_pressure": "1m水深30分钟",
                },
                "stamping_process": "14~18工位级进模",
                "national_code": "DJS-W系列",
                "process_route": "inline",
                "sub_group": "防水连接",
                "app_scene": ["加湿器", "电饭煲", "净水器", "洗碗机", "潮湿环境家电"],
                "die_key_points": [
                    "密封圈槽需精确成型",
                    "端子镀层需耐腐蚀",
                    "防水测试需做IP67验证",
                ],
                "common_defects": ["密封圈槽超差", "防水失效", "镀层腐蚀"],
            },
        ],
    },
]


# ==============================================================================
# 二、端子专用材料库
# ==============================================================================

TERMINAL_MATERIAL_LIBRARY = {
    # --- 铜合金（导电优先）---
    "H62": {
        "name": "H62黄铜",
        "density": 8.50,
        "shear_strength": 260,
        "elastic_modulus": 105000,
        "yield_strength": 150,
        "tensile_strength": 370,
        "k_factor": 0.35,
        "springback_coefficient": 0.90,
        "hardness": "HV130~160",
        "conductivity": 26,
        "elongation": 35,
        "category": "铜合金",
        "price_per_kg": 55,
        "applications": ["电源插片", "八字尾插片", "接线耳", "普通导电端子"],
        "feature": "导电性好，成本低，适合一般导电用途",
    },
    "H65": {
        "name": "H65黄铜",
        "density": 8.50,
        "shear_strength": 280,
        "elastic_modulus": 105000,
        "yield_strength": 180,
        "tensile_strength": 400,
        "k_factor": 0.35,
        "springback_coefficient": 0.92,
        "hardness": "HV140~180",
        "conductivity": 28,
        "elongation": 30,
        "category": "铜合金",
        "price_per_kg": 58,
        "applications": ["电源插片", "快速连接端子公端", "接线耳"],
        "feature": "导电性略优于H62，强度适中",
    },
    "T2": {
        "name": "T2紫铜",
        "density": 8.94,
        "shear_strength": 200,
        "elastic_modulus": 115000,
        "yield_strength": 120,
        "tensile_strength": 250,
        "k_factor": 0.38,
        "springback_coefficient": 0.70,
        "hardness": "HV80~100",
        "conductivity": 98,
        "elongation": 40,
        "category": "铜合金",
        "price_per_kg": 68,
        "applications": ["大电流端子", "接地端子", "铜鼻子", "冷压端子"],
        "feature": "导电率最高，适合大电流场景，但强度低",
    },
    "C5191": {
        "name": "C5191磷青铜",
        "density": 8.80,
        "shear_strength": 380,
        "elastic_modulus": 110000,
        "yield_strength": 450,
        "tensile_strength": 620,
        "k_factor": 0.36,
        "springback_coefficient": 1.00,
        "hardness": "HV180~220",
        "conductivity": 18,
        "elongation": 8,
        "category": "铜合金",
        "price_per_kg": 85,
        "applications": ["FASTON母端弹片", "开关弹片", "继电器弹片", "电池弹片"],
        "feature": "弹性优良，疲劳寿命长，最常用的端子弹性材料",
    },
    "C5210": {
        "name": "C5210磷青铜",
        "density": 8.80,
        "shear_strength": 400,
        "elastic_modulus": 110000,
        "yield_strength": 500,
        "tensile_strength": 680,
        "k_factor": 0.36,
        "springback_coefficient": 1.05,
        "hardness": "HV200~240",
        "conductivity": 16,
        "elongation": 5,
        "category": "铜合金",
        "price_per_kg": 90,
        "applications": ["高应力弹片", "IDC端子", "精密开关端子"],
        "feature": "强度高于C5191，适合高应力场景",
    },
    "C17200": {
        "name": "C17200铍铜",
        "density": 8.25,
        "shear_strength": 550,
        "elastic_modulus": 128000,
        "yield_strength": 1100,
        "tensile_strength": 1250,
        "k_factor": 0.38,
        "springback_coefficient": 1.20,
        "hardness": "HRC38~42",
        "conductivity": 22,
        "elongation": 4,
        "category": "铜合金",
        "price_per_kg": 280,
        "applications": ["高频连接器", "航空航天端子", "传感器端子", "温控器端子"],
        "feature": "超高强度，弹性极佳，疲劳寿命长，但价格昂贵",
    },
    "C7025": {
        "name": "C7025铜镍硅",
        "density": 8.85,
        "shear_strength": 520,
        "elastic_modulus": 120000,
        "yield_strength": 600,
        "tensile_strength": 750,
        "k_factor": 0.37,
        "springback_coefficient": 1.15,
        "hardness": "HV200~250",
        "conductivity": 35,
        "elongation": 6,
        "category": "铜合金",
        "price_per_kg": 120,
        "applications": ["SMD端子", "LED端子", "高性能连接器"],
        "feature": "导电率较高且强度好，适合高性能场景",
    },
    # --- 不锈钢（弹性优先）---
    "SUS301": {
        "name": "SUS301不锈钢",
        "density": 7.93,
        "shear_strength": 530,
        "elastic_modulus": 193000,
        "yield_strength": 500,
        "tensile_strength": 800,
        "k_factor": 0.40,
        "springback_coefficient": 1.30,
        "hardness": "HV300~400",
        "conductivity": 2,
        "elongation": 10,
        "category": "不锈钢",
        "price_per_kg": 45,
        "applications": ["开关弹片", "卡扣端子", "接地爪", "保险丝夹"],
        "feature": "弹性好，耐疲劳，成本低，但导电性差",
    },
    "SUS304": {
        "name": "SUS304不锈钢",
        "density": 7.93,
        "shear_strength": 520,
        "elastic_modulus": 193000,
        "yield_strength": 350,
        "tensile_strength": 650,
        "k_factor": 0.40,
        "springback_coefficient": 1.25,
        "hardness": "HV200~250",
        "conductivity": 2,
        "elongation": 40,
        "category": "不锈钢",
        "price_per_kg": 40,
        "applications": ["结构件", "卡扣", "耐腐蚀场景"],
        "feature": "耐腐蚀性好，但弹性不如SUS301",
    },
    # --- 镀锡钢带（低成本）---
    "SPTE": {
        "name": "SPTE镀锡钢带",
        "density": 7.85,
        "shear_strength": 320,
        "elastic_modulus": 206000,
        "yield_strength": 250,
        "tensile_strength": 380,
        "k_factor": 0.35,
        "springback_coefficient": 0.85,
        "hardness": "HV120~160",
        "conductivity": 8,
        "elongation": 25,
        "category": "镀锡钢带",
        "price_per_kg": 20,
        "applications": ["低成本电源插片", "接地片", "一般结构件"],
        "feature": "成本最低，适合大批量低成本场景，但导电性一般",
    },
    # ===== 新增：扩展铜合金与钢带（覆盖前端 SMART_SCENES 已引用 + 行业常用） =====
    "C2680": {
        "name": "C2680黄铜",
        "density": 8.50,
        "shear_strength": 270,
        "elastic_modulus": 105000,
        "yield_strength": 160,
        "tensile_strength": 390,
        "k_factor": 0.35,
        "springback_coefficient": 0.91,
        "hardness": "HV135~175",
        "conductivity": 27,
        "elongation": 32,
        "category": "铜合金",
        "price_per_kg": 56,
        "applications": ["冷压端子", "PCB焊接端子", "弹片接触端子", "一般连接器"],
        "feature": "前端场景模板常用，导电性与强度均衡，性价比优良",
    },
    "C26000": {
        "name": "C26000黄铜",
        "density": 8.50,
        "shear_strength": 290,
        "elastic_modulus": 105000,
        "yield_strength": 170,
        "tensile_strength": 410,
        "k_factor": 0.35,
        "springback_coefficient": 0.93,
        "hardness": "HV145~185",
        "conductivity": 28,
        "elongation": 28,
        "category": "铜合金",
        "price_per_kg": 57,
        "applications": ["汽车电源端子", "厚料插片", "接线耳"],
        "feature": "强度高于C2680，适合高要求导电结构件",
    },
    "C77000": {
        "name": "C77000锌白铜",
        "density": 8.70,
        "shear_strength": 450,
        "elastic_modulus": 125000,
        "yield_strength": 550,
        "tensile_strength": 700,
        "k_factor": 0.37,
        "springback_coefficient": 1.10,
        "hardness": "HV190~230",
        "conductivity": 5.5,
        "elongation": 6,
        "category": "铜合金",
        "price_per_kg": 110,
        "applications": ["高应力弹片", "精密开关端子", "屏蔽罩接触片"],
        "feature": "锌白铜高强度弹性优，适合精密弹片，导电性较低",
    },
    "QSn6.5-0.1": {
        "name": "QSn6.5-0.1锡磷青铜",
        "density": 8.80,
        "shear_strength": 390,
        "elastic_modulus": 110000,
        "yield_strength": 470,
        "tensile_strength": 650,
        "k_factor": 0.36,
        "springback_coefficient": 1.02,
        "hardness": "HV185~225",
        "conductivity": 17,
        "elongation": 7,
        "category": "铜合金",
        "price_per_kg": 88,
        "applications": ["国标端子弹片", "高可靠性连接器", "精密开关"],
        "feature": "国标牌号磷铜，性能等同C5191，国内采购便利",
    },
    "BZn18-26": {
        "name": "BZn18-26锌白铜",
        "density": 8.70,
        "shear_strength": 470,
        "elastic_modulus": 125000,
        "yield_strength": 580,
        "tensile_strength": 720,
        "k_factor": 0.37,
        "springback_coefficient": 1.12,
        "hardness": "HV195~235",
        "conductivity": 5.5,
        "elongation": 5,
        "category": "铜合金",
        "price_per_kg": 115,
        "applications": ["高应力弹片", "精密仪器端子", "屏蔽接触片"],
        "feature": "国标锌白铜，高强度弹性优，等同C77000",
    },
    "SPCD": {
        "name": "SPCD冷轧钢",
        "density": 7.85,
        "shear_strength": 300,
        "elastic_modulus": 206000,
        "yield_strength": 230,
        "tensile_strength": 360,
        "k_factor": 0.35,
        "springback_coefficient": 0.82,
        "hardness": "HV110~150",
        "conductivity": 7,
        "elongation": 28,
        "category": "钢带",
        "price_per_kg": 8,
        "applications": ["端子支架", "结构件", "家电内部固定片"],
        "feature": "SPCD冷轧钢，冲压性好，成本低，适合端子支架与结构件",
    },
    "SPTE_Ni": {
        "name": "镀镍钢带",
        "density": 7.85,
        "shear_strength": 330,
        "elastic_modulus": 206000,
        "yield_strength": 260,
        "tensile_strength": 400,
        "k_factor": 0.35,
        "springback_coefficient": 0.88,
        "hardness": "HV130~170",
        "conductivity": 8,
        "elongation": 22,
        "category": "镀镍钢带",
        "price_per_kg": 28,
        "applications": ["耐高温端子", "发热盘端子", "温控器高温区端子"],
        "feature": "镀镍层耐高温抗腐蚀，适合高温环境端子",
    },
    "C18150": {
        "name": "C18150铬锆铜",
        "density": 8.90,
        "shear_strength": 350,
        "elastic_modulus": 128000,
        "yield_strength": 350,
        "tensile_strength": 480,
        "k_factor": 0.37,
        "springback_coefficient": 0.80,
        "hardness": "HV150~190",
        "conductivity": 75,
        "elongation": 18,
        "category": "铜合金",
        "price_per_kg": 95,
        "applications": ["大电流端子", "电机接线端子", "高导电高强度场景"],
        "feature": "铬锆铜高强度高导电，适合大电流兼高强度的电机/电源端子",
    },
}


# ==============================================================================
# 三、电镀工艺库
# ==============================================================================

ELECTROPLATING_PROCESSES = {
    "Sn_bright": {
        "name": "滚镀亮锡",
        "material": "纯锡Sn",
        "typical_thickness": "3~8μm",
        "contact_resistance": "≤1mΩ",
        "temperature_range": "-40℃~150℃",
        "corrosion_resistance": "良好",
        "solderability": "优良",
        "cost_per_sqm_um": 0.8,
        "applications": ["FASTON端子", "电源插片", "冷压端子", "一般连接器"],
        "standard": "GB/T 24533",
    },
    "SnCu": {
        "name": "锡铜合金电镀",
        "material": "SnCu合金",
        "typical_thickness": "2~5μm",
        "contact_resistance": "≤1.5mΩ",
        "temperature_range": "-40℃~180℃",
        "corrosion_resistance": "优良",
        "solderability": "优良",
        "cost_per_sqm_um": 1.0,
        "applications": ["温控器端子", "高温场景端子", "高可靠性连接器"],
        "standard": "GB/T 24533",
    },
    "Au_flash": {
        "name": "闪镀金",
        "material": "Au",
        "typical_thickness": "0.05~0.3μm",
        "contact_resistance": "≤0.1mΩ",
        "temperature_range": "-65℃~200℃",
        "corrosion_resistance": "极好",
        "solderability": "极好",
        "cost_per_sqm_um": 80,
        "applications": ["传感器端子", "高频连接器", "精密信号端子"],
        "standard": "MIL-G-45204",
    },
    "Ag": {
        "name": "镀银",
        "material": "Ag",
        "typical_thickness": "1~3μm",
        "contact_resistance": "≤0.2mΩ",
        "temperature_range": "-65℃~200℃",
        "corrosion_resistance": "一般（易硫化）",
        "solderability": "极好",
        "cost_per_sqm_um": 15,
        "applications": ["大电流端子", "继电器触点", "开关触点"],
        "standard": "GB/T 12307",
    },
    "Ni_barrier": {
        "name": "镀镍（底层）",
        "material": "Ni",
        "typical_thickness": "1~3μm",
        "contact_resistance": "≤5mΩ",
        "temperature_range": "-65℃~300℃",
        "corrosion_resistance": "良好",
        "solderability": "一般",
        "cost_per_sqm_um": 0.5,
        "applications": ["镀金底层", "耐高温场景", "防扩散层"],
        "standard": "GB/T 9798",
    },
    "NiPd": {
        "name": "镍钯金电镀",
        "material": "Ni/Pd/Au",
        "typical_thickness": "Ni2~5μm/Pd0.1~0.5μm/Au0.05μm",
        "contact_resistance": "≤0.5mΩ",
        "temperature_range": "-65℃~200℃",
        "corrosion_resistance": "极好",
        "solderability": "优良",
        "cost_per_sqm_um": 35,
        "applications": ["SMD端子", "LED端子", "高可靠性连接器"],
        "standard": "IPC-4552",
    },
}


# ==============================================================================
# 四、端子缺陷知识库（冲裁/成型/电镀/量产四大类）
# ==============================================================================

TERMINAL_DEFECT_KNOWLEDGE = {
    # --- 冲裁类缺陷 ---
    "burr_excessive": {
        "name": "冲裁毛刺过大",
        "category": "冲裁",
        "phenomenon": "零件边缘毛刺超过0.01mm，手感明显",
        "causes": {
            "模具": ["冲裁间隙过大或过小", "刃口磨损或崩刃", "凸凹模对中不良"],
            "工艺": ["冲裁间隙选择不当", "压料力不足"],
            "材料": ["材料硬度偏高", "材料厚度公差大"],
            "图纸": ["刃口角度设计不合理"],
        },
        "die_solution": [
            "检查并调整冲裁间隙至双边5%~7%料厚",
            "研磨或更换磨损刃口",
            "调整凸凹模对中度",
            "增加压料力",
        ],
        "process_solution": [
            "优化冲裁间隙参数",
            "增加去毛刺工序",
            "控制来料厚度公差",
        ],
        "drawing_solution": [
            "检查刃口角度设计",
            "增加刃口倒角标注",
        ],
    },
    "burr_direction": {
        "name": "毛刺方向异常",
        "category": "冲裁",
        "phenomenon": "毛刺方向与设计要求不一致，影响装配",
        "causes": {
            "模具": ["凸凹模装反", "冲裁方向设计错误"],
            "工艺": [],
            "材料": [],
            "图纸": ["图纸未标注毛刺方向要求"],
        },
        "die_solution": [
            "确认凸凹模安装方向",
            "调整冲裁方向",
        ],
        "process_solution": ["增加毛刺方向检查工序"],
        "drawing_solution": ["图纸明确标注毛刺方向"],
    },
    "punch_wear": {
        "name": "凸模磨损过快",
        "category": "冲裁",
        "phenomenon": "凸模刃口快速磨损，寿命低于预期50%",
        "causes": {
            "模具": ["凸模材质不当", "凸模硬度不足", "润滑不良"],
            "工艺": ["冲裁速度过高", "冲裁间隙过小"],
            "材料": ["被加工材料硬度过高", "材料表面有硬质颗粒"],
            "图纸": ["凸模结构设计不合理，应力集中"],
        },
        "die_solution": [
            "更换为SKH51或ASP60高速钢",
            "提高凸模硬度至HRC60~62",
            "增加润滑系统",
            "涂覆TiN/TiAlN涂层",
        ],
        "process_solution": [
            "适当降低冲裁速度",
            "调整冲裁间隙",
            "增加来料清洁工序",
        ],
        "drawing_solution": ["优化凸模结构减少应力集中"],
    },
    "die_wear": {
        "name": "凹模磨损",
        "category": "冲裁",
        "phenomenon": "凹模刃口磨损，零件尺寸超差",
        "causes": {
            "模具": ["凹模材质不当", "凹模硬度不足", "冲裁间隙过小"],
            "工艺": ["冲裁速度过高"],
            "材料": ["被加工材料硬度过高"],
            "图纸": ["凹模刃口设计不合理"],
        },
        "die_solution": [
            "更换为SKD11或DC53材质",
            "提高凹模硬度至HRC60~62",
            "调整冲裁间隙",
        ],
        "process_solution": ["适当降低冲裁速度"],
        "drawing_solution": ["优化凹模刃口结构"],
    },
    # --- 成型类缺陷 ---
    "springback_excessive": {
        "name": "回弹过大",
        "category": "成型",
        "phenomenon": "折弯/成型后角度回弹超出公差范围",
        "causes": {
            "模具": ["回弹补偿不足", "成型镶件R角过大", "整形工位不够"],
            "工艺": ["成型速度过快", "成型力不足"],
            "材料": ["材料弹性模量高", "材料屈服强度高"],
            "图纸": ["折弯R角设计过大", "未标注回弹补偿量"],
        },
        "die_solution": [
            "增加回弹补偿量：黄铜1~2°，磷铜2~4°，不锈钢3~6°",
            "减小成型镶件R角",
            "增加整形工位",
            "使用负间隙成型",
        ],
        "process_solution": [
            "降低成型速度",
            "增加保压时间",
            "考虑热成型工艺",
        ],
        "drawing_solution": [
            "设计时预留回弹补偿量",
            "标注回弹补偿要求",
        ],
    },
    "crack": {
        "name": "折弯处裂纹",
        "category": "成型",
        "phenomenon": "折弯R角处出现裂纹或断裂",
        "causes": {
            "模具": ["折弯R角过小", "成型间隙过小", "成型方向与轧制方向平行"],
            "工艺": ["成型速度过快"],
            "材料": ["材料延伸率不足", "材料硬度偏高"],
            "图纸": ["折弯R角设计小于最小弯曲半径"],
        },
        "die_solution": [
            "增大折弯R角，R≥1.5t（硬态材料）",
            "调整成型间隙",
            "改变成型方向与轧制方向垂直",
        ],
        "process_solution": [
            "降低成型速度",
            "使用退火态材料",
            "考虑热成型",
        ],
        "drawing_solution": [
            "检查最小弯曲半径设计",
            "标注折弯方向与轧制方向关系",
        ],
    },
    "planarity_ng": {
        "name": "平面度超差",
        "category": "成型",
        "phenomenon": "端子平面度超过0.03mm要求",
        "causes": {
            "模具": ["整形工位不足", "压料力不够", "模板不平"],
            "工艺": ["冲裁应力释放不均", "成型顺序不当"],
            "材料": ["材料内应力大", "材料厚度不均"],
            "图纸": ["未标注平面度要求"],
        },
        "die_solution": [
            "增加整形工位",
            "提高压料力",
            "检查并修正模板平面度",
            "使用浮动压料板",
        ],
        "process_solution": [
            "优化成型工序顺序",
            "增加去应力退火",
            "控制来料内应力",
        ],
        "drawing_solution": ["明确标注平面度要求"],
    },
    "curl_roundness_ng": {
        "name": "卷圆圆度超差",
        "category": "成型",
        "phenomenon": "卷圆成型后圆度超过±0.02mm",
        "causes": {
            "模具": ["卷圆成型步数不够", "卷圆芯棒磨损", "成型间隙不均"],
            "工艺": ["卷圆速度过快", "润滑不足"],
            "材料": ["材料厚度不均", "材料硬度不均"],
            "图纸": ["卷圆展开尺寸计算错误"],
        },
        "die_solution": [
            "增加卷圆成型步数至4~6步",
            "更换卷圆芯棒",
            "调整成型间隙均匀",
        ],
        "process_solution": [
            "降低卷圆速度",
            "增加润滑",
            "增加整形工位",
        ],
        "drawing_solution": ["重新计算卷圆展开尺寸"],
    },
    "barb_ng": {
        "name": "倒刺成型不良",
        "category": "成型",
        "phenomenon": "倒刺拉脱力不足，护套配合不良",
        "causes": {
            "模具": ["倒刺成型刃口磨损", "倒刺深度不足", "倒刺角度偏差"],
            "工艺": ["成型力不足"],
            "材料": ["材料硬度偏低"],
            "图纸": ["倒刺尺寸设计不合理"],
        },
        "die_solution": [
            "研磨或更换倒刺成型镶件",
            "调整倒刺深度",
            "调整倒刺角度至30~35°",
        ],
        "process_solution": ["增加倒刺成型力"],
        "drawing_solution": ["优化倒刺尺寸设计"],
    },
    # --- 电镀类缺陷 ---
    "plating_thickness_ng": {
        "name": "电镀厚度不均",
        "category": "电镀",
        "phenomenon": "镀层厚度局部过厚或过薄",
        "causes": {
            "模具": [],
            "工艺": ["滚镀电流密度不均", "镀液浓度不均", "镀液温度波动"],
            "材料": ["来料表面清洁度差"],
            "图纸": ["未标注镀层厚度公差"],
        },
        "die_solution": [],
        "process_solution": [
            "调整电镀电流密度",
            "控制镀液浓度和温度",
            "增加来料清洗工序",
            "使用挂镀替代滚镀（精密件）",
        ],
        "drawing_solution": ["明确标注镀层厚度和公差"],
    },
    "plating_peeling": {
        "name": "镀层剥落",
        "category": "电镀",
        "phenomenon": "镀层在使用中剥落或起皮",
        "causes": {
            "模具": [],
            "工艺": ["前处理不充分", "镀层结合力差", "镀层内应力大"],
            "材料": ["来料表面有油污或氧化层"],
            "图纸": ["未指定镀前处理工艺"],
        },
        "die_solution": [],
        "process_solution": [
            "加强前处理（除油、酸洗）",
            "优化电镀工艺参数",
            "增加镀后烘烤去氢",
            "增加镀层结合力测试",
        ],
        "drawing_solution": ["指定镀前处理工艺要求"],
    },
    # --- 量产类缺陷 ---
    "dimension_drift": {
        "name": "尺寸漂移",
        "category": "量产",
        "phenomenon": "批量生产中尺寸逐渐偏离目标值",
        "causes": {
            "模具": ["模具热膨胀", "模具磨损", "模具松动"],
            "工艺": ["冲床温度变化", "润滑条件变化"],
            "材料": ["来料批次间差异", "材料厚度波动"],
            "图纸": ["公差设计过紧"],
        },
        "die_solution": [
            "检查模具紧固件",
            "增加模具冷却系统",
            "定期更换易损件",
        ],
        "process_solution": [
            "增加过程SPC管控",
            "控制车间温度",
            "来料检验加严",
        ],
        "drawing_solution": ["评估公差设计合理性"],
    },
    "tooling_break": {
        "name": "模具零件断裂",
        "category": "量产",
        "phenomenon": "细小冲头、成型镶件断裂",
        "causes": {
            "模具": ["应力集中", "材质不当", "热处理不当"],
            "工艺": ["冲裁力过大", "冲裁间隙过小"],
            "材料": ["被加工材料硬度过高"],
            "图纸": ["细小零件结构设计不合理"],
        },
        "die_solution": [
            "优化结构减少应力集中",
            "更换为韧性更好的材质",
            "优化热处理工艺",
            "增加导向保护",
        ],
        "process_solution": [
            "降低冲裁速度",
            "调整冲裁间隙",
            "增加卸料力",
        ],
        "drawing_solution": ["优化细小零件结构设计"],
    },
    # ===== 新增：端子专用缺陷（覆盖 SMD/多Pin/防水/带锁/高温等新场景） =====
    "coplanarity_ng": {
        "name": "共面度超差",
        "category": "成型",
        "phenomenon": "SMD端子或多Pin端子引脚共面度超出规格（>0.1mm）",
        "causes": {
            "模具": ["整形工位精度不足", "成型镶件磨损", "卸料板变形"],
            "工艺": ["冲床速度过快", "卸料力不足"],
            "材料": ["材料内应力大", "材料厚度不均"],
            "图纸": ["公差设计过紧", "整形结构设计不合理"],
        },
        "die_solution": [
            "增加整形工位次数",
            "更换整形镶件",
            "加强卸料板刚性",
        ],
        "process_solution": [
            "降低冲床速度",
            "增加卸料力",
            "材料校平后冲压",
        ],
        "drawing_solution": ["评估共面度公差合理性", "优化整形结构"],
    },
    "insertion_force_ng": {
        "name": "插拔力异常",
        "category": "成型",
        "phenomenon": "FASTON端子插拔力超出规格（>50N或<10N）",
        "causes": {
            "模具": ["弹爪成型角度偏差", "弹爪根部R角不符", "镶件磨损"],
            "工艺": ["回弹补偿不足", "整形压力不足"],
            "材料": ["材料硬度偏差", "材料回弹大"],
            "图纸": ["弹爪结构设计不合理", "公差分配不当"],
        },
        "die_solution": [
            "调整弹爪成型角度",
            "修整弹爪根部R角",
            "更换磨损镶件",
        ],
        "process_solution": [
            "增加回弹补偿",
            "增加整形压力",
            "控制材料硬度",
        ],
        "drawing_solution": ["优化弹爪结构", "重新分配公差"],
    },
    "contact_resistance_drift": {
        "name": "接触电阻漂移",
        "category": "电镀",
        "phenomenon": "端子接触电阻在使用中逐渐升高（>5mΩ）",
        "causes": {
            "模具": ["接触面粗糙度大", "接触面有压痕"],
            "工艺": ["镀层厚度不足", "镀层不均匀"],
            "材料": ["基材纯度不足", "材料氧化"],
            "图纸": ["接触面设计不合理"],
        },
        "die_solution": [
            "抛光接触面镶件",
            "优化接触面形状",
        ],
        "process_solution": [
            "增加镀层厚度",
            "改善镀层均匀性",
            "增加镀后处理",
        ],
        "drawing_solution": ["优化接触面设计", "增加接触面积"],
    },
    "waterproof_fail": {
        "name": "防水失效",
        "category": "量产",
        "phenomenon": "防水连接器IP67测试漏水",
        "causes": {
            "模具": ["密封圈槽尺寸超差", "密封圈槽表面粗糙"],
            "工艺": ["装配压力不足", "密封圈错位"],
            "材料": ["密封圈材质老化", "密封圈尺寸不符"],
            "图纸": ["密封结构设计不合理"],
        },
        "die_solution": [
            "修整密封圈槽尺寸",
            "抛光密封圈槽表面",
        ],
        "process_solution": [
            "增加装配压力",
            "校准密封圈位置",
            "更换密封圈材质",
        ],
        "drawing_solution": ["优化密封结构设计", "重新评估密封圈尺寸"],
    },
    "pin_bend": {
        "name": "引脚弯曲",
        "category": "量产",
        "phenomenon": "PCB排针/排母引脚在装配或运输中弯曲",
        "causes": {
            "模具": ["引脚直线度不足", "引脚根部强度不足"],
            "工艺": ["包装保护不足", "运输冲击"],
            "材料": ["材料硬度不足", "材料强度低"],
            "图纸": ["引脚结构设计不合理"],
        },
        "die_solution": [
            "增加引脚整形工位",
            "加强引脚根部强度",
        ],
        "process_solution": [
            "改善包装保护",
            "减少运输冲击",
            "选择高强度材料",
        ],
        "drawing_solution": ["优化引脚结构", "加强引脚根部设计"],
    },
    "solderability_ng": {
        "name": "可焊性不良",
        "category": "电镀",
        "phenomenon": "PCB焊接端子可焊性测试不达标（润湿面积<95%）",
        "causes": {
            "模具": ["焊接面污染", "焊接面氧化"],
            "工艺": ["镀层厚度不足", "镀层氧化", "助焊剂失效"],
            "材料": ["基材氧化", "材料表面污染"],
            "图纸": ["焊接面设计不合理"],
        },
        "die_solution": [
            "清洁焊接面",
            "防氧化处理",
        ],
        "process_solution": [
            "增加镀层厚度",
            "改善镀后处理",
            "更换助焊剂",
        ],
        "drawing_solution": ["优化焊接面设计"],
    },
    "lock_fail": {
        "name": "锁扣失效",
        "category": "成型",
        "phenomenon": "带锁端子锁扣无法锁紧或锁扣断裂",
        "causes": {
            "模具": ["锁扣成型角度偏差", "锁扣根部R角不符", "镶件磨损"],
            "工艺": ["回弹补偿不足", "整形压力不足"],
            "材料": ["材料硬度不足", "材料疲劳"],
            "图纸": ["锁扣结构设计不合理", "锁扣根部应力集中"],
        },
        "die_solution": [
            "调整锁扣成型角度",
            "修整锁扣根部R角",
            "更换磨损镶件",
        ],
        "process_solution": [
            "增加回弹补偿",
            "增加整形压力",
            "选择高强度材料",
        ],
        "drawing_solution": ["优化锁扣结构", "加强锁扣根部设计"],
    },
    "insertion_wear": {
        "name": "插拔磨损",
        "category": "量产",
        "phenomenon": "端子在多次插拔后接触面磨损，接触电阻升高",
        "causes": {
            "模具": ["接触面粗糙度大", "接触面硬度不足"],
            "工艺": ["镀层厚度不足", "镀层硬度不足"],
            "材料": ["基材硬度不足", "材料耐磨性差"],
            "图纸": ["接触面设计不合理", "镀层规格不当"],
        },
        "die_solution": [
            "抛光接触面镶件",
            "硬化接触面",
        ],
        "process_solution": [
            "增加镀层厚度",
            "选择硬质镀层",
            "选择耐磨基材",
        ],
        "drawing_solution": ["优化接触面设计", "增加镀层厚度规格"],
    },
}


# ==============================================================================
# 五、冲裁间隙标准表（端子专用）
# ==============================================================================

TERMINAL_CLEARANCE_TABLE = {
    "铜合金": {
        "H62": {"bilateral_percent": "5%~6%", "unilateral_mm": "0.025~0.030t"},
        "H65": {"bilateral_percent": "5%~6%", "unilateral_mm": "0.025~0.030t"},
        "T2": {"bilateral_percent": "5%~6%", "unilateral_mm": "0.025~0.030t"},
        "C5191": {"bilateral_percent": "5%~6%", "unilateral_mm": "0.025~0.030t"},
        "C5210": {"bilateral_percent": "5%~6%", "unilateral_mm": "0.025~0.030t"},
        "C17200": {"bilateral_percent": "5%~7%", "unilateral_mm": "0.025~0.035t"},
        "C7025": {"bilateral_percent": "5%~6%", "unilateral_mm": "0.025~0.030t"},
        "精密端子": {"bilateral_percent": "4%~5%", "unilateral_mm": "0.020~0.025t"},
    },
    "不锈钢": {
        "SUS301": {"bilateral_percent": "6%~8%", "unilateral_mm": "0.030~0.040t"},
        "SUS304": {"bilateral_percent": "6%~8%", "unilateral_mm": "0.030~0.040t"},
    },
    "镀锡钢带": {
        "SPTE": {"bilateral_percent": "5%~7%", "unilateral_mm": "0.025~0.035t"},
    },
}


# ==============================================================================
# 六、回弹补偿系数表（小家电端子专属）
# ==============================================================================

TERMINAL_SPRINGBACK_TABLE = {
    "H62_黄铜": {
        "R/t_0.5": 3.0, "R/t_1.0": 2.0, "R/t_2.0": 1.5,
        "R/t_3.0": 1.0, "R/t_5.0": 0.8,
        "description": "黄铜回弹量较小，R/t越大回弹越小",
    },
    "H65_黄铜": {
        "R/t_0.5": 3.2, "R/t_1.0": 2.2, "R/t_2.0": 1.6,
        "R/t_3.0": 1.1, "R/t_5.0": 0.9,
    },
    "T2_紫铜": {
        "R/t_0.5": 2.0, "R/t_1.0": 1.5, "R/t_2.0": 1.0,
        "R/t_3.0": 0.8, "R/t_5.0": 0.5,
        "description": "紫铜回弹量最小",
    },
    "C5191_磷铜": {
        "R/t_0.5": 5.0, "R/t_1.0": 3.5, "R/t_2.0": 2.5,
        "R/t_3.0": 2.0, "R/t_5.0": 1.5,
        "description": "磷铜回弹量中等，需精确补偿",
    },
    "C5210_磷铜": {
        "R/t_0.5": 5.5, "R/t_1.0": 4.0, "R/t_2.0": 3.0,
        "R/t_3.0": 2.5, "R/t_5.0": 2.0,
    },
    "C17200_铍铜": {
        "R/t_0.5": 6.5, "R/t_1.0": 5.0, "R/t_2.0": 3.5,
        "R/t_3.0": 3.0, "R/t_5.0": 2.5,
        "description": "铍铜回弹量大，需较大补偿",
    },
    "SUS301_不锈钢": {
        "R/t_0.5": 8.0, "R/t_1.0": 6.0, "R/t_2.0": 4.5,
        "R/t_3.0": 3.5, "R/t_5.0": 3.0,
        "description": "不锈钢回弹量最大，需最大补偿",
    },
    "SPTE_镀锡钢带": {
        "R/t_0.5": 2.5, "R/t_1.0": 1.8, "R/t_2.0": 1.3,
        "R/t_3.0": 1.0, "R/t_5.0": 0.7,
    },
}


# ==============================================================================
# 七、搭边值标准表（家电行业端子用）
# ==============================================================================

TERMINAL_BRIDGE_TABLE = {
    0.15: {"edge_margin": 0.8, "bridge": 0.6},
    0.20: {"edge_margin": 0.9, "bridge": 0.7},
    0.25: {"edge_margin": 1.0, "bridge": 0.8},
    0.30: {"edge_margin": 1.1, "bridge": 0.9},
    0.35: {"edge_margin": 1.2, "bridge": 1.0},
    0.40: {"edge_margin": 1.3, "bridge": 1.1},
    0.50: {"edge_margin": 1.5, "bridge": 1.3},
    0.60: {"edge_margin": 1.6, "bridge": 1.4},
    0.70: {"edge_margin": 1.8, "bridge": 1.5},
    0.80: {"edge_margin": 2.0, "bridge": 1.7},
    0.90: {"edge_margin": 2.2, "bridge": 1.8},
    1.00: {"edge_margin": 2.5, "bridge": 2.0},
    1.20: {"edge_margin": 3.0, "bridge": 2.5},
    1.50: {"edge_margin": 3.5, "bridge": 3.0},
}


# ==============================================================================
# 八、小家电安规参数表（GB4706.1标准）
# ==============================================================================

APPLIANCE_SAFETY_PARAMETERS = {
    "GB4706.1": {
        "standard": "GB 4706.1-2005 家用和类似用途电器的安全",
        "creepage_distance": {
            "basic_insulation": "≥2.5mm（250V）",
            "supplementary_insulation": "≥2.5mm（250V）",
            "reinforced_insulation": "≥5.0mm（250V）",
            "functional_insulation": "≥1.5mm（250V）",
        },
        "clearance": {
            "basic_insulation": "≥1.5mm（250V）",
            "supplementary_insulation": "≥1.5mm（250V）",
            "reinforced_insulation": "≥3.0mm（250V）",
        },
        "temperature_rise": {
            "terminal_connection": "≤45K",
            "contact_surface": "≤30K",
            "external_surface": "≤60K",
        },
        "ground_resistance": "≤0.1Ω",
        "insulation_resistance": "≥2MΩ（500V DC）",
        "dielectric_strength": "1500V AC 1min（基本绝缘）",
        "terminal_requirements": [
            "端子连接应牢固，不应松动",
            "接地端子应有防松措施",
            "端子应能承受50N拉力不脱落",
            "接线端子应标识清晰",
        ],
    },
    "IEC60335": {
        "standard": "IEC 60335-1 家用电器安全",
        "creepage_distance": "与GB4706.1基本一致",
        "additional": "增加球压试验、灼热丝试验要求",
    },
}


# ==============================================================================
# 九、端子模标准件参数扩展
# ==============================================================================

TERMINAL_DIE_STANDARD_PARTS = {
    "micro_punch": {
        "name": "微型冲头",
        "diameter_range": "φ0.5~φ3.0mm",
        "length_range": "30~80mm",
        "material": "SKH51、ASP60",
        "hardness": "HRC62~65",
        "tolerance": "±0.002mm",
        "coating": ["TiN", "TiCN", "TiAlN", "DLC"],
        "applications": ["精密冲孔", "导正孔", "小孔冲裁"],
    },
    "pilot_pin": {
        "name": "导正针",
        "diameter_range": "φ1.0~φ6.0mm",
        "length_range": "40~120mm",
        "material": "SKD11、SKH51",
        "hardness": "HRC60~62",
        "tolerance": "-0.005~-0.015mm",
        "tip_shape": ["圆锥形", "子弹头形", "阶梯形"],
    },
    "floating_pin": {
        "name": "浮升销",
        "diameter_range": "φ3.0~φ10.0mm",
        "lift_height": "2~5mm",
        "material": "SKD11、Cr12MoV",
        "hardness": "HRC58~62",
        "spring": "矩形弹簧φ2~φ6mm",
    },
    "mini_spring": {
        "name": "小规格弹簧",
        "wire_diameter": "φ0.3~φ2.0mm",
        "outer_diameter": "φ2.0~φ10.0mm",
        "free_length": "10~50mm",
        "material": "SWP-B琴钢丝",
        "type": ["矩形弹簧（轻载）", "矩形弹簧（中载）", "矩形弹簧（重载）"],
    },
    "die_insert_standard": {
        "name": "凹模镶件标准",
        "shape": ["圆形", "方形", "异形"],
        "size_range": "φ2~φ20mm或2×2~20×20mm",
        "material": "SKD11、DC53",
        "hardness": "HRC60~62",
        "tolerance": "±0.002mm",
    },
}


# ==============================================================================
# 十、辅助函数
# ==============================================================================

def get_terminal_category_tree() -> list[dict]:
    """获取端子分类树结构"""
    return TERMINAL_CATEGORIES


def get_terminal_by_id(terminal_id: str) -> dict | None:
    """根据ID获取端子类型详情"""
    for category in TERMINAL_CATEGORIES:
        for child in category.get("children", []):
            if child["id"] == terminal_id:
                return child
    return None


def get_material_by_code(code: str) -> dict | None:
    """根据材料代码获取材料属性"""
    return TERMINAL_MATERIAL_LIBRARY.get(code)


def get_clearance(material_code: str) -> dict | None:
    """获取冲裁间隙参数"""
    material = TERMINAL_MATERIAL_LIBRARY.get(material_code, {})
    category = material.get("category", "铜合金")
    if category in TERMINAL_CLEARANCE_TABLE:
        for code, params in TERMINAL_CLEARANCE_TABLE[category].items():
            if code == material_code:
                return params
    return TERMINAL_CLEARANCE_TABLE.get("铜合金", {}).get("H62")


def get_springback(material_code: str, r_t_ratio: float) -> float:
    """根据材料和R/t比获取回弹角度补偿量"""
    material = TERMINAL_MATERIAL_LIBRARY.get(material_code, {})
    name = material.get("name", "")
    table_key = f"{material_code}_{name}"
    if table_key not in TERMINAL_SPRINGBACK_TABLE:
        return 2.0  # 默认回弹2°

    table = TERMINAL_SPRINGBACK_TABLE[table_key]
    r_t_keys = sorted([float(k.replace("R/t_", "")) for k in table if k.startswith("R/t_")])
    if not r_t_keys:
        return 2.0

    closest_key = min(r_t_keys, key=lambda x: abs(x - r_t_ratio))
    return table.get(f"R/t_{closest_key}", 2.0)


def get_bridge_and_edge(thickness: float) -> dict:
    """根据料厚获取搭边值和边缘余量"""
    thicknesses = sorted(TERMINAL_BRIDGE_TABLE.keys())
    closest = min(thicknesses, key=lambda x: abs(x - thickness))
    return TERMINAL_BRIDGE_TABLE.get(closest, {"edge_margin": 1.5, "bridge": 1.0})


def get_defect_by_name(name: str) -> dict | None:
    """根据缺陷名称获取缺陷详情"""
    for key, defect in TERMINAL_DEFECT_KNOWLEDGE.items():
        if name in defect.get("name", "") or name in key:
            return defect
    return None


def get_defect_by_category(category: str) -> list[dict]:
    """根据分类获取缺陷列表"""
    return [v for v in TERMINAL_DEFECT_KNOWLEDGE.values() if v["category"] == category]


def get_safety_params(standard: str = "GB4706.1") -> dict | None:
    """获取安规参数"""
    return APPLIANCE_SAFETY_PARAMETERS.get(standard)


def get_plating_by_type(plating_type: str) -> dict | None:
    """获取电镀工艺参数"""
    return ELECTROPLATING_PROCESSES.get(plating_type)


def get_all_terminal_ids() -> list[str]:
    """获取所有端子类型ID"""
    ids = []
    for category in TERMINAL_CATEGORIES:
        for child in category.get("children", []):
            ids.append(child["id"])
    return ids


def get_all_material_codes() -> list[str]:
    """获取所有材料代码"""
    return list(TERMINAL_MATERIAL_LIBRARY.keys())


def search_defects(keyword: str) -> list[dict]:
    """模糊搜索缺陷"""
    results = []
    keyword_lower = keyword.lower()
    for key, defect in TERMINAL_DEFECT_KNOWLEDGE.items():
        if (keyword_lower in defect["name"].lower() or
            keyword_lower in defect["phenomenon"].lower() or
            keyword_lower in defect["category"].lower()):
            results.append(defect)
    return results


def get_terminal_count() -> int:
    """获取端子类型总数"""
    count = 0
    for category in TERMINAL_CATEGORIES:
        count += len(category.get("children", []))
    return count


# ==============================================================================
# 十一、端子工艺路线（v2 新增：自动化量产/手工/焊板/对插四类）
# ==============================================================================

TERMINAL_PROCESS_ROUTES = {
    "automatic": {
        "code": "AUT",
        "name": "连绕式量产",
        "full_name": "全自动端子机量产（横带连带）",
        "applicable_sub_groups": ["母端", "公端"],
        "required_equipment": ["全自动端子机", "横带连带料盘", "连续冲压级进模"],
        "die_type": "级进模",
        "typical_takt": "300~800冲次/分钟",
        "feature": "高效率大批量生产，端子连绕不切断，便于自动化压接",
        "applicable_terminal_ids": [
            "faston_locked", "faston_high_temp", "faston_dual_wire",
            "blade_polarized", "switch_terminal",
            "power_inlet_socket_terminal", "safety_ground_terminal",
        ],
    },
    "manual": {
        "code": "MAN",
        "name": "散粒手工",
        "full_name": "手工/半自动压接（散粒单粒）",
        "applicable_sub_groups": ["其他", "母端", "公端"],
        "required_equipment": ["半自动压接机", "散粒端子", "压接钳"],
        "die_type": "单工序模",
        "typical_takt": "30~60次/分钟",
        "feature": "小批量、售后维修用，端子单粒散装",
        "applicable_terminal_ids": [
            "parallel_crimp_terminal", "bullet_terminal",
            "o_ring_terminal", "u_ring_terminal", "needle_terminal",
        ],
    },
    "solder": {
        "code": "SLD",
        "name": "焊板式",
        "full_name": "PCB焊接（板端对线束对插）",
        "applicable_sub_groups": ["板对线插接座", "螺丝式端子台", "板对板连接", "公端"],
        "required_equipment": ["回流焊炉", "波峰焊", "SMT贴片机", "PCB焊接夹具"],
        "die_type": "级进模",
        "typical_takt": "视SMT线体节拍",
        "feature": "焊接在PCB板上，实现板端对线束对插",
        "applicable_terminal_ids": [
            "blade_solder_pcb", "dip_solder_terminal", "smd_terminal",
            "pin_header", "locked_socket_terminal", "ultrathin_header",
            "barrier_terminal_block", "spring_terminal_block",
            "pluggable_terminal_block", "pin_array_female",
            "locked_bull_cow_terminal", "transformer_pin",
        ],
    },
    "inline": {
        "code": "INL",
        "name": "对插组装",
        "full_name": "线束公母对插（无需焊板，内部线束中转）",
        "applicable_sub_groups": ["线对板", "线对线", "多芯护套", "防水连接"],
        "required_equipment": ["半自动压接机", "胶壳装配机", "防水测试设备"],
        "die_type": "级进模",
        "typical_takt": "30~60次/分钟",
        "feature": "线束公母对插，用于内部线束中转，无需焊板",
        "applicable_terminal_ids": [
            "wire_to_board_pair", "in_line_pair",
            "multi_core_housing", "waterproof_connector",
        ],
    },
}


# ==============================================================================
# 十二、国标命名映射表（v2 新增：DJ621/DJ611/OT/UT/RV/SV/EN 系列）
# ==============================================================================

TERMINAL_NATIONAL_CODE_MAP = {
    # 快插式端子
    "DJ621-2.8": {"name": "2.8mm连绕插簧端子", "category": "quick_connect", "process_route": "automatic"},
    "DJ621-4.8": {"name": "4.8mm连绕插簧端子", "category": "quick_connect", "process_route": "automatic"},
    "DJ621-6.3": {"name": "6.3mm连绕插簧端子", "category": "quick_connect", "process_route": "automatic"},
    "DJ621-L":   {"name": "带锁插簧端子",       "category": "quick_connect", "process_route": "automatic"},
    "DJ621-H":   {"name": "耐高温插簧端子",     "category": "quick_connect", "process_route": "automatic"},
    "DJ621-D":   {"name": "双线管型插簧端子",   "category": "quick_connect", "process_route": "automatic"},
    "DJ611-2.8": {"name": "2.8mm连绕插片端子", "category": "quick_connect", "process_route": "automatic"},
    "DJ611-4.8": {"name": "4.8mm连绕插片端子", "category": "quick_connect", "process_route": "automatic"},
    "DJ611-6.3": {"name": "6.3mm连绕插片端子", "category": "quick_connect", "process_route": "automatic"},
    "DJ611-W":   {"name": "焊板式插片端子",     "category": "quick_connect", "process_route": "solder"},
    "DJ611-P":   {"name": "防呆插片端子",       "category": "quick_connect", "process_route": "automatic"},
    # 冷压接线端子
    "OT":  {"name": "圆形裸端子（O型）",     "category": "crimp_terminal", "process_route": "manual"},
    "RV":  {"name": "圆形预绝缘端子",         "category": "crimp_terminal", "process_route": "manual"},
    "UT":  {"name": "叉型裸端子（Y型）",      "category": "crimp_terminal", "process_route": "manual"},
    "SV":  {"name": "叉型预绝缘端子",         "category": "crimp_terminal", "process_route": "manual"},
    "EN":  {"name": "管型裸端子（针型）",     "category": "crimp_terminal", "process_route": "manual"},
    "BXL": {"name": "并线扣端子",             "category": "crimp_terminal", "process_route": "manual"},
    # PCB 控制板端子
    "DJ403": {"name": "排母端子",                 "category": "pcb_solder",   "process_route": "solder"},
    "DJ415": {"name": "带锁简牛端子",             "category": "pcb_solder",   "process_route": "solder"},
    "DJ431": {"name": "超薄针座端子",             "category": "pcb_solder",   "process_route": "solder"},
    "DJ441": {"name": "卧式带锁插座端子",         "category": "pcb_solder",   "process_route": "solder"},
    "JXB":   {"name": "栅栏式接线端子台",         "category": "pcb_solder",   "process_route": "solder"},
    "JHT":   {"name": "弹簧式接线端子台",         "category": "pcb_solder",   "process_route": "solder"},
    "JFK":   {"name": "插拔式接线端子台",         "category": "pcb_solder",   "process_route": "solder"},
    # 线束对插连接器
    "DJ412": {"name": "线对板配套端子",           "category": "harness_connector", "process_route": "inline"},
    "DJF":   {"name": "空中对接端子",             "category": "harness_connector", "process_route": "inline"},
    "DJH":   {"name": "多芯护套端子",             "category": "harness_connector", "process_route": "inline"},
    "DJS-W": {"name": "防水连接器端子",           "category": "harness_connector", "process_route": "inline"},
    # 功能专用
    "KGD":   {"name": "开关专用端子",             "category": "function_special", "process_route": "automatic"},
    "C13":   {"name": "品字尾电源插座端子",       "category": "function_special", "process_route": "automatic"},
    "C19":   {"name": "八字尾电源插座端子",       "category": "function_special", "process_route": "automatic"},
    "GAD":   {"name": "安规接地端子片",           "category": "function_special", "process_route": "automatic"},
}


# ==============================================================================
# 十三、v2 新增辅助函数（按工艺路线/应用场景/国标代号查询）
# ==============================================================================

def get_process_routes() -> dict:
    """获取所有工艺路线定义。"""
    return TERMINAL_PROCESS_ROUTES


def get_terminals_by_process_route(route: str) -> list[dict]:
    """按工艺路线筛选端子类型。

    Args:
        route: 工艺路线 code（automatic/manual/solder/inline）

    Returns:
        匹配该工艺路线的端子列表（每项含 category_id 信息）
    """
    if route not in TERMINAL_PROCESS_ROUTES:
        return []
    target_ids = set(TERMINAL_PROCESS_ROUTES[route].get("applicable_terminal_ids", []))
    results = []
    for category in TERMINAL_CATEGORIES:
        for child in category.get("children", []):
            # 优先匹配 child 自身的 process_route，其次匹配 route 表的 applicable_terminal_ids
            if child.get("process_route") == route or child.get("id") in target_ids:
                item = dict(child)
                item["category_id"] = category["id"]
                item["category_name"] = category["name"]
                results.append(item)
    return results


def get_terminals_by_app_scene(scene: str) -> list[dict]:
    """按应用场景筛选端子类型（模糊匹配 app_scene 列表）。

    Args:
        scene: 应用场景关键字（如"电机"、"发热盘"、"PCB板端"）

    Returns:
        匹配应用场景的端子列表
    """
    results = []
    for category in TERMINAL_CATEGORIES:
        for child in category.get("children", []):
            app_scenes = child.get("app_scene", [])
            if any(scene in s for s in app_scenes):
                item = dict(child)
                item["category_id"] = category["id"]
                item["category_name"] = category["name"]
                results.append(item)
    return results


def get_terminal_by_national_code(code: str) -> dict | None:
    """按国标代号查询端子信息。

    Args:
        code: 国标代号（如"DJ621-4.8"、"OT"、"RV"），支持前缀匹配

    Returns:
        端子信息字典（含 national_code/category_id/process_route）或 None
    """
    if not code:
        return None

    # 精确匹配 map
    if code in TERMINAL_NATIONAL_CODE_MAP:
        info = TERMINAL_NATIONAL_CODE_MAP[code]
        # 在 TERMINAL_CATEGORIES 中查找带此 national_code 的 child
        # 优先精确匹配 child.national_code（去掉"系列"后缀）
        code_normalized = code.replace("系列", "")
        for category in TERMINAL_CATEGORIES:
            if category["id"] != info["category"]:
                continue
            # 第一轮：精确匹配
            for child in category.get("children", []):
                child_code = (child.get("national_code") or "").replace("系列", "")
                if child_code and child_code == code_normalized:
                    item = dict(child)
                    item["category_id"] = category["id"]
                    item["category_name"] = category["name"]
                    item["matched_national_code"] = code
                    return item
            # 第二轮：前缀匹配（要求双方长度 ≥4 避免误匹配）
            for child in category.get("children", []):
                child_code = (child.get("national_code") or "").replace("系列", "")
                if not child_code or len(child_code) < 4 or len(code_normalized) < 4:
                    continue
                if child_code.startswith(code_normalized) or code_normalized.startswith(child_code):
                    item = dict(child)
                    item["category_id"] = category["id"]
                    item["category_name"] = category["name"]
                    item["matched_national_code"] = code
                    return item
        return {"national_code": code, **info}

    # 前缀模糊匹配（如 "DJ621" 匹配所有 DJ621-* 系列）
    for key, info in TERMINAL_NATIONAL_CODE_MAP.items():
        if key.startswith(code) or code.startswith(key):
            return {"national_code": key, "matched_query": code, **info}
    return None


def get_sub_groups(category_id: str) -> list[str]:
    """获取指定大类下所有二级分组（sub_group）。

    Args:
        category_id: 大类ID（如 quick_connect/pcb_solder/harness_connector）

    Returns:
        二级分组名列表（去重保序）
    """
    for category in TERMINAL_CATEGORIES:
        if category["id"] != category_id:
            continue
        seen = []
        for child in category.get("children", []):
            sg = child.get("sub_group")
            if sg and sg not in seen:
                seen.append(sg)
        return seen
    return []


def get_terminals_by_sub_group(category_id: str, sub_group: str) -> list[dict]:
    """按大类 + 二级分组筛选端子。

    Args:
        category_id: 大类ID
        sub_group: 二级分组名（如"母端"/"公端"/"圆形"/"叉形"）

    Returns:
        匹配的端子列表
    """
    results = []
    for category in TERMINAL_CATEGORIES:
        if category["id"] != category_id:
            continue
        for child in category.get("children", []):
            if child.get("sub_group") == sub_group:
                item = dict(child)
                item["category_id"] = category["id"]
                item["category_name"] = category["name"]
                results.append(item)
    return results