"""
小家具专用高速冲压端子选型与设计手册 v1.0
纯数据模块，无 GUI 依赖。

数据来源：《小家具专用高速冲压端子选型与设计手册.md》
适用领域：智能电动家具、升降桌、功能沙发、按摩椅、电动床等

内容覆盖：
    1. 7 大系列端子全名录（110/187/205/250/312/375/辅助）
    2. 各系列设计要点（关键尺寸/公差/结构）
    3. 高速冲压料带排版图与设计参数（4 套排版）
    4. 特殊端子结构设计说明（双线并联/防水热缩/Y 型快接）
    5. 模具材料与热处理建议
    6. 端子与护套/电机装配示意
    7. 全系列完整 BOM 物料清单
    8. 智能小家具系统级连接拓扑
    9. 压接质量标准与常见问题
"""

from typing import Any

# ==============================================================================
# 一、手册元信息
# ==============================================================================

HANDBOOK_META = {
    "version": "V1.0",
    "title": "小家具专用高速冲压端子选型与设计手册",
    "applicable_fields": [
        "智能电动家具",
        "升降桌",
        "功能沙发",
        "按摩椅",
        "电动床",
        "智能床头柜",
        "电动茶几",
        "户外遮阳家具",
    ],
    "chapters": [
        "全系列端子详细名称、规格与功能应用",
        "各系列端子详细设计要点",
        "高速冲压料带排版图与设计参数",
        "特殊端子结构设计说明",
        "模具材料与热处理建议",
        "端子与护套/电机装配示意图描述",
        "全系列端子完整 BOM 物料清单",
        "智能小家具系统级连接拓扑",
        "附录：压接质量标准与常见问题",
    ],
}


# ==============================================================================
# 二、7 大系列端子全名录（第一章）
# ==============================================================================

