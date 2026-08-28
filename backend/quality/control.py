"""
端子质量管控模块
提供端子模具寿命预测、缺陷排查知识库、过程能力分析等功能
支持小家电端子全流程质量管控
"""

from typing import Dict, List, Optional, Any
import statistics


class TerminalQualityControl:
    """端子质量管控模块"""

    TERMINAL_DEFECT_DATABASE = {
        "faston": {
            "terminal_type": "FASTON快接端子",
            "defects": {
                "contact_force_low": {
                    "name": "接触力不足",
                    "description": "弹爪接触力低于规格要求",
                    "severity": "high",
                    "causes": [
                        {"cause": "弹爪成型角度偏差", "probability": 0.35},
                        {"cause": "材料厚度不足", "probability": 0.25},
                        {"cause": "回弹补偿不足", "probability": 0.2},
                        {"cause": "材料硬度偏低", "probability": 0.15},
                        {"cause": "模具磨损", "probability": 0.05}
                    ],
                    "solutions": [
                        "调整弹爪成型镶件角度",
                        "检查来料厚度",
                        "优化回弹补偿设计",
                        "更换材料或调整热处理"
                    ],
                    "detection_method": "插拔力测试仪",
                    "impact": "接触不良、电气性能差"
                },
                "retention_force_low": {
                    "name": "保持力不足",
                    "description": "端子插入后保持力不够",
                    "severity": "high",
                    "causes": [
                        {"cause": "倒钩成型深度不足", "probability": 0.4},
                        {"cause": "倒钩角度偏差", "probability": 0.3},
                        {"cause": "材料屈服强度低", "probability": 0.2},
                        {"cause": "倒钩磨损", "probability": 0.1}
                    ],
                    "solutions": [
                        "加深倒钩成型",
                        "调整倒钩角度至30-35°",
                        "更换高强度材料",
                        "更换磨损的倒钩镶件"
                    ],
                    "detection_method": "拉力试验机",
                    "impact": "端子易脱落、连接不可靠"
                },
                "insertion_force_high": {
                    "name": "插入力过大",
                    "description": "端子插入困难",
                    "severity": "medium",
                    "causes": [
                        {"cause": "弹爪开口尺寸过小", "probability": 0.4},
                        {"cause": "弹爪表面粗糙", "probability": 0.3},
                        {"cause": "镀层过厚", "probability": 0.2},
                        {"cause": "弹爪角度偏差", "probability": 0.1}
                    ],
                    "solutions": [
                        "调整弹爪开口尺寸",
                        "抛光弹爪接触面",
                        "控制镀层厚度",
                        "优化弹爪成型"
                    ],
                    "detection_method": "插拔力测试仪",
                    "impact": "装配困难、损伤连接器"
                },
                "spring_break": {
                    "name": "弹爪断裂",
                    "description": "弹爪根部或臂部断裂",
                    "severity": "critical",
                    "causes": [
                        {"cause": "根部应力集中", "probability": 0.4},
                        {"cause": "材料疲劳", "probability": 0.25},
                        {"cause": "冲压产生微裂纹", "probability": 0.2},
                        {"cause": "材料杂质", "probability": 0.15}
                    ],
                    "solutions": [
                        "增加根部圆角(R≥0.5mm)",
                        "优化材料选择",
                        "增加去应力退火",
                        "检查来料质量"
                    ],
                    "detection_method": "目视检查、显微镜",
                    "impact": "产品报废、功能失效"
                }
            }
        },
        "power_insert": {
            "terminal_type": "电源插片端子",
            "defects": {
                "flatness": {
                    "name": "平面度超差",
                    "description": "插片弯曲或扭曲",
                    "severity": "high",
                    "causes": [
                        {"cause": "材料内应力释放", "probability": 0.35},
                        {"cause": "模具受力不均", "probability": 0.3},
                        {"cause": "校平不足", "probability": 0.2},
                        {"cause": "料带定位偏差", "probability": 0.15}
                    ],
                    "solutions": [
                        "增加校平工位",
                        "优化模具结构",
                        "提高定位精度",
                        "使用应力释放材料"
                    ],
                    "detection_method": "影像测量、平面度治具",
                    "impact": "接触不良、装配困难"
                },
                "barb_height": {
                    "name": "倒刺高度不足",
                    "description": "倒刺高度不够",
                    "severity": "high",
                    "causes": [
                        {"cause": "倒刺镶件磨损", "probability": 0.4},
                        {"cause": "冲压深度不足", "probability": 0.3},
                        {"cause": "材料回弹", "probability": 0.2},
                        {"cause": "模具间隙不当", "probability": 0.1}
                    ],
                    "solutions": [
                        "更换倒刺镶件",
                        "调整冲压深度",
                        "增加回弹补偿",
                        "优化模具间隙"
                    ],
                    "detection_method": "影像测量",
                    "impact": "保持力不足、端子易脱落"
                },
                "thickness_variation": {
                    "name": "厚度不均",
                    "description": "插片厚度偏差过大",
                    "severity": "high",
                    "causes": [
                        {"cause": "来料厚度波动", "probability": 0.4},
                        {"cause": "模具磨损", "probability": 0.3},
                        {"cause": "冲压压力不稳", "probability": 0.2},
                        {"cause": "材料压缩变形", "probability": 0.1}
                    ],
                    "solutions": [
                        "加强来料检验",
                        "更换磨损模具",
                        "稳定冲压压力",
                        "优化材料选择"
                    ],
                    "detection_method": "千分尺、测厚仪",
                    "impact": "接触不良、插入困难"
                }
            }
        },
        "crimp": {
            "terminal_type": "冷压接线端子",
            "defects": {
                "crimp_height": {
                    "name": "压接高度超差",
                    "description": "压线高度不符合要求",
                    "severity": "critical",
                    "causes": [
                        {"cause": "压接模具磨损", "probability": 0.4},
                        {"cause": "压接压力不当", "probability": 0.3},
                        {"cause": "导线规格不符", "probability": 0.2},
                        {"cause": "定位偏差", "probability": 0.1}
                    ],
                    "solutions": [
                        "更换压接模具",
                        "调整压接压力",
                        "确认导线规格",
                        "提高定位精度"
                    ],
                    "detection_method": "压接高度测量仪",
                    "impact": "连接不可靠、电阻过大"
                },
                "barrel_deformation": {
                    "name": "卷圆变形",
                    "description": "筒体圆度或形状不良",
                    "severity": "medium",
                    "causes": [
                        {"cause": "卷圆镶件磨损", "probability": 0.35},
                        {"cause": "材料回弹", "probability": 0.3},
                        {"cause": "冲压速度过快", "probability": 0.2},
                        {"cause": "润滑不足", "probability": 0.15}
                    ],
                    "solutions": [
                        "更换卷圆镶件",
                        "增加回弹补偿",
                        "调整冲压速度",
                        "优化润滑"
                    ],
                    "detection_method": "影像测量、通止规",
                    "impact": "导线插入困难、压接不良"
                },
                "wing_crack": {
                    "name": "压线翼开裂",
                    "description": "压线翼根部或边缘开裂",
                    "severity": "critical",
                    "causes": [
                        {"cause": "材料塑性不足", "probability": 0.35},
                        {"cause": "圆角过小", "probability": 0.3},
                        {"cause": "冲压速度过快", "probability": 0.2},
                        {"cause": "材料杂质", "probability": 0.15}
                    ],
                    "solutions": [
                        "更换塑性好的材料",
                        "增大圆角",
                        "降低冲压速度",
                        "加强来料检验"
                    ],
                    "detection_method": "目视检查、显微镜",
                    "impact": "压接失效、连接脱落"
                }
            }
        },
        "spring_contact": {
            "terminal_type": "弹片接触端子",
            "defects": {
                "beam_deformation": {
                    "name": "梁变形",
                    "description": "悬臂梁弯曲或扭曲",
                    "severity": "high",
                    "causes": [
                        {"cause": "成型角度偏差", "probability": 0.35},
                        {"cause": "材料回弹", "probability": 0.3},
                        {"cause": "模具磨损", "probability": 0.2},
                        {"cause": "料厚偏差", "probability": 0.15}
                    ],
                    "solutions": [
                        "调整成型角度",
                        "增加回弹补偿",
                        "更换磨损镶件",
                        "控制来料厚度"
                    ],
                    "detection_method": "影像测量",
                    "impact": "接触力不足、电气性能差"
                },
                "contact_point_flat": {
                    "name": "接触点塌陷",
                    "description": "冷镦凸点变形或塌陷",
                    "severity": "high",
                    "causes": [
                        {"cause": "冷镦力不足", "probability": 0.4},
                        {"cause": "材料硬度不足", "probability": 0.3},
                        {"cause": "凸点模具磨损", "probability": 0.2},
                        {"cause": "润滑不足", "probability": 0.1}
                    ],
                    "solutions": [
                        "增加冷镦力",
                        "更换高硬度材料",
                        "更换凸点模具",
                        "优化润滑"
                    ],
                    "detection_method": "显微镜、触针测量",
                    "impact": "接触电阻大、可靠性差"
                },
                "stress_crack": {
                    "name": "应力裂纹",
                    "description": "根部或应力集中处出现裂纹",
                    "severity": "critical",
                    "causes": [
                        {"cause": "圆角过小", "probability": 0.4},
                        {"cause": "材料疲劳", "probability": 0.3},
                        {"cause": "冲压产生微裂纹", "probability": 0.2},
                        {"cause": "材料杂质", "probability": 0.1}
                    ],
                    "solutions": [
                        "增大根部圆角",
                        "优化材料选择",
                        "增加去应力退火",
                        "加强来料检验"
                    ],
                    "detection_method": "显微镜、渗透检测",
                    "impact": "疲劳断裂、功能失效"
                }
            }
        },
        "idc": {
            "terminal_type": "IDC刺破端子",
            "defects": {
                "tooth_blunt": {
                    "name": "刺破齿钝化",
                    "description": "刺破齿变钝无法刺破绝缘",
                    "severity": "critical",
                    "causes": [
                        {"cause": "齿刃磨损", "probability": 0.4},
                        {"cause": "材料硬度不足", "probability": 0.3},
                        {"cause": "冲压速度过快", "probability": 0.2},
                        {"cause": "异物损坏", "probability": 0.1}
                    ],
                    "solutions": [
                        "更换刺破齿",
                        "使用硬质合金材料",
                        "调整冲压速度",
                        "加强清洁"
                    ],
                    "detection_method": "显微镜、刺破测试",
                    "impact": "电气连接失败"
                },
                "tooth_alignment": {
                    "name": "齿距偏差",
                    "description": "刺破齿间距不符合规格",
                    "severity": "high",
                    "causes": [
                        {"cause": "模具定位偏差", "probability": 0.4},
                        {"cause": "模具磨损", "probability": 0.3},
                        {"cause": "料带定位不准", "probability": 0.2},
                        {"cause": "设备精度不足", "probability": 0.1}
                    ],
                    "solutions": [
                        "校准模具定位",
                        "更换磨损部件",
                        "提高料带定位精度",
                        "设备定期校准"
                    ],
                    "detection_method": "影像测量",
                    "impact": "接触不良、错位"
                },
                "insulation_penetration": {
                    "name": "绝缘未刺破",
                    "description": "导线绝缘层未被刺破",
                    "severity": "critical",
                    "causes": [
                        {"cause": "刺破深度不足", "probability": 0.4},
                        {"cause": "齿刃钝化", "probability": 0.3},
                        {"cause": "导线绝缘层过厚", "probability": 0.2},
                        {"cause": "压接压力不足", "probability": 0.1}
                    ],
                    "solutions": [
                        "增加刺破深度",
                        "更换刺破齿",
                        "确认导线规格",
                        "增加压接压力"
                    ],
                    "detection_method": "导通测试、显微镜",
                    "impact": "开路、电气连接失败"
                }
            }
        }
    }

    DEFECT_DATABASE = {
        "burr": {
            "name": "毛刺",
            "description": "冲压件边缘出现的多余金属凸起",
            "severity": "high",
            "causes": [
                {"cause": "凸凹模间隙过大", "probability": 0.4},
                {"cause": "刃口磨损", "probability": 0.3},
                {"cause": "材料硬度偏高", "probability": 0.15},
                {"cause": "冲裁速度过快", "probability": 0.1},
                {"cause": "润滑不足", "probability": 0.05}
            ],
            "solutions": [
                "重新调整凸凹模间隙",
                "刃口打磨或更换",
                "降低冲压速度",
                "增加润滑"
            ],
            "detection_method": "视觉检测、触感检测",
            "impact": "影响装配、电气接触不良"
        },
        "springback": {
            "name": "回弹",
            "description": "折弯后角度或形状发生变化",
            "severity": "high",
            "causes": [
                {"cause": "材料回弹系数大", "probability": 0.35},
                {"cause": "折弯半径过小", "probability": 0.25},
                {"cause": "材料厚度不均", "probability": 0.2},
                {"cause": "模具设计不合理", "probability": 0.15},
                {"cause": "冲压速度影响", "probability": 0.05}
            ],
            "solutions": [
                "采用回弹补偿设计",
                "增大折弯半径",
                "更换回弹小的材料",
                "增加整形工位"
            ],
            "detection_method": "角度测量、影像测量",
            "impact": "尺寸超差、装配困难"
        },
        "crack": {
            "name": "裂纹",
            "description": "材料表面或内部出现的断裂痕迹",
            "severity": "critical",
            "causes": [
                {"cause": "材料塑性不足", "probability": 0.3},
                {"cause": "折弯半径过小", "probability": 0.25},
                {"cause": "材料厚度不均", "probability": 0.2},
                {"cause": "应力集中", "probability": 0.15},
                {"cause": "热处理不当", "probability": 0.1}
            ],
            "solutions": [
                "增大折弯圆角",
                "更换塑性好的材料",
                "优化模具设计减少应力集中",
                "调整热处理工艺"
            ],
            "detection_method": "目视检查、显微镜、X射线",
            "impact": "产品报废、安全隐患"
        },
        "wrinkle": {
            "name": "起皱",
            "description": "材料表面出现的波浪形褶皱",
            "severity": "medium",
            "causes": [
                {"cause": "压料力不足", "probability": 0.4},
                {"cause": "材料流动性差", "probability": 0.25},
                {"cause": "模具间隙不均", "probability": 0.2},
                {"cause": "润滑不均", "probability": 0.15}
            ],
            "solutions": [
                "增加压料力",
                "优化润滑",
                "调整模具间隙",
                "采用拉深筋"
            ],
            "detection_method": "目视检查",
            "impact": "外观不良、影响后续加工"
        },
        "twist": {
            "name": "扭曲",
            "description": "零件整体发生扭转变形",
            "severity": "high",
            "causes": [
                {"cause": "材料内部应力释放", "probability": 0.35},
                {"cause": "模具受力不均", "probability": 0.3},
                {"cause": "料带定位不准", "probability": 0.2},
                {"cause": "材料厚度偏差", "probability": 0.15}
            ],
            "solutions": [
                "增加校平工位",
                "优化模具受力",
                "提高料带定位精度",
                "使用应力释放工艺"
            ],
            "detection_method": "影像测量、治具检测",
            "impact": "装配困难、尺寸超差"
        },
        "plating_peel": {
            "name": "镀层脱落",
            "description": "电镀层与基体分离",
            "severity": "high",
            "causes": [
                {"cause": "基材表面清洁度不足", "probability": 0.35},
                {"cause": "电镀前处理不当", "probability": 0.3},
                {"cause": "镀层过厚", "probability": 0.2},
                {"cause": "基体与镀层结合力差", "probability": 0.15}
            ],
            "solutions": [
                "加强前处理清洁",
                "优化电镀参数",
                "检查基体材料",
                "控制镀层厚度"
            ],
            "detection_method": "胶带测试、附着力测试",
            "impact": "电气性能不良、腐蚀加速"
        },
        "tin_whisker": {
            "name": "锡须",
            "description": "锡镀层表面生长的针状晶体",
            "severity": "high",
            "causes": [
                {"cause": "纯锡镀层", "probability": 0.5},
                {"cause": "镀层厚度过厚", "probability": 0.25},
                {"cause": "应力积累", "probability": 0.15},
                {"cause": "环境因素", "probability": 0.1}
            ],
            "solutions": [
                "使用SnCu合金镀层",
                "控制镀层厚度",
                "采用退火处理",
                "使用Ni阻隔层"
            ],
            "detection_method": "显微镜检查",
            "impact": "短路风险、可靠性问题"
        },
        "dimensions": {
            "name": "尺寸偏差",
            "description": "关键尺寸超出公差范围",
            "severity": "high",
            "causes": [
                {"cause": "模具磨损", "probability": 0.35},
                {"cause": "材料厚度偏差", "probability": 0.25},
                {"cause": "冲压温度变化", "probability": 0.2},
                {"cause": "设备精度不足", "probability": 0.15},
                {"cause": "定位偏差", "probability": 0.05}
            ],
            "solutions": [
                "模具维修或更换",
                "控制来料厚度",
                "稳定冲压温度",
                "定期设备校准"
            ],
            "detection_method": "影像测量、CMM测量",
            "impact": "装配不良、功能失效"
        },
        "missing_feature": {
            "name": "特征缺失",
            "description": "设计特征未冲压出来",
            "severity": "critical",
            "causes": [
                {"cause": "凸模断裂", "probability": 0.4},
                {"cause": "凸模磨损", "probability": 0.3},
                {"cause": "料带定位错误", "probability": 0.2},
                {"cause": "设备故障", "probability": 0.1}
            ],
            "solutions": [
                "更换凸模",
                "检查定位系统",
                "设备维护",
                "增加检测工位"
            ],
            "detection_method": "视觉检测",
            "impact": "产品报废"
        },
        "deformation": {
            "name": "变形",
            "description": "零件形状不符合设计要求",
            "severity": "high",
            "causes": [
                {"cause": "模具回弹补偿不足", "probability": 0.3},
                {"cause": "材料性能波动", "probability": 0.25},
                {"cause": "冲压速度过快", "probability": 0.2},
                {"cause": "顶出机构问题", "probability": 0.15},
                {"cause": "温度影响", "probability": 0.1}
            ],
            "solutions": [
                "优化回弹补偿",
                "控制材料质量",
                "调整冲压速度",
                "优化顶出机构"
            ],
            "detection_method": "影像测量、治具检测",
            "impact": "装配困难、功能不良"
        }
    }

    DIE_LIFE_FACTORS = {
        "material": {
            "name": "材料硬度",
            "factor": {
                "soft": 1.5,
                "medium": 1.0,
                "hard": 0.6
            }
        },
        "punch_speed": {
            "name": "冲压速度",
            "factor": {
                "low": 1.2,
                "medium": 1.0,
                "high": 0.7
            }
        },
        "lubrication": {
            "name": "润滑条件",
            "factor": {
                "good": 1.3,
                "medium": 1.0,
                "poor": 0.5
            }
        },
        "die_material": {
            "name": "模具材料",
            "factor": {
                "SKH51": 1.5,
                "SKD11": 1.2,
                "Cr12": 1.0,
                "DC53": 1.3,
                "ASP60": 2.0
            }
        },
        "surface_treatment": {
            "name": "表面处理",
            "factor": {
                "none": 1.0,
                "TiN": 1.4,
                "TiCN": 1.5,
                "DLC": 1.8,
                "TiAlN": 1.6
            }
        }
    }

    INSPECTION_ITEMS = {
        "dimensional": {
            "name": "尺寸检查",
            "frequency": "每小时",
            "tools": ["影像测量仪", "卡尺", "千分尺"],
            "parameters": ["长度", "宽度", "厚度", "孔径", "折弯角度"]
        },
        "visual": {
            "name": "外观检查",
            "frequency": "100%",
            "tools": ["显微镜", "放大镜", "目视"],
            "parameters": ["毛刺", "裂纹", "起皱", "变形", "镀层缺陷"]
        },
        "functional": {
            "name": "功能测试",
            "frequency": "首件+每批",
            "tools": ["插拔力测试仪", "接触电阻测试仪"],
            "parameters": ["插入力", "拔出力", "接触电阻"]
        },
        "plating": {
            "name": "镀层检查",
            "frequency": "每批",
            "tools": ["测厚仪", "附着力测试仪", "盐雾试验机"],
            "parameters": ["镀层厚度", "附着力", "耐腐蚀性"]
        },
        "material": {
            "name": "材料性能",
            "frequency": "来料检验",
            "tools": ["硬度计", "拉伸试验机"],
            "parameters": ["硬度", "屈服强度", "抗拉强度", "延伸率"]
        }
    }

    def __init__(self):
        self._defects = self.DEFECT_DATABASE
        self._die_life_factors = self.DIE_LIFE_FACTORS
        self._inspection_items = self.INSPECTION_ITEMS

    def get_all_defects(self) -> Dict[str, dict]:
        """获取所有缺陷类型"""
        return self._defects

    def get_defect(self, defect_code: str) -> Optional[dict]:
        """获取特定缺陷信息"""
        return self._defects.get(defect_code)

    def diagnose_defect(self, symptoms: List[str]) -> List[dict]:
        """根据症状诊断缺陷原因"""
        results = []
        
        for code, defect in self._defects.items():
            score = 0
            matched_causes = []
            
            for cause in defect["causes"]:
                if any(symptom.lower() in cause["cause"].lower() for symptom in symptoms):
                    score += cause["probability"] * 100
                    matched_causes.append(cause["cause"])
            
            if score > 0:
                results.append({
                    "defect_code": code,
                    "defect_name": defect["name"],
                    "probability": score / len(symptoms),
                    "matched_causes": matched_causes,
                    "solutions": defect["solutions"],
                    "severity": defect["severity"]
                })
        
        results.sort(key=lambda x: -x["probability"])
        return results[:3]

    def predict_die_life(self, base_life: float, factors: dict) -> float:
        """预测模具寿命"""
        multiplier = 1.0
        
        for factor_type, value in factors.items():
            if factor_type in self._die_life_factors:
                factor_dict = self._die_life_factors[factor_type]["factor"]
                if value in factor_dict:
                    multiplier *= factor_dict[value]
        
        return base_life * multiplier

    def calculate_die_life(self, punch_diameter: float, material_thickness: float,
                          material_hardness: str, punch_speed: str,
                          lubrication: str, die_material: str,
                          surface_treatment: str = "none") -> float:
        """计算模具寿命"""
        base_life = self._calculate_base_life(punch_diameter, material_thickness)
        
        factors = {
            "material": material_hardness,
            "punch_speed": punch_speed,
            "lubrication": lubrication,
            "die_material": die_material,
            "surface_treatment": surface_treatment
        }
        
        return self.predict_die_life(base_life, factors)

    def _calculate_base_life(self, punch_diameter: float, material_thickness: float) -> float:
        """计算基础寿命"""
        if punch_diameter <= 2:
            base = 500000
        elif punch_diameter <= 5:
            base = 1000000
        elif punch_diameter <= 10:
            base = 1500000
        else:
            base = 2000000
        
        thickness_factor = max(0.5, 2 - material_thickness)
        
        return base * thickness_factor

    def get_inspection_plan(self) -> Dict[str, dict]:
        """获取检验计划"""
        return self._inspection_items

    def generate_quality_report(self, inspection_results: dict) -> dict:
        """生成质量报告"""
        report = {
            "summary": {
                "total_inspected": 0,
                "passed": 0,
                "failed": 0,
                "yield_rate": 0.0
            },
            "details": {},
            "issues": [],
            "suggestions": []
        }
        
        total_tests = 0
        passed_tests = 0
        
        for item_name, results in inspection_results.items():
            report["details"][item_name] = {
                "total": len(results),
                "passed": sum(1 for r in results if r.get("passed", False)),
                "failed": sum(1 for r in results if not r.get("passed", False))
            }
            total_tests += len(results)
            passed_tests += report["details"][item_name]["passed"]
            
            for result in results:
                if not result.get("passed", False):
                    report["issues"].append({
                        "item": item_name,
                        "parameter": result.get("parameter"),
                        "value": result.get("value"),
                        "spec": result.get("spec"),
                        "error": result.get("error")
                    })
        
        if total_tests > 0:
            report["summary"]["total_inspected"] = total_tests
            report["summary"]["passed"] = passed_tests
            report["summary"]["failed"] = total_tests - passed_tests
            report["summary"]["yield_rate"] = (passed_tests / total_tests) * 100
        
        if report["summary"]["yield_rate"] < 95:
            report["suggestions"].append("产线合格率低于95%，建议立即排查原因")
        
        for issue in report["issues"]:
            defect = self.diagnose_defect([issue.get("error", "")])
            if defect:
                report["suggestions"].extend(defect[0].get("solutions", []))
        
        return report

    def get_maintenance_schedule(self, current_count: float, expected_life: float) -> dict:
        """获取维护计划"""
        remaining = expected_life - current_count
        percentage_remaining = (remaining / expected_life) * 100
        
        schedule = {
            "current_count": current_count,
            "expected_life": expected_life,
            "remaining_count": remaining,
            "percentage_remaining": percentage_remaining,
            "status": "normal",
            "recommendations": []
        }
        
        if percentage_remaining < 10:
            schedule["status"] = "critical"
            schedule["recommendations"].append("立即更换模具或刃口")
            schedule["recommendations"].append("准备备用模具")
        elif percentage_remaining < 20:
            schedule["status"] = "warning"
            schedule["recommendations"].append("计划近期更换模具")
            schedule["recommendations"].append("检查备件库存")
        elif percentage_remaining < 30:
            schedule["status"] = "attention"
            schedule["recommendations"].append("加强巡检频率")
            schedule["recommendations"].append("准备维护计划")
        
        return schedule

    def get_defect_trend_analysis(self, defect_history: List[dict]) -> dict:
        """缺陷趋势分析"""
        if not defect_history:
            return {"trend": "stable", "defect_counts": {}, "suggestions": []}
        
        trend_analysis = {
            "trend": "stable",
            "defect_counts": {},
            "suggestions": []
        }
        
        defect_counts = {}
        for record in defect_history:
            defect_code = record.get("defect_code")
            if defect_code:
                defect_counts[defect_code] = defect_counts.get(defect_code, 0) + 1
        
        trend_analysis["defect_counts"] = defect_counts
        
        total_defects = sum(defect_counts.values())
        if total_defects > 0:
            most_common = max(defect_counts, key=defect_counts.get)
            most_common_count = defect_counts[most_common]
            
            if most_common_count / total_defects > 0.5:
                trend_analysis["trend"] = "concentrated"
                defect_info = self._defects.get(most_common)
                if defect_info:
                    trend_analysis["suggestions"].extend(defect_info["solutions"])
            
            recent_records = defect_history[-10:] if len(defect_history) > 10 else defect_history
            recent_count = sum(1 for r in recent_records if r.get("defect_code"))
            
            if recent_count > len(recent_records) * 0.3:
                trend_analysis["trend"] = "increasing"
                trend_analysis["suggestions"].append("缺陷率上升，建议立即排查")
        
        return trend_analysis

    def diagnose_terminal_defect(self, terminal_type: str, symptoms: List[str]) -> List[dict]:
        """诊断端子专属缺陷"""
        terminal_defects = self.TERMINAL_DEFECT_DATABASE.get(terminal_type)
        if not terminal_defects:
            return self.diagnose_defect(symptoms)
        
        results = []
        defects = terminal_defects.get("defects", {})
        
        for code, defect in defects.items():
            score = 0
            matched_causes = []
            
            for cause in defect["causes"]:
                if any(symptom.lower() in cause["cause"].lower() for symptom in symptoms):
                    score += cause["probability"] * 100
                    matched_causes.append(cause["cause"])
            
            if score > 0:
                results.append({
                    "defect_code": code,
                    "defect_name": defect["name"],
                    "probability": score / len(symptoms),
                    "matched_causes": matched_causes,
                    "solutions": defect["solutions"],
                    "severity": defect["severity"],
                    "detection_method": defect["detection_method"],
                    "impact": defect["impact"]
                })
        
        results.sort(key=lambda x: -x["probability"])
        
        if not results:
            return self.diagnose_defect(symptoms)
        
        return results[:3]

    def get_terminal_defects(self, terminal_type: str) -> Optional[dict]:
        """获取特定端子类型的缺陷库"""
        return self.TERMINAL_DEFECT_DATABASE.get(terminal_type)

    def calculate_process_capability(self, measurements: List[float], spec_low: float, 
                                    spec_high: float) -> dict:
        """计算过程能力指数"""
        if len(measurements) < 5:
            return {
                "error": "样本数量不足，至少需要5个测量值",
                "status": "invalid"
            }
        
        mean = statistics.mean(measurements)
        std_dev = statistics.stdev(measurements) if len(measurements) > 1 else 0
        
        if std_dev == 0:
            cp = float('inf')
            cpu = float('inf') if mean <= spec_high else 0
            cpl = float('inf') if mean >= spec_low else 0
        else:
            cp = (spec_high - spec_low) / (6 * std_dev)
            cpu = (spec_high - mean) / (3 * std_dev)
            cpl = (mean - spec_low) / (3 * std_dev)
        
        cpk = min(cpu, cpl)
        
        cp_status = self._get_cp_status(cp)
        cpk_status = self._get_cpk_status(cpk)
        
        return {
            "mean": round(mean, 4),
            "std_dev": round(std_dev, 6),
            "spec_low": spec_low,
            "spec_high": spec_high,
            "cp": round(cp, 2),
            "cp_status": cp_status,
            "cpu": round(cpu, 2),
            "cpl": round(cpl, 2),
            "cpk": round(cpk, 2),
            "cpk_status": cpk_status,
            "sample_size": len(measurements),
            "status": "valid"
        }

    def _get_cp_status(self, cp: float) -> str:
        """获取CP状态"""
        if cp >= 1.67:
            return "优秀 - 过程能力充分"
        elif cp >= 1.33:
            return "良好 - 过程能力满足要求"
        elif cp >= 1.0:
            return "一般 - 过程能力勉强满足"
        else:
            return "不足 - 过程能力不足"

    def _get_cpk_status(self, cpk: float) -> str:
        """获取CPK状态"""
        if cpk >= 1.67:
            return "优秀 - 过程能力充分且稳定"
        elif cpk >= 1.33:
            return "良好 - 过程能力满足要求"
        elif cpk >= 1.0:
            return "一般 - 过程能力勉强满足，需监控"
        else:
            return "不足 - 过程能力不足，需改进"

    def generate_process_capability_report(self, param_name: str, measurements: List[float],
                                          spec_low: float, spec_high: float,
                                          unit: str = "mm") -> dict:
        """生成过程能力分析报告"""
        pc_result = self.calculate_process_capability(measurements, spec_low, spec_high)
        
        if pc_result.get("status") != "valid":
            return pc_result
        
        report = {
            "parameter": param_name,
            "unit": unit,
            "sample_size": pc_result["sample_size"],
            "specification": {
                "lower": spec_low,
                "upper": spec_high,
                "tolerance": spec_high - spec_low
            },
            "statistics": {
                "mean": pc_result["mean"],
                "std_dev": pc_result["std_dev"],
                "min": min(measurements),
                "max": max(measurements),
                "range": max(measurements) - min(measurements)
            },
            "capability": {
                "cp": pc_result["cp"],
                "cp_status": pc_result["cp_status"],
                "cpu": pc_result["cpu"],
                "cpl": pc_result["cpl"],
                "cpk": pc_result["cpk"],
                "cpk_status": pc_result["cpk_status"]
            },
            "analysis": self._analyze_capability(pc_result),
            "suggestions": self._generate_pc_suggestions(pc_result)
        }
        
        return report

    def _analyze_capability(self, pc_result: dict) -> str:
        """分析过程能力"""
        cp = pc_result["cp"]
        cpk = pc_result["cpk"]
        
        if cp >= 1.33 and cpk >= 1.33:
            return "过程能力优秀，过程稳定且有足够的工艺裕度。"
        elif cp >= 1.33 and cpk < 1.33:
            return "过程潜在能力充足，但实际表现不佳，可能存在偏移问题。"
        elif cp < 1.33 and cpk >= 1.33:
            return "过程实际表现尚可，但潜在能力不足，需关注变差来源。"
        elif cp >= 1.0 and cpk >= 1.0:
            return "过程能力勉强满足要求，需要加强监控。"
        else:
            return "过程能力不足，需要立即采取改进措施。"

    def _generate_pc_suggestions(self, pc_result: dict) -> List[str]:
        """生成过程能力改进建议"""
        suggestions = []
        cp = pc_result["cp"]
        cpk = pc_result["cpk"]
        cpu = pc_result["cpu"]
        cpl = pc_result["cpl"]
        
        if cp < 1.0:
            suggestions.append("过程能力不足(CP<1.0)，建议：")
            suggestions.append("  - 分析并减少过程变差来源")
            suggestions.append("  - 优化工艺参数")
            suggestions.append("  - 检查设备精度")
            suggestions.append("  - 考虑改进模具设计")
        
        if cpk < 1.0:
            suggestions.append("过程能力不足(CPK<1.0)，建议：")
            suggestions.append("  - 检查过程均值是否偏移")
            suggestions.append("  - 调整工艺中心")
            suggestions.append("  - 加强过程监控")
        
        if cp >= 1.33 and cpk < 1.33:
            suggestions.append("过程存在偏移(CP>=1.33但CPK<1.33)，建议：")
            if cpu < cpl:
                suggestions.append("  - 均值偏向规格上限，建议向下调整")
            else:
                suggestions.append("  - 均值偏向规格下限，建议向上调整")
        
        if cpu < 1.0:
            suggestions.append(f"上规格能力不足(CPU={cpu:.2f})，建议关注上规格限")
        
        if cpl < 1.0:
            suggestions.append(f"下规格能力不足(CPL={cpl:.2f})，建议关注下规格限")
        
        if cp >= 1.67 and cpk >= 1.67:
            suggestions.append("过程能力优秀，建议维持当前状态并持续监控")
        
        return suggestions

    def calculate_quality_cost(self, defect_rate: float, unit_cost: float, 
                              production_volume: int) -> dict:
        """计算质量成本"""
        defective_units = int(production_volume * defect_rate)
        scrap_cost = defective_units * unit_cost
        
        rework_rate = defect_rate * 0.3
        rework_units = int(production_volume * rework_rate)
        rework_cost = rework_units * unit_cost * 0.2
        
        inspection_cost = production_volume * 0.05
        
        opportunity_cost = defective_units * unit_cost * 2
        
        total_quality_cost = scrap_cost + rework_cost + inspection_cost + opportunity_cost
        
        return {
            "defect_rate": defect_rate * 100,
            "defective_units": defective_units,
            "scrap_cost": round(scrap_cost, 2),
            "rework_cost": round(rework_cost, 2),
            "inspection_cost": round(inspection_cost, 2),
            "opportunity_cost": round(opportunity_cost, 2),
            "total_quality_cost": round(total_quality_cost, 2),
            "cost_per_unit": round(total_quality_cost / production_volume, 4),
            "suggestions": [
                f"当前缺陷率{defect_rate*100:.2f}%，建议采取措施将缺陷率降低至{defect_rate*100*0.5:.2f}%以下",
                f"预计可节省质量成本约{total_quality_cost*0.5:.2f}元"
            ]
        }