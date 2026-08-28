"""
模具设计手册知识库
包含K因子表、冲裁间隙、拉伸系数、模具钢、标准件等模具设计参考数据
"""

from typing import Optional


class HandbookKnowledge:
    """模具设计手册知识库"""

    # ==================== K因子表 ====================
    K_FACTOR_TABLE = {
        # 厚度范围: (弯边半径/厚度) -> K因子
        "0.1-0.5": {0.5: 0.25, 1.0: 0.30, 1.5: 0.35, 2.0: 0.38, 3.0: 0.42, 5.0: 0.45},
        "0.5-1.0": {0.5: 0.28, 1.0: 0.33, 1.5: 0.38, 2.0: 0.41, 3.0: 0.44, 5.0: 0.47},
        "1.0-2.0": {0.5: 0.30, 1.0: 0.35, 1.5: 0.40, 2.0: 0.43, 3.0: 0.46, 5.0: 0.49},
        "2.0-3.0": {0.5: 0.32, 1.0: 0.37, 1.5: 0.42, 2.0: 0.45, 3.0: 0.47, 5.0: 0.50},
        "3.0-5.0": {0.5: 0.33, 1.0: 0.38, 1.5: 0.43, 2.0: 0.46, 3.0: 0.48, 5.0: 0.50},
        "5.0+": {0.5: 0.35, 1.0: 0.40, 1.5: 0.45, 2.0: 0.47, 3.0: 0.49, 5.0: 0.50},
    }

    # ==================== Z折弯系数表 ====================
    Z_BEND_FACTORS = {
        # 板厚: (Z高度→系数)
        0.5: {2.0: 0.8, 3.0: 1.0, 4.0: 1.2, 5.0: 1.4},
        1.0: {3.0: 1.0, 4.0: 1.2, 5.0: 1.4, 6.0: 1.6, 8.0: 1.8},
        1.5: {4.0: 1.2, 5.0: 1.4, 6.0: 1.6, 8.0: 1.8, 10.0: 2.0},
        2.0: {5.0: 1.4, 6.0: 1.6, 8.0: 1.8, 10.0: 2.0, 12.0: 2.2},
        2.5: {6.0: 1.6, 8.0: 1.8, 10.0: 2.0, 12.0: 2.2, 15.0: 2.5},
        3.0: {8.0: 1.8, 10.0: 2.0, 12.0: 2.2, 15.0: 2.5, 18.0: 2.8},
    }

    # ==================== 冲裁间隙推荐值（单边间隙，%板厚） ====================
    PUNCHING_GAP = {
        "碳钢": {
            "0.1-0.5": 6.0, "0.5-1.0": 7.0, "1.0-2.0": 8.0,
            "2.0-3.0": 9.0, "3.0-5.0": 10.0, "5.0+": 11.0
        },
        "不锈钢": {
            "0.1-0.5": 7.0, "0.5-1.0": 8.0, "1.0-2.0": 9.0,
            "2.0-3.0": 10.0, "3.0-5.0": 12.0, "5.0+": 13.0
        },
        "铝合金": {
            "0.1-0.5": 5.0, "0.5-1.0": 6.0, "1.0-2.0": 7.0,
            "2.0-3.0": 8.0, "3.0-5.0": 9.0, "5.0+": 10.0
        },
        "铜合金": {
            "0.1-0.5": 5.0, "0.5-1.0": 6.0, "1.0-2.0": 7.0,
            "2.0-3.0": 8.0, "3.0-5.0": 9.0, "5.0+": 10.0
        },
        "钛合金": {
            "0.1-0.5": 8.0, "0.5-1.0": 9.0, "1.0-2.0": 10.0,
            "2.0-3.0": 12.0, "3.0-5.0": 14.0, "5.0+": 15.0
        },
    }

    # ==================== 排样类型 ====================
    LAYOUT_TYPES = [
        {"type": "single_row", "name": "单排", "description": "零件沿条料单向排列"},
        {"type": "double_row", "name": "双排", "description": "零件两排交错排列"},
        {"type": "multi_row", "name": "多排", "description": "零件多排排列"},
        {"type": "opposite", "name": "对排", "description": "零件正反对排"},
        {"type": "oblique", "name": "斜排", "description": "零件倾斜排列"},
        {"type": "mix", "name": "混合排", "description": "不同零件混合排样"},
    ]

    # ==================== 切口类型 ====================
    NOTCH_TYPES = [
        {"type": "straight", "name": "直切口", "description": "直线切口"},
        {"type": "angular", "name": "斜切口", "description": "角度切口"},
        {"type": "radius", "name": "圆弧切口", "description": "圆弧形切口"},
        {"type": "stepped", "name": "阶梯切口", "description": "阶梯形切口"},
        {"type": "combined", "name": "组合切口", "description": "多种形状组合切口"},
    ]

    # ==================== 载体类型 ====================
    CARRIER_TYPES = [
        {"type": "single_side", "name": "单侧载体", "description": "条料单侧连接"},
        {"type": "double_side", "name": "双侧载体", "description": "条料双侧连接"},
        {"type": "center", "name": "中间载体", "description": "条料中间连接"},
        {"type": "bridge", "name": "桥接载体", "description": "桥接式连接"},
        {"type": "none", "name": "无载体", "description": "无连接载体"},
    ]

    # ==================== 级进模类型 ====================
    PROGRESSIVE_DIE_TYPES = [
        {"type": "blanking", "name": "冲裁级进模", "description": "以冲裁为主的级进模"},
        {"type": "bending", "name": "弯曲级进模", "description": "包含弯曲工序的级进模"},
        {"type": "drawing", "name": "拉伸级进模", "description": "包含拉伸工序的级进模"},
        {"type": "compound", "name": "复合级进模", "description": "多种工序复合级进模"},
        {"type": "high_speed", "name": "高速级进模", "description": "高速冲压级进模"},
    ]

    # ==================== 空工位规则 ====================
    IDLE_STATION_RULES = [
        "冲导正孔后必须设空工位",
        "冲裁工位间建议设空工位",
        "弯曲工位前建议设空工位",
        "大型冲裁工位后建议设空工位",
        "拉伸工位间建议设空工位",
        "每3-4个工位后建议设空工位",
    ]

    # ==================== 导正孔设计规则 ====================
    PILOT_HOLE_RULES = {
        "diameter_min": "max(2×t, 2.5mm)",
        "diameter_tolerance": "H7",
        "position": "废料区域或载体上",
        "spacing": "100-200mm",
        "material": "Cr12MoV或硬质合金",
        "hardness": "HRC58-62",
        "lead_angle": "15-30°",
        "surface_finish": "Ra0.2"
    }

    # ==================== 拉伸系数表 ====================
    DRAW_COEFFICIENTS = {
        # 材料类型: (首次拉伸, 二次拉伸, 三次拉伸, 四次拉伸)
        "碳钢": (0.55, 0.75, 0.80, 0.85),
        "不锈钢": (0.50, 0.73, 0.78, 0.83),
        "铝合金": (0.53, 0.74, 0.79, 0.84),
        "铜合金": (0.52, 0.73, 0.78, 0.83),
        "钛合金": (0.48, 0.70, 0.75, 0.80),
    }

    # ==================== 凹模圆角推荐值 ====================
    DIE_RADIUS_RECOMMENDATIONS = {
        # 相对厚度t/D: 凹模圆角半径/板厚
        "0.1-0.3": (0.5, 0.8),
        "0.3-0.6": (0.8, 1.0),
        "0.6-1.0": (1.0, 1.5),
        "1.0-2.0": (1.5, 2.0),
        "2.0+": (2.0, 3.0),
    }

    # ==================== 压边条件 ====================
    BLANK_HOLDER_CONDITIONS = [
        {"condition": "t/D × 100 ≤ 1.5", "need_blank_holder": "需要压边"},
        {"condition": "1.5 < t/D × 100 < 2.0", "need_blank_holder": "视情况"},
        {"condition": "t/D × 100 ≥ 2.0", "need_blank_holder": "不需要压边"},
    ]

    # ==================== 模具钢参考 ====================
    DIE_STEELS = [
        {"name": "Cr12MoV", "hardness": "HRC58-62", "usage": "冷冲模具通用", "equivalent": "SKD11"},
        {"name": "SKD11", "hardness": "HRC58-62", "usage": "高耐磨冷作模具", "equivalent": "Cr12MoV"},
        {"name": "DC53", "hardness": "HRC60-64", "usage": "高韧性冷作模具", "equivalent": ""},
        {"name": "SKH51", "hardness": "HRC62-65", "usage": "高速冲裁凸模", "equivalent": "M2"},
        {"name": "ASP23", "hardness": "HRC63-66", "usage": "粉末高速钢、精密模具", "equivalent": ""},
        {"name": "YG8", "hardness": "HRA89", "usage": "硬质合金凹模", "equivalent": "WC-Co"},
        {"name": "YG15", "hardness": "HRA87", "usage": "硬质合金冲头", "equivalent": "WC-Co"},
        {"name": "45钢", "hardness": "HRC38-45", "usage": "模板、垫板", "equivalent": "C45"},
        {"name": "GCr15", "hardness": "HRC58-62", "usage": "导柱导套", "equivalent": "52100"},
        {"name": "HT250", "hardness": "HB170-241", "usage": "模座铸造", "equivalent": "GG25"},
        {"name": "60Si2Mn", "hardness": "HRC45-50", "usage": "弹簧钢", "equivalent": "SUP7"},
        {"name": "Cr12", "hardness": "HRC58-62", "usage": "一般冷冲模具", "equivalent": "D3"},
    ]

    # ==================== 标准件数据 ====================
    STANDARD_PARTS = {
        "guide_posts": [
            {"diameter": 20, "length": [100, 120, 140, 160, 180]},
            {"diameter": 25, "length": [120, 140, 160, 180, 200, 220]},
            {"diameter": 32, "length": [160, 180, 200, 220, 250, 280]},
            {"diameter": 40, "length": [200, 220, 250, 280, 300, 320]},
            {"diameter": 50, "length": [250, 280, 300, 320, 350, 400]},
        ],
        "screws": [
            {"size": "M6", "pitch": 1.0, "head_dia": 10, "head_height": 6},
            {"size": "M8", "pitch": 1.25, "head_dia": 13, "head_height": 8},
            {"size": "M10", "pitch": 1.5, "head_dia": 16, "head_height": 10},
            {"size": "M12", "pitch": 1.75, "head_dia": 18, "head_height": 12},
            {"size": "M16", "pitch": 2.0, "head_dia": 24, "head_height": 16},
            {"size": "M20", "pitch": 2.5, "head_dia": 30, "head_height": 20},
        ],
        "dowel_pins": [
            {"diameter": 6, "length": [20, 30, 40, 50]},
            {"diameter": 8, "length": [30, 40, 50, 60, 80]},
            {"diameter": 10, "length": [40, 50, 60, 80, 100]},
            {"diameter": 12, "length": [50, 60, 80, 100, 120]},
            {"diameter": 16, "length": [60, 80, 100, 120, 150]},
        ],
    }

    # ==================== 公差表 ====================
    TOLERANCE_TABLE = {
        "IT5": {3: 0.004, 6: 0.005, 10: 0.006, 18: 0.008, 30: 0.009, 50: 0.011},
        "IT6": {3: 0.006, 6: 0.008, 10: 0.009, 18: 0.011, 30: 0.013, 50: 0.016},
        "IT7": {3: 0.010, 6: 0.012, 10: 0.015, 18: 0.018, 30: 0.021, 50: 0.025},
        "IT8": {3: 0.014, 6: 0.018, 10: 0.022, 18: 0.027, 30: 0.033, 50: 0.039},
        "IT9": {3: 0.025, 6: 0.030, 10: 0.036, 18: 0.043, 30: 0.052, 50: 0.062},
        "IT10": {3: 0.040, 6: 0.048, 10: 0.058, 18: 0.070, 30: 0.084, 50: 0.100},
        "IT11": {3: 0.060, 6: 0.075, 10: 0.090, 18: 0.110, 30: 0.130, 50: 0.160},
        "IT12": {3: 0.100, 6: 0.120, 10: 0.150, 18: 0.180, 30: 0.210, 50: 0.250},
    }

    # ==================== 弯曲力公式 ====================
    BEND_FORCE_FORMULAS = {
        "V_bend": {
            "formula": "F = (0.6 × K × b × t² × σb) / (r + t)",
            "parameters": ["K=1.3", "b=弯曲线宽", "t=板厚", "σb=抗拉强度", "r=弯曲半径"],
            "unit": "N"
        },
        "U_bend": {
            "formula": "F = (0.7 × K × b × t × σb)",
            "parameters": ["K=1.3", "b=弯曲线宽", "t=板厚", "σb=抗拉强度"],
            "unit": "N"
        },
        "correction_bend": {
            "formula": "F = P × A",
            "parameters": ["P=单位校正力(40-80MPa)", "A=校正面积"],
            "unit": "N"
        },
    }

    # ==================== 压力机选型参数 ====================
    PRESS_SELECTION_PARAMS = {
        "nominal_force_range": [63, 100, 160, 250, 400, 630, 1000, 1600, 2500, 4000],  # kN
        "stroke_range": [20, 30, 40, 50, 60, 80, 100, 120, 150, 200],  # mm
        "spm_range": [60, 80, 100, 120, 150, 200, 300, 400, 600, 800],  # 次/分钟
        "bed_size_range": [
            (400, 300), (500, 400), (600, 500), (800, 600),
            (1000, 700), (1200, 800), (1500, 1000), (2000, 1200)
        ],
    }

    # ==================== 翻边系数表 ====================
    BURRING_COEFFICIENTS = {
        # 材料类型: (首次翻边系数, 极限翻边系数)
        "低碳钢": (0.72, 0.55),
        "不锈钢": (0.65, 0.50),
        "铝合金": (0.70, 0.55),
        "铜合金": (0.68, 0.52),
        "黄铜": (0.65, 0.50),
    }

    # ==================== 缩口系数表 ====================
    NECKING_COEFFICIENTS = {
        # 材料类型: (首次缩口系数, 二次缩口系数, 三次缩口系数)
        "低碳钢": (0.75, 0.70, 0.65),
        "不锈钢": (0.80, 0.75, 0.70),
        "铝合金": (0.72, 0.67, 0.62),
        "铜合金": (0.73, 0.68, 0.63),
    }

    # ==================== 弯曲回弹角度参考表（度） ====================
    SPRINGBACK_ANGLE_TABLE = {
        # 材料: (R/t) -> 回弹角(°)
        "低碳钢": {
            "name": "低碳钢",
            "R/t_0.5": 1.0, "R/t_1.0": 1.5, "R/t_2.0": 2.0,
            "R/t_3.0": 2.5, "R/t_5.0": 3.0, "R/t_10.0": 4.0,
        },
        "不锈钢": {
            "name": "不锈钢",
            "R/t_0.5": 2.0, "R/t_1.0": 3.0, "R/t_2.0": 4.0,
            "R/t_3.0": 5.0, "R/t_5.0": 6.0, "R/t_10.0": 8.0,
        },
        "铝合金": {
            "name": "铝合金",
            "R/t_0.5": 0.5, "R/t_1.0": 1.0, "R/t_2.0": 1.5,
            "R/t_3.0": 2.0, "R/t_5.0": 2.5, "R/t_10.0": 3.0,
        },
        "铜合金": {
            "name": "铜合金",
            "R/t_0.5": 0.8, "R/t_1.0": 1.2, "R/t_2.0": 1.8,
            "R/t_3.0": 2.2, "R/t_5.0": 2.8, "R/t_10.0": 3.5,
        },
        "钛合金": {
            "name": "钛合金",
            "R/t_0.5": 3.0, "R/t_1.0": 4.5, "R/t_2.0": 6.0,
            "R/t_3.0": 7.5, "R/t_5.0": 9.0, "R/t_10.0": 12.0,
        },
    }

    # ==================== 卸料力/推件力/顶件力系数表 ====================
    FORCE_COEFFICIENTS = {
        "卸料力系数Kx": {
            "t≤0.1mm": 0.065,
            "0.1<t≤0.5mm": 0.045,
            "0.5<t≤2.5mm": 0.035,
            "2.5<t≤6.5mm": 0.025,
            "t>6.5mm": 0.015,
        },
        "推件力系数Kt": {
            "低碳钢": 0.05,
            "中碳钢": 0.06,
            "不锈钢": 0.07,
            "铝合金": 0.04,
            "铜合金": 0.04,
        },
        "顶件力系数Kd": {
            "一般材料": 0.06,
            "不锈钢": 0.08,
            "铝合金": 0.05,
        },
    }

    # ==================== 材料抗剪强度表（MPa） ====================
    SHEAR_STRENGTH_TABLE = {
        "Q195": {"soft": 260, "hard": 320},
        "Q235": {"soft": 310, "hard": 380},
        "08F": {"soft": 260, "hard": 340},
        "10钢": {"soft": 280, "hard": 380},
        "20钢": {"soft": 320, "hard": 420},
        "45钢": {"soft": 440, "hard": 580},
        "65Mn": {"soft": 600, "hard": 650},
        "SPCC": {"soft": 270, "hard": 320},
        "SPCD": {"soft": 270, "hard": 320},
        "SPCE": {"soft": 260, "hard": 310},
        "SUS304": {"soft": 520, "hard": 580},
        "SUS301": {"soft": 500, "hard": 560},
        "SUS430": {"soft": 400, "hard": 480},
        "AL5052": {"soft": 130, "hard": 180},
        "AL6061": {"soft": 150, "hard": 210},
        "AL1100": {"soft": 80, "hard": 120},
        "C5191": {"soft": 380, "hard": 450},
        "C5210": {"soft": 420, "hard": 500},
        "C17200": {"soft": 550, "hard": 650},
        "T2": {"soft": 160, "hard": 220},
        "H62": {"soft": 260, "hard": 350},
        "H65": {"soft": 250, "hard": 340},
        "硅钢片": {"soft": 190, "hard": 250},
    }

    # ==================== 最小弯曲半径表（t的倍数） ====================
    MIN_BEND_RADIUS_TABLE = {
        "低碳钢": {"退火": 0.5, "硬态": 1.0},
        "中碳钢": {"退火": 1.0, "硬态": 1.5},
        "不锈钢": {"退火": 0.5, "硬态": 2.0},
        "铝合金": {"退火": 0.5, "硬态": 2.5},
        "铜合金": {"退火": 0.5, "硬态": 1.5},
        "钛合金": {"退火": 3.0, "硬态": 5.0},
        "镁合金": {"退火": 4.0, "硬态": 6.0},
    }

    # ==================== 搭边值与边缘余量详细表（mm） ====================
    BRIDGE_AND_EDGE_TABLE = {
        0.2: {"between": 1.0, "edge": 1.2},
        0.3: {"between": 1.0, "edge": 1.2},
        0.5: {"between": 1.2, "edge": 1.5},
        0.8: {"between": 1.5, "edge": 1.8},
        1.0: {"between": 1.8, "edge": 2.0},
        1.2: {"between": 2.0, "edge": 2.2},
        1.5: {"between": 2.2, "edge": 2.5},
        2.0: {"between": 2.5, "edge": 3.0},
        2.5: {"between": 3.0, "edge": 3.5},
        3.0: {"between": 3.5, "edge": 4.0},
        4.0: {"between": 4.5, "edge": 5.0},
        5.0: {"between": 5.0, "edge": 6.0},
        6.0: {"between": 6.0, "edge": 7.0},
        8.0: {"between": 7.0, "edge": 8.0},
    }

    # ==================== 冲裁速度参考表（次/分钟） ====================
    PUNCHING_SPEED_TABLE = {
        "t≤0.5mm": {"普通冲裁": "200-400", "高速冲裁": "400-1500"},
        "0.5<t≤1.0mm": {"普通冲裁": "150-300", "高速冲裁": "300-800"},
        "1.0<t≤2.0mm": {"普通冲裁": "100-200", "高速冲裁": "200-500"},
        "2.0<t≤3.0mm": {"普通冲裁": "60-150", "高速冲裁": "150-300"},
        "3.0<t≤5.0mm": {"普通冲裁": "40-100", "高速冲裁": "100-200"},
        "t>5.0mm": {"普通冲裁": "20-60", "高速冲裁": "60-120"},
    }

    # ==================== 润滑方案推荐表 ====================
    LUBRICATION_TABLE = [
        {"material": "低碳钢", "method": "乳化液或机油", "viscosity": "20-40 cSt", "application": "冲裁、弯曲"},
        {"material": "不锈钢", "method": "含氯极压润滑剂", "viscosity": "40-80 cSt", "application": "冲裁、拉伸"},
        {"material": "铝合金", "method": "煤油或专用铝拉伸油", "viscosity": "5-15 cSt", "application": "冲裁、拉伸"},
        {"material": "铜合金", "method": "乳化液或菜籽油", "viscosity": "15-30 cSt", "application": "冲裁、弯曲"},
        {"material": "钛合金", "method": "含MoS2或石墨润滑剂", "viscosity": "60-100 cSt", "application": "冲裁、拉伸"},
        {"material": "硅钢片", "method": "轻质矿物油", "viscosity": "10-20 cSt", "application": "冲裁"},
    ]

    # ==================== 模具零件配合公差表 ====================
    DIE_FIT_TOLERANCE = {
        "凸模与固定板": {"配合": "H7/m6", "类型": "过盈配合", "说明": "保证凸模不松动"},
        "凹模与固定板": {"配合": "H7/m6", "类型": "过盈配合", "说明": "保证凹模不松动"},
        "导柱与下模座": {"配合": "H7/r6", "类型": "过盈配合", "说明": "导柱需牢固固定"},
        "导套与上模座": {"配合": "H7/r6", "类型": "过盈配合", "说明": "导套需牢固固定"},
        "导柱与导套(滑动)": {"配合": "H7/h6", "类型": "间隙配合", "说明": "保证滑动顺畅"},
        "导柱与导套(滚动)": {"配合": "H6/h5", "类型": "间隙配合", "说明": "精密滚动导向"},
        "卸料板与凸模": {"配合": "H7/h6", "类型": "间隙配合", "说明": "单边间隙0.05-0.1mm"},
        "模柄与上模座": {"配合": "H7/m6", "类型": "过渡配合", "说明": "保证对中"},
        "定位销与模板": {"配合": "H7/m6", "类型": "过渡配合", "说明": "保证定位精度"},
    }

    # ==================== 精冲参数表 ====================
    FINE_BLANKING_PARAMS = {
        "齿圈压边力": "冲裁力 × 0.3-0.5",
        "反顶力": "冲裁力 × 0.1-0.2",
        "冲裁间隙(双边)": "0.5%-1.0%板厚",
        "冲裁速度": "5-50 mm/s",
        "凹模圆角": "0.01-0.03mm",
        "材料球化率要求": "≥90%",
        "断面光洁度": "Ra 0.8-1.6μm",
        "尺寸精度": "IT6-IT7",
        "适用材料厚度": "0.5-16mm",
    }

    # ==================== 模具寿命计算系数表 ====================
    DIE_LIFE_COEFFICIENTS = {
        "material_hardness_factor": {
            "软钢(<200HB)": 1.0,
            "中硬钢(200-300HB)": 0.7,
            "硬钢(>300HB)": 0.4,
            "不锈钢": 0.5,
            "铝合金": 1.5,
            "硅钢片": 0.6,
        },
        "clearance_quality_factor": {
            "普通间隙": 1.0,
            "精密间隙": 1.3,
            "高速精密": 1.5,
        },
        "punch_speed_factor": {
            "低速(<100spm)": 1.2,
            "中速(100-300spm)": 1.0,
            "高速(300-600spm)": 0.8,
            "超高速(>600spm)": 0.6,
        },
        "lubrication_factor": {
            "良好": 1.3,
            "一般": 1.0,
            "不足": 0.7,
            "无润滑": 0.5,
        },
        "surface_treatment_factor": {
            "无涂层": 1.0,
            "TiN涂层": 2.0,
            "TiCN涂层": 2.5,
            "TiAlN涂层": 3.0,
            "DLC涂层": 3.5,
            "TD处理": 4.0,
            "硬质合金": 5.0,
        },
    }

    # ==================== 冷却水路设计规范 ====================
    COOLING_CHANNEL_DESIGN = {
        "水孔直径": "φ6-φ12mm",
        "水孔间距": "30-50mm",
        "水孔距刃口距离": "15-25mm",
        "水孔距模板边缘": "≥10mm",
        "冷却水流量": "5-15 L/min",
        "冷却水温度": "15-25℃",
        "模具温度控制": "≤60℃（连续冲压）",
        "水孔布置方式": "串联或并联，并联优先",
        "密封方式": "O型密封圈或密封垫",
        "材质要求": "不锈钢管或铜管，防锈处理",
    }

    # ==================== 材料硬度换算表 ====================
    HARDNESS_CONVERSION = {
        # HRC: (HB, HV, 抗拉强度MPa近似值)
        70: (None, 1037, None),
        68: (None, 940, None),
        66: (None, 865, None),
        64: (None, 800, None),
        62: (None, 746, None),
        60: (None, 697, None),
        58: (None, 655, None),
        56: (None, 615, None),
        54: (None, 577, None),
        52: (None, 543, None),
        50: (None, 512, None),
        48: (None, 484, None),
        46: (None, 458, None),
        44: (None, 434, None),
        42: (None, 412, None),
        40: (None, 392, 1290),
        38: (None, 372, 1220),
        36: (None, 354, 1150),
        34: (None, 336, 1080),
        32: (None, 318, 1010),
        30: (None, 302, 950),
        28: (None, 286, 890),
        26: (None, 271, 835),
        24: (None, 257, 785),
        22: (None, 243, 735),
        20: (None, 230, 690),
    }

    # ==================== 螺纹底孔尺寸表（mm） ====================
    TAP_DRILL_SIZES = {
        "M3": {"pitch": 0.5, "drill": 2.5},
        "M4": {"pitch": 0.7, "drill": 3.3},
        "M5": {"pitch": 0.8, "drill": 4.2},
        "M6": {"pitch": 1.0, "drill": 5.0},
        "M8": {"pitch": 1.25, "drill": 6.8},
        "M10": {"pitch": 1.5, "drill": 8.5},
        "M12": {"pitch": 1.75, "drill": 10.2},
        "M14": {"pitch": 2.0, "drill": 12.0},
        "M16": {"pitch": 2.0, "drill": 14.0},
        "M18": {"pitch": 2.5, "drill": 15.5},
        "M20": {"pitch": 2.5, "drill": 17.5},
        "M22": {"pitch": 2.5, "drill": 19.5},
        "M24": {"pitch": 3.0, "drill": 21.0},
    }

    # ==================== 板料厚度公差标准（mm） ====================
    SHEET_THICKNESS_TOLERANCE = {
        # 厚度范围: (普通精度, 较高精度)
        "0.2-0.4": (0.04, 0.03),
        "0.4-0.6": (0.05, 0.04),
        "0.6-0.8": (0.06, 0.05),
        "0.8-1.0": (0.07, 0.05),
        "1.0-1.2": (0.08, 0.06),
        "1.2-1.5": (0.09, 0.07),
        "1.5-2.0": (0.11, 0.08),
        "2.0-2.5": (0.13, 0.10),
        "2.5-3.0": (0.15, 0.12),
        "3.0-4.0": (0.17, 0.14),
        "4.0-5.0": (0.20, 0.16),
        "5.0-6.0": (0.22, 0.18),
    }

    # ==================== 常用板料规格 ====================
    STANDARD_SHEET_SIZES = {
        "卷料宽度": [50, 60, 70, 80, 90, 100, 120, 150, 180, 200, 250, 300, 350, 400, 450, 500],
        "卷料内径": {"标准": 300, "可选": 500},  # mm
        "卷料外径": {"最大": 1200, "推荐": 1000},  # mm
        "板材规格": [
            "1000×2000mm", "1219×2438mm(4'×8')", "1250×2500mm",
            "1500×3000mm", "1524×3048mm(5'×10')", "2000×4000mm"
        ],
        "材料厚度范围": {
            "冷轧板(SPCC/SPCD)": "0.2-3.2mm",
            "热轧板(Q235)": "1.2-12mm",
            "不锈钢(SUS304)": "0.1-6.0mm",
            "铝合金(AL5052)": "0.3-6.0mm",
            "铜合金(C5191)": "0.05-2.0mm",
        },
    }

    # ==================== 生产批量与模具类型选择 ====================
    PRODUCTION_VOLUME_DIE_SELECTION = [
        {"batch": "试制/小批量(<1000件)", "die_type": "简易模具/3D打印模具", "material": "45#钢/铝合金", "life": "1千-5千次"},
        {"batch": "小批量(1000-1万件)", "die_type": "普通钢模", "material": "Cr12/Cr12MoV", "life": "5万-20万次"},
        {"batch": "中批量(1万-10万件)", "die_type": "标准级进模", "material": "SKD11/DC53", "life": "20万-100万次"},
        {"batch": "大批量(10万-100万件)", "die_type": "高寿命级进模", "material": "SKH51/ASP23+涂层", "life": "100万-500万次"},
        {"batch": "超大批量(>100万件)", "die_type": "硬质合金模具", "material": "YG8/YG15+涂层", "life": "500万-5000万次"},
    ]

    # ==================== 模具零件表面粗糙度标准 ====================
    SURFACE_ROUGHNESS_STANDARDS = {
        "凸模刃口": {"Ra": "0.2-0.4μm", "加工方法": "精磨/研磨"},
        "凹模刃口": {"Ra": "0.2-0.4μm", "加工方法": "精磨/研磨"},
        "导柱外圆": {"Ra": "0.1-0.2μm", "加工方法": "精磨/超精磨"},
        "导套内孔": {"Ra": "0.2-0.4μm", "加工方法": "精磨/珩磨"},
        "卸料板工作面": {"Ra": "0.8-1.6μm", "加工方法": "磨削"},
        "模板平面": {"Ra": "0.8-1.6μm", "加工方法": "磨削"},
        "模座底面": {"Ra": "1.6-3.2μm", "加工方法": "铣削/磨削"},
        "弯曲模工作型面": {"Ra": "0.4-0.8μm", "加工方法": "精磨/抛光"},
        "拉伸模工作型面": {"Ra": "0.2-0.4μm", "加工方法": "精磨/抛光"},
        "非配合面": {"Ra": "3.2-6.3μm", "加工方法": "铣削"},
    }

    # ==================== 模具零件倒角/圆角标准 ====================
    CHAMFER_STANDARDS = {
        "模板棱边倒角": "C1-C2（小型模具）或 C3-C5（大型模具）",
        "凸模非刃口棱边倒角": "C0.3-C0.5",
        "凹模刃口入口倒角": "C0.05-C0.1（防止啃刀）",
        "导柱导入端倒角": "15°-30° × 3-5mm",
        "导套导入端倒角": "15°-30° × 3-5mm",
        "螺钉孔口倒角": "C0.5-C1",
        "销孔口倒角": "C0.3-C0.5",
        "漏料孔出口倒角": "C1-C2",
        "冷却水道口倒角": "C0.5-C1",
        "应力集中处圆角": "R≥1mm（防止淬火开裂）",
    }

    # ==================== 废料滑出角度参考 ====================
    SCRAP_CHUTE_ANGLE = {
        "小型废料(<10mm)": {"角度": "25°-30°", "说明": "废料重量轻，需要较大角度"},
        "中型废料(10-30mm)": {"角度": "20°-25°", "说明": "一般废料尺寸"},
        "大型废料(>30mm)": {"角度": "15°-20°", "说明": "废料自重较大，角度可小"},
        "带油废料": {"角度": "30°-35°", "说明": "油膜粘附增加阻力"},
        "磁性材料废料": {"角度": "30°-40°", "说明": "磁性吸附增加阻力"},
        "漏料孔最小尺寸": {"说明": "至少比废料大1-2mm每边"},
        "漏料孔锥度": {"说明": "0.5°-2°（便于废料排出）"},
    }

    # ==================== 冲裁间隙与模具寿命关系 ====================
    CLEARANCE_LIFE_RELATION = [
        {"间隙范围": "偏小(3%-5%t)", "磨损速度": "较快", "寿命影响": "寿命降低30%-50%", "适用范围": "精密冲裁、薄料"},
        {"间隙范围": "正常(5%-8%t)", "磨损速度": "正常", "寿命影响": "基准寿命", "适用范围": "一般冲裁"},
        {"间隙范围": "偏大(8%-12%t)", "磨损速度": "正常", "寿命影响": "寿命提高10%-20%", "适用范围": "厚料、软料"},
        {"间隙范围": "过大(>12%t)", "磨损速度": "加快", "寿命影响": "寿命降低20%-40%", "适用范围": "不推荐"},
    ]

    # ==================== 级进模步距类型 ====================
    STEP_TYPES = {
        "等步距": "各工位步距相等，条料按固定步距送进，适合大多数级进模",
        "变步距": "不同工位有不同的步距，适合特殊排样需求",
        "拉料式": "利用拉伸工序的材料流动带动送料，适合拉伸级进模",
        "双侧刃定距": "条料两侧冲切定距缺口，粗定位+导正销精定位",
    }

    # ==================== 查询方法 ====================

    def get_k_factor(self, material_name: str, thickness: float = 1.0) -> float:
        """获取K因子

        Args:
            material_name: 材料名称（如 "SPCC"）
            thickness: 板厚 (mm)

        Returns:
            K因子值
        """
        # 先从 MATERIAL_DB 获取材料默认 k_factor
        from core.common_data import MATERIAL_DB
        if material_name in MATERIAL_DB:
            return MATERIAL_DB[material_name].get("k_factor", 0.35)

        # 回退到厚度表查找
        if thickness <= 0.5:
            key = "0.1-0.5"
        elif thickness <= 1.0:
            key = "0.5-1.0"
        elif thickness <= 2.0:
            key = "1.0-2.0"
        elif thickness <= 3.0:
            key = "2.0-3.0"
        elif thickness <= 5.0:
            key = "3.0-5.0"
        else:
            key = "5.0+"

        table = self.K_FACTOR_TABLE[key]
        ratios = sorted(table.keys())
        return table[ratios[0]]

    def get_punching_gap(self, material_type: str, thickness: float) -> float:
        """获取冲裁间隙（单边间隙，%板厚）

        Args:
            material_type: 材料类型
            thickness: 板厚 (mm)

        Returns:
            单边间隙百分比
        """
        if material_type not in self.PUNCHING_GAP:
            material_type = "碳钢"

        if thickness <= 0.5:
            key = "0.1-0.5"
        elif thickness <= 1.0:
            key = "0.5-1.0"
        elif thickness <= 2.0:
            key = "1.0-2.0"
        elif thickness <= 3.0:
            key = "2.0-3.0"
        elif thickness <= 5.0:
            key = "3.0-5.0"
        else:
            key = "5.0+"

        return self.PUNCHING_GAP[material_type][key]

    def get_draw_coefficient(self, material_type: str, draw_stage: int = 1) -> float:
        """获取拉伸系数

        Args:
            material_type: 材料类型
            draw_stage: 拉伸次数 (1-4)

        Returns:
            拉伸系数
        """
        if material_type not in self.DRAW_COEFFICIENTS:
            material_type = "碳钢"
        idx = min(draw_stage - 1, 3)
        return self.DRAW_COEFFICIENTS[material_type][idx]

    def get_die_radius(self, thickness: float, blank_diameter: float) -> tuple:
        """获取凹模圆角推荐值"""
        rel_thickness = thickness / blank_diameter * 100 if blank_diameter > 0 else 0

        if rel_thickness <= 0.3:
            key = "0.1-0.3"
        elif rel_thickness <= 0.6:
            key = "0.3-0.6"
        elif rel_thickness <= 1.0:
            key = "0.6-1.0"
        elif rel_thickness <= 2.0:
            key = "1.0-2.0"
        else:
            key = "2.0+"

        return self.DIE_RADIUS_RECOMMENDATIONS[key]

    def get_die_steel(self, steel_name: str) -> dict:
        """获取模具钢信息"""
        for steel in self.DIE_STEELS:
            if steel["name"] == steel_name or steel["equivalent"] == steel_name:
                return steel
        return {}

    def get_tolerance(self, it_grade: str, nominal_size: float) -> float:
        """获取公差值

        Args:
            it_grade: IT等级
            nominal_size: 公称尺寸 (mm)

        Returns:
            公差值 (mm)
        """
        if it_grade not in self.TOLERANCE_TABLE:
            return 0.0

        table = self.TOLERANCE_TABLE[it_grade]
        sizes = sorted(table.keys())
        for s in sizes:
            if nominal_size <= s:
                return table[s]
        return table[sizes[-1]]

    def get_layout_types(self) -> list:
        return self.LAYOUT_TYPES

    def get_notch_types(self) -> list:
        return self.NOTCH_TYPES

    def get_carrier_types(self) -> list:
        return self.CARRIER_TYPES

    def get_progressive_die_types(self) -> list:
        return self.PROGRESSIVE_DIE_TYPES

    def get_idle_station_rules(self) -> list:
        return self.IDLE_STATION_RULES

    def get_pilot_hole_rules(self) -> dict:
        return self.PILOT_HOLE_RULES

    def get_standard_parts(self, part_type: str = None) -> dict:
        if part_type:
            return self.STANDARD_PARTS.get(part_type, {})
        return self.STANDARD_PARTS

    def get_bend_force_formula(self, bend_type: str = "V_bend") -> dict:
        return self.BEND_FORCE_FORMULAS.get(bend_type, {})

    def get_press_params(self) -> dict:
        return self.PRESS_SELECTION_PARAMS

    def get_burring_coefficient(self, material_type: str) -> tuple:
        """获取翻边系数"""
        return self.BURRING_COEFFICIENTS.get(material_type, self.BURRING_COEFFICIENTS["低碳钢"])

    def get_necking_coefficient(self, material_type: str, stage: int = 1) -> float:
        """获取缩口系数"""
        coeffs = self.NECKING_COEFFICIENTS.get(material_type, self.NECKING_COEFFICIENTS["低碳钢"])
        return coeffs[min(stage - 1, len(coeffs) - 1)]

    def get_springback_angle(self, material_type: str, r_t_ratio: float) -> float:
        """获取弯曲回弹角度"""
        table = self.SPRINGBACK_ANGLE_TABLE.get(material_type)
        if not table:
            return 2.0
        r_t_keys = sorted([float(k.replace("R/t_", "")) for k in table if k.startswith("R/t_")])
        if not r_t_keys:
            return 2.0
        closest = min(r_t_keys, key=lambda x: abs(x - r_t_ratio))
        return table.get(f"R/t_{closest}", 2.0)

    def get_force_coefficient(self, coeff_type: str, material_or_thickness: str) -> float:
        """获取力系数（卸料力/推件力/顶件力）"""
        table = self.FORCE_COEFFICIENTS.get(coeff_type, {})
        if not table:
            return 0.05
        if material_or_thickness in table:
            return table[material_or_thickness]
        # 查找最接近的匹配
        for key, val in table.items():
            if material_or_thickness in key:
                return val
        return 0.05

    def get_shear_strength(self, material: str, state: str = "soft") -> float:
        """获取材料抗剪强度"""
        mat = self.SHEAR_STRENGTH_TABLE.get(material, {})
        return mat.get(state, 300)

    def get_min_bend_radius(self, material_type: str, state: str = "硬态") -> float:
        """获取最小弯曲半径（t的倍数）"""
        mat = self.MIN_BEND_RADIUS_TABLE.get(material_type, {})
        return mat.get(state, 1.5)

    def get_bridge_and_edge(self, thickness: float) -> dict:
        """获取搭边值和边缘余量"""
        thicknesses = sorted(self.BRIDGE_AND_EDGE_TABLE.keys())
        closest = min(thicknesses, key=lambda x: abs(x - thickness))
        return self.BRIDGE_AND_EDGE_TABLE.get(closest, {"between": 2.0, "edge": 2.5})

    def get_punching_speed(self, thickness: float, speed_type: str = "普通冲裁") -> str:
        """获取冲裁速度参考"""
        if thickness <= 0.5:
            key = "t≤0.5mm"
        elif thickness <= 1.0:
            key = "0.5<t≤1.0mm"
        elif thickness <= 2.0:
            key = "1.0<t≤2.0mm"
        elif thickness <= 3.0:
            key = "2.0<t≤3.0mm"
        elif thickness <= 5.0:
            key = "3.0<t≤5.0mm"
        else:
            key = "t>5.0mm"
        return self.PUNCHING_SPEED_TABLE.get(key, {}).get(speed_type, "100-200")

    def get_lubrication_recommendation(self, material_type: str) -> dict:
        """获取润滑方案推荐"""
        for item in self.LUBRICATION_TABLE:
            if material_type in item["material"]:
                return item
        return self.LUBRICATION_TABLE[0]

    def get_die_fit_tolerance(self, part_pair: str = None) -> dict:
        """获取模具零件配合公差"""
        if part_pair:
            return self.DIE_FIT_TOLERANCE.get(part_pair, {})
        return self.DIE_FIT_TOLERANCE

    def get_fine_blanking_params(self) -> dict:
        """获取精冲参数"""
        return self.FINE_BLANKING_PARAMS

    def get_die_life_coefficient(self, factor_type: str, condition: str) -> float:
        """获取模具寿命计算系数"""
        table = self.DIE_LIFE_COEFFICIENTS.get(factor_type, {})
        return table.get(condition, 1.0)

    def get_cooling_channel_design(self) -> dict:
        """获取冷却水路设计规范"""
        return self.COOLING_CHANNEL_DESIGN

    def get_blank_holder_condition(self, thickness: float, blank_diameter: float) -> dict:
        rel = thickness / blank_diameter * 100 if blank_diameter > 0 else 0
        if rel <= 1.5:
            return {"need_blank_holder": True, "condition": f"t/D×100={rel:.1f} ≤ 1.5"}
        elif rel < 2.0:
            return {"need_blank_holder": "optional", "condition": f"1.5 < t/D×100={rel:.1f} < 2.0"}
        else:
            return {"need_blank_holder": False, "condition": f"t/D×100={rel:.1f} ≥ 2.0"}

    def get_hardness_conversion(self, hrc: int) -> dict:
        """获取硬度换算值（HRC→HB/HV/抗拉强度）"""
        hrc = round(hrc / 2) * 2  # 取最近的偶数
        hrc = max(20, min(70, hrc))
        return self.HARDNESS_CONVERSION.get(hrc, {})

    def get_tap_drill_size(self, thread_size: str) -> dict:
        """获取螺纹底孔尺寸"""
        return self.TAP_DRILL_SIZES.get(thread_size, {})

    def get_sheet_thickness_tolerance(self, thickness: float, precision: str = "普通精度") -> float:
        """获取板料厚度公差"""
        ranges = [
            (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.0),
            (1.0, 1.2), (1.2, 1.5), (1.5, 2.0), (2.0, 2.5),
            (2.5, 3.0), (3.0, 4.0), (4.0, 5.0), (5.0, 6.0),
        ]
        for (low, high) in ranges:
            if low <= thickness < high:
                key = f"{low}-{high}"
                vals = self.SHEET_THICKNESS_TOLERANCE.get(key, (0.1, 0.08))
                return vals[1] if precision == "较高精度" else vals[0]
        return 0.2

    def get_standard_sheet_sizes(self) -> dict:
        """获取常用板料规格"""
        return self.STANDARD_SHEET_SIZES

    def get_production_volume_die_selection(self) -> list:
        """获取生产批量与模具类型选择"""
        return self.PRODUCTION_VOLUME_DIE_SELECTION

    def get_surface_roughness_standards(self) -> dict:
        """获取模具零件表面粗糙度标准"""
        return self.SURFACE_ROUGHNESS_STANDARDS

    def get_chamfer_standards(self) -> dict:
        """获取模具零件倒角/圆角标准"""
        return self.CHAMFER_STANDARDS

    def get_scrap_chute_angle(self, scrap_size: str = None) -> dict:
        """获取废料滑出角度参考"""
        if scrap_size:
            return self.SCRAP_CHUTE_ANGLE.get(scrap_size, {})
        return self.SCRAP_CHUTE_ANGLE

    def get_clearance_life_relation(self) -> list:
        """获取冲裁间隙与模具寿命关系"""
        return self.CLEARANCE_LIFE_RELATION

    def get_step_types(self) -> dict:
        """获取级进模步距类型"""
        return self.STEP_TYPES

    def get_z_bend_factor(self, thickness: float, z_height: float) -> float:
        """获取Z折弯系数"""
        apprx_thickness = min(self.Z_BEND_FACTORS.keys(),
                              key=lambda x: abs(x - thickness))
        table = self.Z_BEND_FACTORS[apprx_thickness]
        heights = sorted(table.keys())
        for h in heights:
            if z_height <= h:
                return table[h]
        return table[heights[-1]]