FURNITURE_TERMINAL_SERIES = [
    # ---------------- 110 系列 ----------------
    {
        "id": "110",
        "name": "110 系列",
        "subtitle": "微电流信号与传感器",
        "insert_width_mm": 2.8,
        "wire_range_mm2": "0.3~0.5",
        "rated_current_a": 3,
        "application_scope": "传感器、微动开关、信号线",
        "drawings": [
            {
                "name": "110直插公端",
                "filename": "110-直插公端.svg",
                "url": "/static/images/terminal_drawings/110-直插公端.svg",
                "type": "male",
                "description": "2.8mm插片，PVC预绝缘(红)，微电流信号传输",
            },
            {
                "name": "110插簧母端",
                "filename": "110-插簧母端.svg",
                "url": "/static/images/terminal_drawings/110-插簧母端.svg",
                "type": "female",
                "description": "双弧形弹性片，低插拔力，PVC预绝缘",
            },
            {
                "name": "110锁扣公端",
                "filename": "110-锁扣公端.svg",
                "url": "/static/images/terminal_drawings/110-锁扣公端.svg",
                "type": "male_lock",
                "description": "锁扣凸台高0.2mm，防振动松脱，磷铜镀银",
            },
        ],
        "terminals": [
            {
                "name": "小家具专用 110 直插公端",
                "wire_range": "0.3-0.5",
                "material": "磷铜镀锡",
                "insulation": "裸端/预绝缘PVC(红)",
                "rated_current": "3A",
                "purpose": "与母端对插传输微电流信号",
                "typical_app": "防夹传感器、限位开关",
            },
            {
                "name": "小家具专用 110 旗形直插公端",
                "wire_range": "0.3-0.5",
                "material": "磷铜镀锡",
                "insulation": "预绝缘PVC",
                "rated_current": "3A",
                "purpose": "90°出线，适应扁平空间",
                "typical_app": "手控器PCB到按键连接",
            },
            {
                "name": "小家具专用 110 锁扣公端",
                "wire_range": "0.3-0.5",
                "material": "磷铜镀银",
                "insulation": "裸端（配微型锁扣护套）",
                "rated_current": "3A",
                "purpose": "防振动松脱",
                "typical_app": "按摩椅振动电机霍尔反馈线",
            },
            {
                "name": "小家具专用 110 插簧母端",
                "wire_range": "0.3-0.5",
                "material": "磷铜镀锡",
                "insulation": "裸端",
                "rated_current": "3A",
                "purpose": "接收公端插片",
                "typical_app": "控制盒内传感器端口",
            },
            {
                "name": "小家具专用 110 预绝缘插簧母端",
                "wire_range": "0.3-0.5",
                "material": "磷铜镀锡",
                "insulation": "PVC红色/透明",
                "rated_current": "3A",
                "purpose": "预绝缘防短路",
                "typical_app": "杯架氛围灯信号线",
            },
            {
                "name": "小家具专用 110 防水热缩插簧母端",
                "wire_range": "0.3-0.5",
                "material": "黄铜镀锡",
                "insulation": "黑色带胶热缩管",
                "rated_current": "3A",
                "purpose": "户外潮湿环境防水密封",
                "typical_app": "户外遮阳棚传感器",
            },
            {
                "name": "小家具专用 110 双并直插公端",
                "wire_range": "2×0.2-0.3",
                "material": "磷铜镀锡",
                "insulation": "裸端",
                "rated_current": "3A",
                "purpose": "信号一分二",
                "typical_app": "遇阻回退传感器并联",
            },
        ],
    },
    # ---------------- 187 系列 ----------------
    {
        "id": "187",
        "name": "187 系列",
        "subtitle": "中小电流信号与辅助电源",
        "insert_width_mm": 4.75,
        "wire_range_mm2": "0.5~1.5",
        "rated_current_a": "8-10",
        "application_scope": "控制面板、继电器、USB充电、小电机",
        "drawings": [
            {
                "name": "187带肩定位直插公端",
                "filename": "187-带肩直插公端.svg",
                "url": "/static/images/terminal_drawings/187-带肩直插公端.svg",
                "type": "male_shoulder",
                "description": "4.75mm插片，带定位肩，控制插入深度，黄铜镀锡",
            },
            {
                "name": "187全绝缘插簧母端",
                "filename": "187-全绝缘母端.svg",
                "url": "/static/images/terminal_drawings/187-全绝缘母端.svg",
                "type": "female_full_insulation",
                "description": "尼龙66全包覆，手指安全，耐温125℃",
            },
            {
                "name": "187旗形直插公端",
                "filename": "187-旗形公端.svg",
                "url": "/static/images/terminal_drawings/187-旗形公端.svg",
                "type": "male_flag",
                "description": "90°出线，适应扁平空间，内角R0.6折弯",
            },
        ],
        "terminals": [
            {
                "name": "小家具专用 187 直插公端",
                "wire_range": "0.5-1.0",
                "material": "黄铜镀锡/磷铜镀银",
                "insulation": "裸端/预绝缘PVC(红/蓝)",
                "rated_current": "8-10A",
                "purpose": "中小电流电源和信号传输",
                "typical_app": "USB充电模块输入、气阀控制",
            },
            {
                "name": "小家具专用 187 锁扣公端",
                "wire_range": "0.5-1.0",
                "material": "磷铜镀银",
                "insulation": "裸端",
                "rated_current": "10A",
                "purpose": "振动环境防松脱",
                "typical_app": "按摩椅敲击电机供电",
            },
            {
                "name": "小家具专用 187 带肩定位直插公端",
                "wire_range": "0.5-1.5",
                "material": "黄铜镀锡",
                "insulation": "裸端",
                "rated_current": "10A",
                "purpose": "定位肩控制插入深度",
                "typical_app": "控制盒输出端口",
            },
            {
                "name": "小家具专用 187 旗形直插公端",
                "wire_range": "0.3-0.5",
                "material": "磷铜镀锡",
                "insulation": "预绝缘PVC",
                "rated_current": "8A",
                "purpose": "90°出线，降高度",
                "typical_app": "超薄电动茶几PCB输出",
            },
            {
                "name": "小家具专用 187 插簧母端（裸端）",
                "wire_range": "0.5-1.0",
                "material": "黄铜镀锡",
                "insulation": "无",
                "rated_current": "10A",
                "purpose": "配护套使用",
                "typical_app": "主线束转接",
            },
            {
                "name": "小家具专用 187 预绝缘插簧母端",
                "wire_range": "0.5-1.5",
                "material": "黄铜镀锡",
                "insulation": "PVC红/蓝, 尼龙黑",
                "rated_current": "10A",
                "purpose": "免护套快接",
                "typical_app": "侧板按键控制线",
            },
            {
                "name": "小家具专用 187 全绝缘插簧母端",
                "wire_range": "0.5-1.0",
                "material": "黄铜镀锡",
                "insulation": "尼龙66全包覆",
                "rated_current": "10A",
                "purpose": "手指安全",
                "typical_app": "床底外露灯带接头",
            },
            {
                "name": "小家具专用 187 旗形插簧母端",
                "wire_range": "0.5-1.0",
                "material": "黄铜镀锡",
                "insulation": "PVC预绝缘",
                "rated_current": "10A",
                "purpose": "薄型空间母端",
                "typical_app": "按摩椅扶手触摸按键",
            },
            {
                "name": "小家具专用 187 双线并联插簧母端",
                "wire_range": "2×0.3-0.5",
                "material": "黄铜镀锡",
                "insulation": "PVC预绝缘",
                "rated_current": "10A",
                "purpose": "一进两出",
                "typical_app": "镜柜除雾膜并联",
            },
            {
                "name": "小家具专用 187 快接对插套件",
                "wire_range": "0.5-1.0",
                "material": "公母组合",
                "insulation": "含胶壳",
                "rated_current": "10A",
                "purpose": "预装连接器快速插拔",
                "typical_app": "老人椅备用电源接口",
            },
        ],
    },
    # ---------------- 205 系列 ----------------
    {
        "id": "205",
        "name": "205 系列",
        "subtitle": "欧规辅助电源",
        "insert_width_mm": 5.2,
        "wire_range_mm2": "0.5~1.5",
        "rated_current_a": 12,
        "application_scope": "适配部分欧规护套，用于出口小家电",
        "drawings": [
            {
                "name": "205直插公端",
                "filename": "205-直插公端.svg",
                "url": "/static/images/terminal_drawings/205-直插公端.svg",
                "type": "male",
                "description": "5.2mm欧规插片，黄铜镀锡，适配欧规5.2mm护套",
            },
        ],
        "terminals": [
            {
                "name": "小家具专用 205 直插公端",
                "wire_range": "0.5-1.5",
                "material": "黄铜镀锡",
                "insulation": "裸端/预绝缘",
                "rated_current": "12A",
                "purpose": "欧规5.2mm护套连接",
                "typical_app": "出口欧洲升降桌控制盒",
            },
            {
                "name": "小家具专用 205 预绝缘插簧母端",
                "wire_range": "0.5-1.5",
                "material": "黄铜镀锡",
                "insulation": "PVC红/蓝",
                "rated_current": "12A",
                "purpose": "与205公端匹配",
                "typical_app": "德规智能床头柜插座模块",
            },
        ],
    },
    # ---------------- 250 系列（核心） ----------------
    {
        "id": "250",
        "name": "250 系列（核心）",
        "subtitle": "主力电源与电机驱动",
        "insert_width_mm": 6.35,
        "wire_range_mm2": "0.5~4.0",
        "rated_current_a": "15-20",
        "application_scope": "最核心系列，线径0.5~4.0mm²，全覆盖",
        "drawings": [
            {
                "name": "250带肩锁扣公端",
                "filename": "250-带肩锁扣公端.svg",
                "url": "/static/images/terminal_drawings/250-带肩锁扣公端.svg",
                "type": "male_lock_shoulder",
                "description": "6.35mm插片，带定位肩+锁扣凸台，磷铜镀银，限位+锁止双重保障",
            },
            {
                "name": "250带锁扣插簧母端",
                "filename": "250-锁扣母端.svg",
                "url": "/static/images/terminal_drawings/250-锁扣母端.svg",
                "type": "female_lock",
                "description": "内壁锁孔防脱，磷铜镀银，尼龙预绝缘，20A大电流",
            },
            {
                "name": "250旗形锁扣公端",
                "filename": "250-旗形锁扣公端.svg",
                "url": "/static/images/terminal_drawings/250-旗形锁扣公端.svg",
                "type": "male_flag_lock",
                "description": "90°出线+锁扣，适应狭小空间，内角R0.8折弯",
            },
            {
                "name": "250防水热缩插簧母端",
                "filename": "250-防水热缩母端.svg",
                "url": "/static/images/terminal_drawings/250-防水热缩母端.svg",
                "type": "female_waterproof",
                "description": "双壁带胶热缩管，IP67防水防潮，户外潮湿环境适用",
            },
            {
                "name": "250一分二Y型快接端子",
                "filename": "250-Y型一分二快接.svg",
                "url": "/static/images/terminal_drawings/250-Y型一分二快接.svg",
                "type": "y_split",
                "description": "一体冲压铜带，一公进两母出，无转接电阻，电源分支专用",
            },
        ],
        "sub_groups": {
            "male": {
                "label": "公端（插片/插头）",
                "terminals": [
                    {
                        "name": "小家具专用 250 直插公端（无锁）",
                        "wire_range": "0.5-2.5",
                        "material": "黄铜镀锡",
                        "insulation": "裸端/预绝缘红蓝黄",
                        "rated_current": "15-20A",
                        "purpose": "通用电源插片",
                        "typical_app": "沙发电源主线、变压器输出",
                    },
                    {
                        "name": "小家具专用 250 锁扣公端",
                        "wire_range": "1.0-2.5",
                        "material": "磷铜镀银",
                        "insulation": "裸端或尼龙预绝缘",
                        "rated_current": "20A",
                        "purpose": "带倒钩锁止，防脱",
                        "typical_app": "推杆电机快接",
                    },
                    {
                        "name": "小家具专用 250 带肩定位直插公端",
                        "wire_range": "0.5-1.5",
                        "material": "黄铜镀锡",
                        "insulation": "裸端",
                        "rated_current": "15A",
                        "purpose": "定位肩限深",
                        "typical_app": "穿板安装输出插片",
                    },
                    {
                        "name": "小家具专用 250 带肩定位锁扣公端",
                        "wire_range": "1.5-2.5",
                        "material": "磷铜镀银",
                        "insulation": "裸端",
                        "rated_current": "20A",
                        "purpose": "限位+锁止双重保障",
                        "typical_app": "按摩椅主控板输出",
                    },
                    {
                        "name": "小家具专用 250 长脚直插公端",
                        "wire_range": "0.5-1.5",
                        "material": "黄铜镀锡",
                        "insulation": "裸端/预绝缘",
                        "rated_current": "15A",
                        "purpose": "插片加长3mm",
                        "typical_app": "厚面板USB模块",
                    },
                    {
                        "name": "小家具专用 250 旗形直插公端",
                        "wire_range": "0.5-1.5",
                        "material": "黄铜镀锡",
                        "insulation": "预绝缘PVC",
                        "rated_current": "15A",
                        "purpose": "90°出线",
                        "typical_app": "升降桌腿内部狭小空间",
                    },
                    {
                        "name": "小家具专用 250 旗形锁扣公端",
                        "wire_range": "1.0-2.5",
                        "material": "磷铜镀银",
                        "insulation": "预绝缘尼龙",
                        "rated_current": "20A",
                        "purpose": "旗形+锁扣",
                        "typical_app": "沙发铁架内按摩马达",
                    },
                    {
                        "name": "小家具专用 250 双并直插公端",
                        "wire_range": "2×0.5-1.0",
                        "material": "黄铜镀锡",
                        "insulation": "裸端",
                        "rated_current": "15A",
                        "purpose": "电源一分二",
                        "typical_app": "双驱动器并联",
                    },
                    {
                        "name": "小家具专用 250 串联直插公端",
                        "wire_range": "1.0-1.5",
                        "material": "黄铜镀锡",
                        "insulation": "裸端",
                        "rated_current": "15A",
                        "purpose": "线束串联延伸",
                        "typical_app": "灯带多段连接",
                    },
                    {
                        "name": "小家具专用 250 电机引出线专用直插公端",
                        "wire_range": "0.75",
                        "material": "磷铜镀银",
                        "insulation": "裸端",
                        "rated_current": "20A",
                        "purpose": "高导电高弹性，预压接",
                        "typical_app": "推杆电机、沙发单电机引出线",
                    },
                ],
            },
            "female": {
                "label": "母端（插簧/插套）",
                "terminals": [
                    {
                        "name": "小家具专用 250 插簧母端（裸端）",
                        "wire_range": "0.5-2.5",
                        "material": "黄铜镀锡/磷铜镀银",
                        "insulation": "无",
                        "rated_current": "15-20A",
                        "purpose": "标准母端",
                        "typical_app": "线束厂主线束",
                    },
                    {
                        "name": "小家具专用 250 预绝缘插簧母端 (PVC)",
                        "wire_range": "0.5-1.5(红)/1.5-2.5(蓝)",
                        "material": "黄铜镀锡",
                        "insulation": "PVC",
                        "rated_current": "15-20A",
                        "purpose": "自带绝缘",
                        "typical_app": "电动床驱动器主线",
                    },
                    {
                        "name": "小家具专用 250 预绝缘插簧母端 (尼龙)",
                        "wire_range": "1.5-2.5",
                        "material": "黄铜镀锡",
                        "insulation": "尼龙66黑/蓝",
                        "rated_current": "20A",
                        "purpose": "耐温125℃",
                        "typical_app": "按摩马达供电",
                    },
                    {
                        "name": "小家具专用 250 全绝缘插簧母端",
                        "wire_range": "0.5-2.5",
                        "material": "黄铜镀锡",
                        "insulation": "尼龙全包覆",
                        "rated_current": "20A",
                        "purpose": "完全绝缘安全",
                        "typical_app": "床底灯带、柜内灯",
                    },
                    {
                        "name": "小家具专用 250 带锁扣插簧母端",
                        "wire_range": "1.0-2.5",
                        "material": "磷铜镀银",
                        "insulation": "裸端/尼龙预绝缘",
                        "rated_current": "20A",
                        "purpose": "内壁锁孔防脱",
                        "typical_app": "沙发与电源盒防脱快接",
                    },
                    {
                        "name": "小家具专用 250 旗形插簧母端",
                        "wire_range": "0.5-1.5",
                        "material": "黄铜镀锡",
                        "insulation": "PVC预绝缘",
                        "rated_current": "15A",
                        "purpose": "90°出线母端",
                        "typical_app": "电动茶几薄型电机",
                    },
                    {
                        "name": "小家具专用 250 防水热缩插簧母端",
                        "wire_range": "1.0-2.5",
                        "material": "黄铜镀锡",
                        "insulation": "黑热缩管",
                        "rated_current": "20A",
                        "purpose": "防水防潮IP67",
                        "typical_app": "户外电动遮阳帘",
                    },
                    {
                        "name": "小家具专用 250 双线并联插簧母端",
                        "wire_range": "2×0.5-1.0",
                        "material": "黄铜镀锡",
                        "insulation": "PVC预绝缘",
                        "rated_current": "15A",
                        "purpose": "一进两出",
                        "typical_app": "LED氛围灯一分二",
                    },
                ],
            },
            "combo": {
                "label": "组合与特殊类",
                "terminals": [
                    {
                        "name": "小家具专用 250 快接对插套件",
                        "wire_range": "—",
                        "material": "—",
                        "insulation": "含公母护套，预装端子",
                        "rated_current": "—",
                        "purpose": "快速可靠线束对接",
                        "typical_app": "沙发电机中间连接器",
                    },
                    {
                        "name": "小家具专用 250 带锁快接套组",
                        "wire_range": "—",
                        "material": "—",
                        "insulation": "公母均带锁扣，机械锁死",
                        "rated_current": "—",
                        "purpose": "高可靠免工具锁定",
                        "typical_app": "升降桌控制盒电源输入",
                    },
                    {
                        "name": "小家具专用 250 线对线对接连接器端子",
                        "wire_range": "—",
                        "material": "—",
                        "insulation": "两端母端或公母一体",
                        "rated_current": "—",
                        "purpose": "线路延长",
                        "typical_app": "按摩椅加长电源线",
                    },
                    {
                        "name": "小家具专用 250 一分二 Y型快接端子",
                        "wire_range": "—",
                        "material": "—",
                        "insulation": "一公头分两母头",
                        "rated_current": "—",
                        "purpose": "电源分支",
                        "typical_app": "电动床一电源口供两驱动器",
                    },
                    {
                        "name": "小家具专用 250 一分三 Y型快接端子",
                        "wire_range": "—",
                        "material": "—",
                        "insulation": "一公头分三母头",
                        "rated_current": "—",
                        "purpose": "电源分支",
                        "typical_app": "沙发三马达并联",
                    },
                    {
                        "name": "小家具专用 250 PCB焊接插片",
                        "wire_range": "—",
                        "material": "—",
                        "insulation": "直插公端，焊接针",
                        "rated_current": "—",
                        "purpose": "板到线连接",
                        "typical_app": "控制板电源输出",
                    },
                    {
                        "name": "小家具专用 250 接地片组件",
                        "wire_range": "—",
                        "material": "—",
                        "insulation": "250母端黄绿双色接地片",
                        "rated_current": "—",
                        "purpose": "等电位接地",
                        "typical_app": "沙发金属框架接地",
                    },
                ],
            },
        },
    },
    # ---------------- 312 系列 ----------------
    {
        "id": "312",
        "name": "312 系列",
        "subtitle": "大电流主干供电",
        "insert_width_mm": 7.92,
        "wire_range_mm2": "2.5~6.0",
        "rated_current_a": "30-40",
        "application_scope": "线径2.5~6.0mm²，30-40A",
        "drawings": [
            {
                "name": "312锁扣公端",
                "filename": "312-锁扣公端.svg",
                "url": "/static/images/terminal_drawings/312-锁扣公端.svg",
                "type": "male_lock",
                "description": "7.92mm大电流插片，带定位肩+锁扣，磷铜镀银，35A大电流",
            },
        ],
        "terminals": [
            {
                "name": "小家具专用 312 直插公端",
                "wire_range": "2.5-4.0",
                "material": "黄铜镀锡",
                "insulation": "裸端/预绝缘",
                "rated_current": "30A",
                "purpose": "大电流干线",
                "typical_app": "多功能电动床总电源适配器输出",
            },
            {
                "name": "小家具专用 312 锁扣公端",
                "wire_range": "4.0-6.0",
                "material": "磷铜镀银",
                "insulation": "裸端",
                "rated_current": "35A",
                "purpose": "大电流锁止",
                "typical_app": "按摩椅整机电源总线",
            },
            {
                "name": "小家具专用 312 预绝缘插簧母端",
                "wire_range": "2.5-4.0(蓝)/4.0-6.0(黄)",
                "material": "黄铜镀锡",
                "insulation": "PVC",
                "rated_current": "30-35A",
                "purpose": "对应公端",
                "typical_app": "升降桌多电机集线盒输入端",
            },
            {
                "name": "小家具专用 312 全绝缘插簧母端",
                "wire_range": "4.0-6.0",
                "material": "黄铜镀锡",
                "insulation": "尼龙全包覆",
                "rated_current": "35A",
                "purpose": "安全大电流",
                "typical_app": "家庭影院座椅总电源",
            },
        ],
    },
    # ---------------- 375 系列 ----------------
    {
        "id": "375",
        "name": "375 系列",
        "subtitle": "超大电流总电源",
        "insert_width_mm": 9.5,
        "wire_range_mm2": "4.0~10.0",
        "rated_current_a": "40-60",
        "application_scope": "线径4.0~10.0mm²，40-60A",
        "drawings": [
            {
                "name": "375插簧母端",
                "filename": "375-插簧母端.svg",
                "url": "/static/images/terminal_drawings/375-插簧母端.svg",
                "type": "female",
                "description": "9.5mm超大电流母端，磷铜镀银，双弹片接触，50A大电流",
            },
        ],
        "terminals": [
            {
                "name": "小家具专用 375 直插公端",
                "wire_range": "4.0-6.0",
                "material": "黄铜镀锡",
                "insulation": "裸端/预绝缘",
                "rated_current": "45-50A",
                "purpose": "超大电流入口",
                "typical_app": "电动按摩椅总电源输入口",
            },
            {
                "name": "小家具专用 375 插簧母端",
                "wire_range": "4.0-10.0",
                "material": "磷铜镀银",
                "insulation": "裸端/预绝缘",
                "rated_current": "50A",
                "purpose": "电池包或电源总线",
                "typical_app": "户外储能家具锂电池放电接口",
            },
            {
                "name": "小家具专用 375 防水热缩插簧母端",
                "wire_range": "6.0-10.0",
                "material": "黄铜镀锡",
                "insulation": "黑热缩管",
                "rated_current": "50A",
                "purpose": "户外大电流防水",
                "typical_app": "电动房车家具外部扩展口",
            },
        ],
    },
    # ---------------- 辅助类端子 ----------------
    {
        "id": "auxiliary",
        "name": "辅助类端子",
        "subtitle": "接地/端子排等非插接系列",
        "insert_width_mm": None,
        "wire_range_mm2": "0.5~4.0",
        "rated_current_a": "—",
        "application_scope": "不属插接系列，用于接地、端子排等",
        "drawings": [
            {
                "name": "OT环形端子 M4",
                "filename": "OT-环形端子-M4.svg",
                "url": "/static/images/terminal_drawings/OT-环形端子-M4.svg",
                "type": "ot_ring",
                "description": "黄绿双色PVC绝缘，黄铜镀锡，螺钉固定接地用",
            },
            {
                "name": "U型开口叉形端子 M4",
                "filename": "U型-叉形端子-M4.svg",
                "url": "/static/images/terminal_drawings/U型-叉形端子-M4.svg",
                "type": "u_fork",
                "description": "U型开口设计，快速接线，控制板接线排/接地排用",
            },
            {
                "name": "管型预绝缘端子",
                "filename": "管型-预绝缘端子.svg",
                "url": "/static/images/terminal_drawings/管型-预绝缘端子.svg",
                "type": "tube",
                "description": "紫铜镀锡，多股线束紧插入排，PVC绝缘护套",
            },
        ],
        "terminals": [
            {
                "name": "小家具专用 OT 环形端子 M3/M4/M5",
                "wire_range": "0.5-4.0",
                "material": "黄铜镀锡",
                "insulation": "黄绿双色PVC",
                "rated_current": "—",
                "purpose": "螺钉固定接地",
                "typical_app": "金属框架接地桩",
            },
            {
                "name": "小家具专用 U 型开口叉形端子 M3/M4",
                "wire_range": "1.0-2.5",
                "material": "黄铜镀锡",
                "insulation": "黄绿/红色PVC",
                "rated_current": "—",
                "purpose": "快速接线",
                "typical_app": "控制板接线排、接地排",
            },
            {
                "name": "小家具专用 针型预绝缘端子",
                "wire_range": "0.75-1.5",
                "material": "紫铜镀锡",
                "insulation": "PVC红/蓝/黄",
                "rated_current": "—",
                "purpose": "插入端子排",
                "typical_app": "控制盒外接按键、限位开关",
            },
            {
                "name": "小家具专用 管型预绝缘端子",
                "wire_range": "0.5-2.5",
                "material": "紫铜镀锡",
                "insulation": "灰/蓝/黑PVC",
                "rated_current": "—",
                "purpose": "多股线束紧插入排",
                "typical_app": "智能控制器电源输入端子排",
            },
            {
                "name": "小家具专用 PCB 焊接 187 插片",
                "wire_range": "—",
                "material": "黄铜镀锡/银",
                "insulation": "无",
                "rated_current": "—",
                "purpose": "板端187接口",
                "typical_app": "小控制板继电器输出",
            },
            {
                "name": "小家具专用 接地片（250母端一体）",
                "wire_range": "1.5-2.5",
                "material": "黄铜镀锡",
                "insulation": "黄绿双色预绝缘",
                "rated_current": "—",
                "purpose": "一体化接地",
                "typical_app": "电动推杆统一接地点",
            },
        ],
    },
]


# ==============================================================================
# 三、各系列端子详细设计要点（第二章）
# ==============================================================================

SERIES_DESIGN_POINTS = {
    "110": {
        "series_id": "110",
        "series_name": "110 系列",
        "key_points": [
            "插片宽度2.8mm，厚度0.25~0.30mm",
            "母端弹片：双弧形弹性片，低插拔力",
            "绝缘：超薄PVC预绝缘，颜色红/透明",
            "锁扣凸起仅0.2mm，母端锁孔矩形微孔",
        ],
        "dimensions": {
            "insert_width_mm": 2.8,
            "thickness_mm": "0.25~0.30",
            "lock_bump_height_mm": 0.2,
        },
    },
    "250": {
        "series_id": "250",
        "series_name": "250 系列（核心）",
        "key_points": [
            "插片宽度：6.35±0.05mm",
            "总长度：21.0±0.15mm",
            "材料厚度：0.40±0.02mm",
            "定位肩：宽7.85±0.05mm，距前端7.5mm",
            "锁扣凸台：距前端4.0mm，凸高0.50±0.05mm，宽2.0mm，倒角R0.3",
            "插片头部倒角C0.5×45°",
            "压接翼：线芯槽内侧宽1.5mm，绝缘皮槽宽2.5mm，防滑筋高0.2mm",
            "旗形折弯：内角R0.8，折弯点距压接区后3mm",
            "双线并端压接筒加宽",
        ],
        "dimensions": {
            "insert_width_mm": 6.35,
            "insert_width_tolerance_mm": 0.05,
            "total_length_mm": 21.0,
            "total_length_tolerance_mm": 0.15,
            "thickness_mm": 0.40,
            "thickness_tolerance_mm": 0.02,
            "shoulder_width_mm": 7.85,
            "shoulder_distance_from_front_mm": 7.5,
            "lock_distance_from_front_mm": 4.0,
            "lock_height_mm": 0.50,
            "lock_height_tolerance_mm": 0.05,
            "lock_width_mm": 2.0,
            "lock_chamfer_mm": "R0.3",
            "head_chamfer": "C0.5×45°",
            "core_slot_width_mm": 1.5,
            "insulation_slot_width_mm": 2.5,
            "anti_skid_rib_height_mm": 0.2,
            "flag_bend_inner_radius_mm": 0.8,
            "flag_bend_distance_mm": 3.0,
        },
        "material": "0.40mm 磷铜镀银（锁扣公端）",
    },
    "full_insulation": {
        "series_id": "full_insulation",
        "series_name": "全绝缘端子设计",
        "key_points": [
            "母端金属体完全包覆尼龙66或PVC，仅留插片入口",
            "绝缘壳覆盖至绝缘皮压接末端，手指无法触及",
            "常用黑/红/蓝色对应线径",
        ],
    },
    "waterproof_heatshrink": {
        "series_id": "waterproof_heatshrink",
        "series_name": "防水热缩端子设计",
        "key_points": [
            "金属端子压接后套双壁带胶热缩管",
            "长度覆盖压接区及导线绝缘皮5~8mm，加热后胶层密封达IP67",
        ],
    },
    "material_plating": {
        "series_id": "material_plating",
        "series_name": "材料与镀层选择",
        "materials": [
            {"material": "黄铜(C2680)", "feature": "通用，成本低"},
            {"material": "磷铜(C5191)", "feature": "弹性好，用于锁扣和高插拔寿命"},
            {"material": "镀锡(Sn)", "feature": "3-5μm，防氧化"},
            {"material": "镀银(Ag)", "feature": "1-3μm，低接触电阻"},
        ],
    },
}


# ==============================================================================
# 四、高速冲压料带排版图与设计参数（第三章）
# ==============================================================================

STRIP_LAYOUTS = [
    {
        "id": "250_male_direct",
        "title": "250 直插公端连续模排版图",
        "series": "250",
        "terminal_type": "直插公端",
        "strip_width_mm": 24.0,
        "thickness_mm": 0.40,
        "material": "黄铜",
        "pilot_hole_diameter_mm": 2.0,
        "pilot_hole_edge_distance_mm": 2.5,
        "step_distance_mm": 15.0,
        "stations": [
            {"station": 1, "name": "冲导正孔", "desc": "冲φ2.0mm导正孔"},
            {"station": 2, "name": "切边开粗", "desc": "切边开粗，留连接筋宽2.5mm"},
            {"station": 3, "name": "精切外形", "desc": "精切外形，打锁扣凸台(距前端4.0mm，高0.5mm)，切定位肩(距前端7.5mm，宽7.85mm)"},
            {"station": 4, "name": "压接翼预弯", "desc": "压接翼预弯成U形，冲防滑筋"},
            {"station": 5, "name": "整形", "desc": "整形至B形截面"},
            {"station": 6, "name": "切断落料", "desc": "切断连接筋，落料(总长21.0mm，旗形先折弯90°再切断)"},
        ],
        "key_dimensions": {
            "total_length_mm": 21.0,
            "connection_rib_residual_height_max_mm": 0.2,
        },
        "ascii_layout": (
            "送料方向 → +X\n"
            "料带宽24.0mm，厚0.40mm黄铜\n"
            "导正孔φ2.0mm，中心距边缘2.5mm，孔间距（步距）15.0mm\n"
            "\n"
            "[工位1] 冲导正孔\n"
            "[工位2] 切边开粗（连接筋2.5mm）\n"
            "[工位3] 精切外形 + 锁扣凸台 + 定位肩\n"
            "[工位4] 压接翼预弯U形 + 防滑筋\n"
            "[工位5] 整形B形截面\n"
            "[工位6] 切断连接筋，落料"
        ),
        "drawing": {
            "filename": "250-直插公端-料带排版图.svg",
            "url": "/static/images/terminal_drawings/250-直插公端-料带排版图.svg",
            "description": "250直插公端6工位连续模料带排版图，步距15.0mm，料带宽24.0mm",
        },
    },
    {
        "id": "250_female_spring",
        "title": "250 插簧母端排版图",
        "series": "250",
        "terminal_type": "插簧母端",
        "strip_width_mm": 24.0,
        "thickness_mm": 0.40,
        "material": "黄铜/磷铜",
        "pilot_hole_diameter_mm": 2.0,
        "step_distance_mm": 15.0,
        "stations": [
            {"station": 1, "name": "冲导正孔", "desc": "冲导正孔"},
            {"station": 2, "name": "切边开粗", "desc": "切边开粗"},
            {"station": 3, "name": "冲弹性舌片", "desc": "冲弹性舌片、锁孔"},
            {"station": 4, "name": "冲弹性舌片（续）", "desc": "冲弹性舌片、锁孔"},
            {"station": 5, "name": "卷圆成形", "desc": "多道卷圆成形筒径约6.5mm"},
            {"station": 6, "name": "压接翼成形+切断", "desc": "压接翼成形，切断总长约22.5mm"},
        ],
        "key_dimensions": {
            "total_length_mm": 22.5,
            "curl_diameter_mm": 6.5,
        },
        "ascii_layout": (
            "步距15.0mm，料带同宽24.0mm\n"
            "\n"
            "[工位1] 冲导正孔\n"
            "[工位2] 切边开粗\n"
            "[工位3-4] 冲弹性舌片、锁孔\n"
            "[工位5] 多道卷圆成形筒径约6.5mm\n"
            "[工位6] 压接翼成形，切断总长约22.5mm"
        ),
        "drawing": {
            "filename": "250-插簧母端-料带排版图.svg",
            "url": "/static/images/terminal_drawings/250-插簧母端-料带排版图.svg",
            "description": "250插簧母端6工位连续模料带排版图，卷圆成形筒径6.5mm",
        },
    },
    {
        "id": "187_male_direct",
        "title": "187 直插公端排版图",
        "series": "187",
        "terminal_type": "直插公端",
        "strip_width_mm": 18.0,
        "thickness_mm": 0.30,
        "material": "黄铜",
        "pilot_hole_diameter_mm": 1.5,
        "step_distance_mm": 10.0,
        "stations": [
            {"station": 1, "name": "冲导正孔", "desc": "冲φ1.5mm导正孔"},
            {"station": 2, "name": "粗切轮廓", "desc": "粗切轮廓，连接筋宽2.0mm"},
            {"station": 3, "name": "精切外形", "desc": "精切头部C0.3，锁扣凸台(距前端3.5mm，高0.4mm)，定位肩(距前端6.0mm，宽6.5mm)"},
            {"station": 4, "name": "压接翼预弯", "desc": "压接翼预弯、防滑筋"},
            {"station": 5, "name": "整形", "desc": "整形"},
            {"station": 6, "name": "切断", "desc": "切断(直插长18.0mm，旗形先折弯R0.6再切断)"},
        ],
        "key_dimensions": {
            "total_length_mm": 18.0,
            "head_chamfer": "C0.3",
            "lock_distance_from_front_mm": 3.5,
            "lock_height_mm": 0.4,
            "shoulder_distance_from_front_mm": 6.0,
            "shoulder_width_mm": 6.5,
            "flag_bend_radius_mm": 0.6,
        },
        "ascii_layout": (
            "料带宽18.0mm，厚0.30mm黄铜\n"
            "导正孔φ1.5mm，步距10.0mm\n"
            "\n"
            "[工位1] 冲导正孔\n"
            "[工位2] 粗切轮廓（连接筋2.0mm）\n"
            "[工位3] 精切头部C0.3 + 锁扣凸台 + 定位肩\n"
            "[工位4] 压接翼预弯 + 防滑筋\n"
            "[工位5] 整形\n"
            "[工位6] 切断（直插18.0mm，旗形先折弯R0.6再切断）"
        ),
    },
    {
        "id": "312_male_direct",
        "title": "312 直插公端排版图",
        "series": "312",
        "terminal_type": "直插公端",
        "strip_width_mm": 28.0,
        "thickness_mm": 0.50,
        "material": "黄铜",
        "pilot_hole_diameter_mm": 2.5,
        "step_distance_mm": 18.0,
        "stations": [
            {"station": 1, "name": "导正孔", "desc": "冲φ2.5mm导正孔"},
            {"station": 2, "name": "切边", "desc": "头部宽7.92mm，倒角R1.0，连接筋宽3.0mm"},
            {"station": 3, "name": "精切成型", "desc": "定位肩(距前端10.0mm，宽10.0mm)，锁扣凸台(距前端5.5mm，高0.6mm)"},
            {"station": 4, "name": "压接翼成形", "desc": "压接翼成形，线芯槽宽2.0mm"},
            {"station": 5, "name": "加强筋+整形", "desc": "加强筋、整形"},
            {"station": 6, "name": "切断", "desc": "切断，总长27.0mm"},
        ],
        "key_dimensions": {
            "total_length_mm": 27.0,
            "head_width_mm": 7.92,
            "head_chamfer": "R1.0",
            "shoulder_distance_from_front_mm": 10.0,
            "shoulder_width_mm": 10.0,
            "lock_distance_from_front_mm": 5.5,
            "lock_height_mm": 0.6,
            "core_slot_width_mm": 2.0,
        },
        "ascii_layout": (
            "料带宽28.0mm，厚0.50mm\n"
            "导正孔φ2.5mm，步距18.0mm\n"
            "\n"
            "[工位1] 导正孔\n"
            "[工位2] 头部宽7.92mm + 倒角R1.0 + 连接筋3.0mm\n"
            "[工位3] 定位肩 + 锁扣凸台\n"
            "[工位4] 压接翼成形 + 线芯槽2.0mm\n"
            "[工位5] 加强筋 + 整形\n"
            "[工位6] 切断，总长27.0mm"
        ),
    },
]


# ==============================================================================
# 五、特殊端子结构设计说明（第四章）
# ==============================================================================

SPECIAL_TERMINAL_DESIGNS = [
    {
        "id": "dual_parallel",
        "name": "双线并联端子",
        "key_points": [
            "压接翼加宽",
            "线芯槽≥2.5mm，容纳双线",
            "剥线等长",
            "压接确保双线均被包覆",
        ],
    },
    {
        "id": "waterproof_heatshrink_female",
        "name": "防水热缩母端",
        "key_points": [
            "裸端子+双壁热缩管",
            "绝缘皮压接区后端带环形凸筋定位热缩管",
            "热缩管覆盖压接区及导线绝缘皮至少10mm",
        ],
    },
    {
        "id": "y_branch_2way",
        "name": "一分二 Y型快接端子",
        "key_points": [
            "一体冲压铜带",
            "一公端带两母端",
            "外部Y形PVC/尼龙护套",
            "导电一体无转接电阻",
        ],
    },
]


# ==============================================================================
# 六、模具材料与热处理建议（第五章）
# ==============================================================================

DIE_MATERIAL_RECOMMENDATIONS = {
    "main_parts": [
        {
            "part": "冲裁凸/凹模(大批)",
            "material": "硬质合金YG15/YG20",
            "hardness": "88-92 HRA",
            "applicable": ">1000万次",
        },
        {
            "part": "冲裁凸/凹模(试模)",
            "material": "高速钢SKH-51/M2",
            "hardness": "60-63 HRC",
            "applicable": "可修磨",
        },
        {
            "part": "折弯凸/凹模",
            "material": "DC53",
            "hardness": "58-62 HRC",
            "applicable": "高韧性",
        },
        {
            "part": "卷圆成形模",
            "material": "YG15或DC53",
            "hardness": "58-62/88-92",
            "applicable": "高光洁度",
        },
        {
            "part": "导向零件",
            "material": "SUJ2 + 镀硬铬",
            "hardness": "60-64 HRC",
            "applicable": "间隙0.005-0.01mm",
        },
    ],
    "punching_clearance": [
        {"thickness_range": "0.25-0.30mm", "clearance_percent": "5-7%"},
        {"thickness_range": "0.40mm", "clearance_percent": "6-8%"},
        {"thickness_range": "0.50mm", "clearance_percent": "7-9%"},
    ],
    "clearance_example": "0.30mm黄铜间隙0.015-0.021mm，取0.02mm",
    "punching_force": {
        "formula": "F = 1.3 × L × t × τ",
        "tau_brass_mpa": 350,
        "example": "250公端轮廓周长≈80mm，厚0.40mm，F≈14,560N(约1.5吨)",
        "press_recommendation": "选2-3吨冲床",
    },
    "surface_treatments": [
        {"treatment": "TiN涂层", "purpose": "折弯/卷圆模降摩擦"},
        {"treatment": "DLC涂层", "purpose": "卷圆芯棒无油冲压"},
        {"treatment": "深冷处理", "purpose": "SKH-51消除残余奥氏体"},
    ],
}


# ==============================================================================
# 七、端子与护套/电机装配示意图描述（第六章）
# ==============================================================================

ASSEMBLY_DESCRIPTIONS = [
    {
        "id": "250_lock_pair",
        "title": "250 锁扣对插套件装配",
        "scenario": "电机引出线与主线束对接",
        "steps": [
            "电机引出线压接250锁扣公端",
            "公端推入1P尼龙公端护套，定位肩卡住，锁扣凸台卡入窗口\"咔嗒\"锁定",
            "主线压接250锁扣母端，推入母端护套，弹片锁止",
            "公母护套对插，防呆槽引导，到底自动锁紧，回拉验证",
            "分离时按压母端护套解锁板，拔出",
        ],
    },
    {
        "id": "flag_terminal_install",
        "title": "旗形端子狭小空间安装",
        "scenario": "升降桌腿内高15mm空间",
        "steps": [
            "电机接线柱竖直安装",
            "旗形公端向下折弯90°",
            "导线水平引出",
            "总成高度<12mm",
        ],
    },
    {
        "id": "ground_terminal",
        "title": "接地端子装配",
        "scenario": "金属框架接地",
        "steps": [
            "接地导线压接OT环(M4孔黄绿)",
            "套入框架接地螺柱",
            "依次放弹垫、平垫、端子、平垫、弹垫",
            "螺母锁紧(2.5N·m)",
            "接触电阻<10mΩ",
        ],
    },
]


# ==============================================================================
# 八、全系列完整 BOM 物料清单（第七章）
# ==============================================================================

# 物料代码规则：TR-{系列}-{公母/类型}-{特性}-{线径}
FURNITURE_TERMINAL_BOM = [
    # 110 系列
    {"code": "TR-110-MP-Sn-0.5", "name": "110直插公端", "series": "110", "gender": "公", "lock": "无", "material": "磷铜", "plating": "锡", "wire_range": "0.3-0.5", "insulation": "PVC预绝缘", "color": "红", "max_temp": 105, "thickness": 0.25, "cert": "UL", "package": "卷5000", "housing": "HS-110-1P"},
    {"code": "TR-110-MP-FLAG-Sn-0.5", "name": "110旗形公端", "series": "110", "gender": "公", "lock": "无", "material": "磷铜", "plating": "锡", "wire_range": "0.3-0.5", "insulation": "PVC预绝缘", "color": "红", "max_temp": 105, "thickness": 0.25, "cert": "UL", "package": "卷5000", "housing": "HS-110-FLAG"},
    {"code": "TR-110-MP-LK-Ag-0.5", "name": "110锁扣公端", "series": "110", "gender": "公", "lock": "有", "material": "磷铜", "plating": "银", "wire_range": "0.3-0.5", "insulation": "裸端", "color": "-", "max_temp": 125, "thickness": 0.25, "cert": "UL", "package": "袋200", "housing": "HS-110-LK"},
    {"code": "TR-110-F-PVC-Sn-0.5", "name": "110预绝缘母端", "series": "110", "gender": "母", "lock": "无", "material": "磷铜", "plating": "锡", "wire_range": "0.3-0.5", "insulation": "PVC预绝缘", "color": "红", "max_temp": 105, "thickness": 0.25, "cert": "UL", "package": "卷5000", "housing": "HS-110-F"},
    {"code": "TR-110-F-HS-WP-0.5", "name": "110防水热缩母端", "series": "110", "gender": "母", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "0.3-0.5", "insulation": "热缩管", "color": "黑", "max_temp": 125, "thickness": 0.25, "cert": "CE", "package": "袋100", "housing": "-"},
    # 187 系列
    {"code": "TR-187-MP-Sn-1.0", "name": "187直插公端", "series": "187", "gender": "公", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "0.5-1.0", "insulation": "PVC预绝缘", "color": "红", "max_temp": 105, "thickness": 0.30, "cert": "UL", "package": "卷3500", "housing": "HS-187-1P"},
    {"code": "TR-187-MP-LK-Ag-1.0", "name": "187锁扣公端", "series": "187", "gender": "公", "lock": "有", "material": "磷铜", "plating": "银", "wire_range": "0.5-1.0", "insulation": "裸端", "color": "-", "max_temp": 125, "thickness": 0.30, "cert": "UL", "package": "袋200", "housing": "HS-187-LK"},
    {"code": "TR-187-MP-ST-Sn-1.5", "name": "187带肩直插公端", "series": "187", "gender": "公", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "0.5-1.5", "insulation": "裸端", "color": "-", "max_temp": 105, "thickness": 0.30, "cert": "UL", "package": "卷3500", "housing": "HS-187-ST"},
    {"code": "TR-187-MP-FLAG-Sn-0.5", "name": "187旗形公端", "series": "187", "gender": "公", "lock": "无", "material": "磷铜", "plating": "锡", "wire_range": "0.3-0.5", "insulation": "PVC预绝缘", "color": "红", "max_temp": 105, "thickness": 0.25, "cert": "UL", "package": "卷4000", "housing": "HS-187-FLAG"},
    {"code": "TR-187-F-PVC-Sn-1.5", "name": "187预绝缘母端", "series": "187", "gender": "母", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "0.5-1.5", "insulation": "PVC预绝缘", "color": "红/蓝", "max_temp": 105, "thickness": 0.30, "cert": "UL/CE", "package": "卷3500", "housing": "HS-187-F"},
    {"code": "TR-187-F-INS-NY-1.0", "name": "187全绝缘母端", "series": "187", "gender": "母", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "0.5-1.0", "insulation": "尼龙全绝缘", "color": "黑", "max_temp": 125, "thickness": 0.30, "cert": "UL", "package": "袋200", "housing": "-"},
    {"code": "TR-187-F-2W-PVC-0.5", "name": "187双线母端", "series": "187", "gender": "母", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "2×0.5", "insulation": "PVC预绝缘", "color": "红", "max_temp": 105, "thickness": 0.30, "cert": "UL", "package": "袋200", "housing": "-"},
    # 250 系列 - 公端
    {"code": "TR-250-MP-Sn-R1.5", "name": "250直插公端(红)", "series": "250", "gender": "公", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "0.5-1.5", "insulation": "PVC预绝缘", "color": "红", "max_temp": 105, "thickness": 0.30, "cert": "UL/CQC", "package": "卷3000", "housing": "HS-250-1P"},
    {"code": "TR-250-MP-Sn-B2.5", "name": "250直插公端(蓝)", "series": "250", "gender": "公", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "1.5-2.5", "insulation": "PVC预绝缘", "color": "蓝", "max_temp": 105, "thickness": 0.40, "cert": "UL/CQC", "package": "卷2500", "housing": "HS-250-1P"},
    {"code": "TR-250-MP-LK-Ag-2.5", "name": "250锁扣公端", "series": "250", "gender": "公", "lock": "有", "material": "磷铜", "plating": "银", "wire_range": "1.0-2.5", "insulation": "裸端/尼龙", "color": "蓝", "max_temp": 125, "thickness": 0.40, "cert": "UL", "package": "卷2500", "housing": "HS-250-LK"},
    {"code": "TR-250-MP-STLK-Ag-2.5", "name": "250带肩锁扣公端", "series": "250", "gender": "公", "lock": "有", "material": "磷铜", "plating": "银", "wire_range": "1.5-2.5", "insulation": "裸端", "color": "-", "max_temp": 150, "thickness": 0.40, "cert": "UL", "package": "卷2500", "housing": "HS-250-STLK"},
    {"code": "TR-250-MP-FLAG-Sn-1.0", "name": "250旗形公端", "series": "250", "gender": "公", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "0.5-1.0", "insulation": "PVC预绝缘", "color": "红", "max_temp": 105, "thickness": 0.30, "cert": "UL", "package": "卷2500", "housing": "HS-250-FLAG"},
    {"code": "TR-250-MP-LONG-Sn-1.5", "name": "250长脚公端", "series": "250", "gender": "公", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "0.5-1.5", "insulation": "PVC预绝缘", "color": "红", "max_temp": 105, "thickness": 0.40, "cert": "UL", "package": "卷2500", "housing": "HS-250-LONG"},
    {"code": "TR-250-MP-MOTOR-Ag-0.75", "name": "250电机引出公端", "series": "250", "gender": "公", "lock": "无", "material": "磷铜", "plating": "银", "wire_range": "0.75", "insulation": "裸端", "color": "-", "max_temp": 150, "thickness": 0.30, "cert": "UL", "package": "卷3000", "housing": "电机专用"},
    # 250 系列 - 母端
    {"code": "TR-250-F-PVC-Sn-R1.5", "name": "250插簧母端(红)", "series": "250", "gender": "母", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "0.5-1.5", "insulation": "PVC预绝缘", "color": "红", "max_temp": 105, "thickness": 0.30, "cert": "UL/CE", "package": "卷2000", "housing": "HS-250-F"},
    {"code": "TR-250-F-PVC-Sn-B2.5", "name": "250插簧母端(蓝)", "series": "250", "gender": "母", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "1.5-2.5", "insulation": "PVC预绝缘", "color": "蓝", "max_temp": 105, "thickness": 0.30, "cert": "UL/CE", "package": "卷2000", "housing": "HS-250-F"},
    {"code": "TR-250-F-INS-NY-1.5", "name": "250全绝缘母端", "series": "250", "gender": "母", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "0.5-1.5", "insulation": "尼龙全绝缘", "color": "黑", "max_temp": 125, "thickness": 0.30, "cert": "UL", "package": "袋200", "housing": "-"},
    {"code": "TR-250-F-LK-NY-Ag-2.5", "name": "250锁扣母端", "series": "250", "gender": "母", "lock": "有", "material": "磷铜", "plating": "银", "wire_range": "1.0-2.5", "insulation": "尼龙预绝缘", "color": "蓝", "max_temp": 125, "thickness": 0.30, "cert": "UL", "package": "卷2000", "housing": "HS-250-F-LK"},
    {"code": "TR-250-F-FLAG-PVC-Sn-1.5", "name": "250旗形母端", "series": "250", "gender": "母", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "0.5-1.5", "insulation": "PVC预绝缘", "color": "红", "max_temp": 105, "thickness": 0.30, "cert": "UL", "package": "卷2000", "housing": "HS-250-F-FLAG"},
    {"code": "TR-250-F-HS-WP-2.5", "name": "250防水热缩母端", "series": "250", "gender": "母", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "1.0-2.5", "insulation": "热缩管", "color": "黑", "max_temp": 125, "thickness": 0.30, "cert": "CE", "package": "袋100", "housing": "-"},
    {"code": "TR-250-F-2W-PVC-1.0", "name": "250双线母端", "series": "250", "gender": "母", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "2×1.0", "insulation": "PVC预绝缘", "color": "红", "max_temp": 105, "thickness": 0.30, "cert": "UL", "package": "袋200", "housing": "-"},
    # 250 系列 - 组合
    {"code": "TR-250-KIT-LK-1.0", "name": "250锁扣对插套件", "series": "250", "gender": "公+母", "lock": "有", "material": "磷铜", "plating": "银", "wire_range": "1.0", "insulation": "尼龙胶壳", "color": "黑", "max_temp": 125, "thickness": "-", "cert": "UL", "package": "单粒", "housing": "含壳"},
    {"code": "TR-250-Y-2WAY-1.0", "name": "250一分二Y型快接", "series": "250", "gender": "公+2母", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "1.0", "insulation": "PVC护套", "color": "红", "max_temp": 105, "thickness": 0.40, "cert": "UL", "package": "袋100", "housing": "自带"},
    # 312 系列
    {"code": "TR-312-MP-Sn-4.0", "name": "312直插公端", "series": "312", "gender": "公", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "2.5-4.0", "insulation": "PVC预绝缘", "color": "蓝", "max_temp": 105, "thickness": 0.50, "cert": "UL", "package": "卷1500", "housing": "HS-312-1P"},
    {"code": "TR-312-MP-LK-Ag-6.0", "name": "312锁扣公端", "series": "312", "gender": "公", "lock": "有", "material": "磷铜", "plating": "银", "wire_range": "4.0-6.0", "insulation": "裸端", "color": "-", "max_temp": 150, "thickness": 0.50, "cert": "UL", "package": "卷1500", "housing": "HS-312-LK"},
    {"code": "TR-312-F-PVC-Sn-6.0", "name": "312预绝缘母端", "series": "312", "gender": "母", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "4.0-6.0", "insulation": "PVC预绝缘", "color": "黄", "max_temp": 105, "thickness": 0.50, "cert": "UL", "package": "卷1500", "housing": "HS-312-F"},
    {"code": "TR-312-F-INS-NY-6.0", "name": "312全绝缘母端", "series": "312", "gender": "母", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "4.0-6.0", "insulation": "尼龙全绝缘", "color": "黑", "max_temp": 125, "thickness": 0.50, "cert": "UL", "package": "袋100", "housing": "-"},
    # 375 系列
    {"code": "TR-375-MP-Sn-6.0", "name": "375直插公端", "series": "375", "gender": "公", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "4.0-6.0", "insulation": "PVC预绝缘", "color": "黄", "max_temp": 105, "thickness": 0.60, "cert": "UL", "package": "卷1000", "housing": "HS-375-1P"},
    {"code": "TR-375-F-Ag-10.0", "name": "375插簧母端", "series": "375", "gender": "母", "lock": "无", "material": "磷铜", "plating": "银", "wire_range": "6.0-10.0", "insulation": "裸端", "color": "-", "max_temp": 150, "thickness": 0.60, "cert": "UL", "package": "卷1000", "housing": "HS-375-F"},
    {"code": "TR-375-F-HS-WP-10.0", "name": "375防水热缩母端", "series": "375", "gender": "母", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "6.0-10.0", "insulation": "热缩管", "color": "黑", "max_temp": 125, "thickness": 0.60, "cert": "CE", "package": "袋50", "housing": "-"},
    # 辅助类
    {"code": "TR-OT-M4-YG-1.5", "name": "OT环 M4 黄绿", "series": "辅助", "gender": "-", "lock": "-", "material": "黄铜", "plating": "锡", "wire_range": "1.5", "insulation": "PVC预绝缘", "color": "黄绿", "max_temp": 105, "thickness": 0.40, "cert": "CQC", "package": "袋200", "housing": "-"},
    {"code": "TR-OT-M5-YG-2.5", "name": "OT环 M5 黄绿", "series": "辅助", "gender": "-", "lock": "-", "material": "黄铜", "plating": "锡", "wire_range": "2.5", "insulation": "PVC预绝缘", "color": "黄绿", "max_temp": 105, "thickness": 0.40, "cert": "CQC", "package": "袋200", "housing": "-"},
    {"code": "TR-UT-M4-YG-2.5", "name": "U型叉 M4 黄绿", "series": "辅助", "gender": "-", "lock": "-", "material": "黄铜", "plating": "锡", "wire_range": "2.5", "insulation": "PVC预绝缘", "color": "黄绿", "max_temp": 105, "thickness": 0.40, "cert": "CQC", "package": "袋200", "housing": "-"},
    {"code": "TR-PIN-PVC-1.5", "name": "针型预绝缘", "series": "辅助", "gender": "-", "lock": "-", "material": "紫铜", "plating": "锡", "wire_range": "1.5", "insulation": "PVC", "color": "红", "max_temp": 105, "thickness": "-", "cert": "CE", "package": "袋500", "housing": "-"},
    {"code": "TR-TN-INS-0.75", "name": "管型预绝缘0.75", "series": "辅助", "gender": "-", "lock": "-", "material": "紫铜", "plating": "锡", "wire_range": "0.75", "insulation": "PVC", "color": "灰", "max_temp": 105, "thickness": "-", "cert": "CE", "package": "袋500", "housing": "-"},
    {"code": "TR-TN-INS-2.5", "name": "管型预绝缘2.5", "series": "辅助", "gender": "-", "lock": "-", "material": "紫铜", "plating": "锡", "wire_range": "2.5", "insulation": "PVC", "color": "蓝", "max_temp": 105, "thickness": "-", "cert": "CE", "package": "袋500", "housing": "-"},
    {"code": "TR-PCB-250-Sn", "name": "PCB焊接250插片", "series": "辅助", "gender": "公", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "-", "insulation": "裸端", "color": "-", "max_temp": 150, "thickness": 0.60, "cert": "UL", "package": "卷2000", "housing": "直插PCB"},
    {"code": "TR-GND-250-YG-1.5", "name": "接地片组件(250母端)", "series": "辅助", "gender": "母", "lock": "无", "material": "黄铜", "plating": "锡", "wire_range": "1.5", "insulation": "PVC预绝缘", "color": "黄绿", "max_temp": 105, "thickness": 0.40, "cert": "CQC", "package": "袋100", "housing": "带接地片"},
]


# ==============================================================================
# 九、智能小家具系统级连接拓扑（第八章）
# ==============================================================================

SYSTEM_TOPOLOGY = {
    "scenario": "电动沙发示例",
    "hierarchy": [
        {
            "level": 1,
            "title": "总电源输入",
            "description": "220V适配器输出29V/2A → 375直插公端 → 沙发主电源入口(375母端)",
            "terminals": ["375直插公端", "375母端"],
        },
        {
            "level": 2,
            "title": "电源分配板",
            "description": "总电源进入分配板后多路输出",
            "sub_outputs": [
                {"output": "输出1", "description": "250一分二Y型快接 → 双推杆电机（靠背+脚托）", "terminals": ["250 Y型快接", "250锁扣公端/母端"]},
                {"output": "输出2", "description": "250直插公端 → 控制盒供电", "terminals": ["250直插公端"]},
                {"output": "输出3", "description": "187直插公端 → USB充电模块", "terminals": ["187直插公端"]},
                {"output": "接地", "description": "OT环M4黄绿 → 金属框架接地桩", "terminals": ["OT环M4"]},
            ],
        },
        {
            "level": 3,
            "title": "电机连接",
            "description": "电机引出0.75mm²压接250锁扣公端，与主线束250锁扣母端对插，防脱",
            "terminals": ["250电机引出公端", "250锁扣母端"],
        },
        {
            "level": 4,
            "title": "控制盒与信号",
            "description": "控制盒电源用250预绝缘母端，传感器用110直插公端，按键板用187旗形公端",
            "terminals": ["250预绝缘母端", "110直插公端", "187旗形公端"],
        },
        {
            "level": 5,
            "title": "氛围灯/USB",
            "description": "USB模块电源187母端，灯带供电250旗形母端，杯架灯信号110防水热缩母端",
            "terminals": ["187母端", "250旗形母端", "110防水热缩母端"],
        },
        {
            "level": 6,
            "title": "传感器与附件",
            "description": "防夹传感器110插簧母端，按摩振动电机250带肩锁扣公端",
            "terminals": ["110插簧母端", "250带肩锁扣公端"],
        },
    ],
}


# ==============================================================================
# 十、压接质量标准与常见问题（第九章）
# ==============================================================================

CRIMP_QUALITY_STANDARDS = [
    {"item": "压接高度", "standard": "1.0mm²线：1.2±0.05mm；2.5mm²线：1.6±0.05mm", "method": "千分尺"},
    {"item": "拉力测试", "standard": "1.0mm² ≥50N；2.5mm² ≥100N", "method": "拉力机"},
    {"item": "截面分析", "standard": "线芯完全包覆，填充率≥80%，不刺破导线", "method": "切割显微"},
    {"item": "绝缘皮压接", "standard": "压接翼牢固包持绝缘皮，距离线芯压接区1~2mm", "method": "目视/截面"},
    {"item": "接触电阻", "standard": "公母对插后≤5mΩ（250系列）", "method": "微欧计"},
]

CRIMP_COMMON_ISSUES = [
    {
        "issue": "线芯外露过长",
        "cause": "剥线长度过长",
        "solution": "重新调整剥线长度",
    },
    {
        "issue": "压接过松导致拉力不足",
        "cause": "压接高度过大",
        "solution": "调整压接高度（调小）",
    },
    {
        "issue": "绝缘皮被压入线芯槽",
        "cause": "剥线过长或压接翼位置不当",
        "solution": "调整压接翼位置或剥线长度",
    },
]


# ==============================================================================
# 十一、辅助查询函数
# ==============================================================================

def get_all_series() -> list[dict]:
    """获取全部 7 大系列端子概览（不含 terminals 详情）"""
    summaries = []
    for s in FURNITURE_TERMINAL_SERIES:
        summaries.append({
            "id": s["id"],
            "name": s["name"],
            "subtitle": s["subtitle"],
            "insert_width_mm": s.get("insert_width_mm"),
            "wire_range_mm2": s.get("wire_range_mm2", ""),
            "rated_current_a": s.get("rated_current_a", ""),
            "application_scope": s.get("application_scope", ""),
        })
    return summaries


def get_series_detail(series_id: str) -> dict | None:
    """按系列 ID 获取系列详情（含全部 terminals）"""
    for s in FURNITURE_TERMINAL_SERIES:
        if s["id"] == series_id:
            return s
    return None


def get_all_bom() -> list[dict]:
    """获取完整 BOM 物料清单"""
    return FURNITURE_TERMINAL_BOM


def get_bom_by_code(code: str) -> dict | None:
    """按物料代码获取 BOM 项"""
    for item in FURNITURE_TERMINAL_BOM:
        if item["code"] == code:
            return item
    return None


def get_bom_by_series(series_id: str) -> list[dict]:
    """按系列筛选 BOM"""
    return [item for item in FURNITURE_TERMINAL_BOM if item["series"] == series_id]


def get_design_points(series_id: str) -> dict | None:
    """按系列获取设计要点"""
    return SERIES_DESIGN_POINTS.get(series_id)


def get_strip_layout(layout_id: str) -> dict | None:
    """按 ID 获取料带排版方案"""
    for layout in STRIP_LAYOUTS:
        if layout["id"] == layout_id:
            return layout
    return None


def get_strip_layouts_by_series(series_id: str) -> list[dict]:
    """按系列获取料带排版方案"""
    return [layout for layout in STRIP_LAYOUTS if layout["series"] == series_id]


def search_furniture_terminals(keyword: str) -> list[dict]:
    """关键字搜索端子（在系列名/端子名/材料/应用中模糊匹配）"""
    if not keyword:
        return []
    keyword_lower = keyword.lower()
    results = []
    for series in FURNITURE_TERMINAL_SERIES:
        series_name = series.get("name", "")
        # 250 系列分 sub_groups
        if "sub_groups" in series:
            for group_key, group in series["sub_groups"].items():
                for terminal in group.get("terminals", []):
                    searchable = " ".join([
                        series_name, terminal.get("name", ""),
                        terminal.get("material", ""), terminal.get("insulation", ""),
                        terminal.get("purpose", ""), terminal.get("typical_app", ""),
                    ]).lower()
                    if keyword_lower in searchable:
                        item = dict(terminal)
                        item["series_id"] = series["id"]
                        item["series_name"] = series_name
                        item["sub_group"] = group.get("label", "")
                        results.append(item)
        else:
            for terminal in series.get("terminals", []):
                searchable = " ".join([
                    series_name, terminal.get("name", ""),
                    terminal.get("material", ""), terminal.get("insulation", ""),
                    terminal.get("purpose", ""), terminal.get("typical_app", ""),
                ]).lower()
                if keyword_lower in searchable:
                    item = dict(terminal)
                    item["series_id"] = series["id"]
                    item["series_name"] = series_name
                    results.append(item)
    return results


def search_bom(keyword: str) -> list[dict]:
    """关键字搜索 BOM 物料"""
    if not keyword:
        return []
    keyword_lower = keyword.lower()
    return [
        item for item in FURNITURE_TERMINAL_BOM
        if keyword_lower in " ".join([
            item.get("code", ""), item.get("name", ""), item.get("series", ""),
            item.get("material", ""), item.get("insulation", ""),
            item.get("housing", ""),
        ]).lower()
    ]


def get_handbook_stats() -> dict:
    """获取手册统计信息"""
    total_terminals = 0
    for series in FURNITURE_TERMINAL_SERIES:
        if "sub_groups" in series:
            for group in series["sub_groups"].values():
                total_terminals += len(group.get("terminals", []))
        else:
            total_terminals += len(series.get("terminals", []))
    return {
        "version": HANDBOOK_META["version"],
        "total_series": len(FURNITURE_TERMINAL_SERIES),
        "total_terminals": total_terminals,
        "total_bom_items": len(FURNITURE_TERMINAL_BOM),
        "total_strip_layouts": len(STRIP_LAYOUTS),
        "total_assemblies": len(ASSEMBLY_DESCRIPTIONS),
        "total_quality_standards": len(CRIMP_QUALITY_STANDARDS),
        "applicable_fields_count": len(HANDBOOK_META["applicable_fields"]),
    }
