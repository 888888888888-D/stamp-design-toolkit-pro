"""
端子材料与电镀知识库
提供端子专用的材料库、电镀工艺、智能选型、安规合规指引等功能
支持小家电端子全流程材料管理
"""

from typing import Dict, List, Optional, Any


class TerminalMaterialKnowledge:
    """端子材料与电镀知识库"""

    TERMINAL_MATERIALS = {
        "C5191": {
            "name": "磷青铜",
            "grade": "C5191",
            "density": 8.8,
            "yield_strength": 450,
            "tensile_strength": 620,
            "elongation": 8,
            "hardness": "HRB95-105",
            "conductivity": 18,
            "thermal_conductivity": 80,
            "k_factor": 0.33,
            "spring_back_factor": 0.85,
            "price": 85,
            "description": "高弹性磷青铜，适用于高要求端子",
            "applications": ["连接器端子", "插座弹片", "继电器触点"],
            "plating_compatibility": ["Sn", "SnCu", "Au", "Ag", "Ni"],
            "safety_standards": ["RoHS", "REACH", "ISO 10303-238"]
        },
        "C5210": {
            "name": "磷青铜",
            "grade": "C5210",
            "density": 8.8,
            "yield_strength": 500,
            "tensile_strength": 680,
            "elongation": 5,
            "hardness": "HRB100-110",
            "conductivity": 16,
            "thermal_conductivity": 75,
            "k_factor": 0.32,
            "spring_back_factor": 0.88,
            "price": 90,
            "description": "高强度磷青铜，适用于高应力端子",
            "applications": ["重载连接器", "汽车端子", "开关触点"],
            "plating_compatibility": ["Sn", "SnCu", "Au", "Ag", "Ni"],
            "safety_standards": ["RoHS", "REACH", "ISO 10303-238"]
        },
        "C17200": {
            "name": "铍铜",
            "grade": "C17200",
            "density": 8.25,
            "yield_strength": 1100,
            "tensile_strength": 1250,
            "elongation": 4,
            "hardness": "HRC38-42",
            "conductivity": 22,
            "thermal_conductivity": 105,
            "k_factor": 0.30,
            "spring_back_factor": 0.92,
            "price": 280,
            "description": "超高强度铍铜，弹性极佳",
            "applications": ["高频连接器", "精密端子", "航空航天端子"],
            "plating_compatibility": ["Au", "Ag", "Ni", "Pd"],
            "safety_standards": ["RoHS", "REACH", "ISO 10303-238", "FDA"]
        },
        "C1020": {
            "name": "电解铜",
            "grade": "C1020",
            "density": 8.94,
            "yield_strength": 120,
            "tensile_strength": 220,
            "elongation": 45,
            "hardness": "HRB40",
            "conductivity": 100,
            "thermal_conductivity": 401,
            "k_factor": 0.40,
            "spring_back_factor": 0.60,
            "price": 65,
            "description": "高导电纯铜，延展性好",
            "applications": ["低压端子", "接地端子", "大电流端子"],
            "plating_compatibility": ["Sn", "Ni", "Cu"],
            "safety_standards": ["RoHS", "REACH", "ISO 10303-238"]
        },
        "C7025": {
            "name": "铜镍硅合金",
            "grade": "C7025",
            "density": 8.9,
            "yield_strength": 650,
            "tensile_strength": 750,
            "elongation": 6,
            "hardness": "HRB105-115",
            "conductivity": 35,
            "thermal_conductivity": 130,
            "k_factor": 0.34,
            "spring_back_factor": 0.86,
            "price": 120,
            "description": "高性能铜合金，综合性能优异",
            "applications": ["汽车电子端子", "高速连接器", "5G基站端子"],
            "plating_compatibility": ["Sn", "SnCu", "Au", "Ag", "Ni", "Pd"],
            "safety_standards": ["RoHS", "REACH", "ISO 10303-238"]
        },
        "C7521": {
            "name": "白铜",
            "grade": "C7521",
            "density": 8.9,
            "yield_strength": 400,
            "tensile_strength": 550,
            "elongation": 10,
            "hardness": "HRB85-95",
            "conductivity": 12,
            "thermal_conductivity": 50,
            "k_factor": 0.35,
            "spring_back_factor": 0.82,
            "price": 75,
            "description": "耐腐蚀性好，外观美观",
            "applications": ["连接器外壳", "屏蔽件", "装饰件"],
            "plating_compatibility": ["Sn", "Ni", "Au"],
            "safety_standards": ["RoHS", "REACH", "ISO 10303-238"]
        },
        "SPTE": {
            "name": "镀锡磷青铜",
            "grade": "SPTE",
            "density": 8.8,
            "yield_strength": 420,
            "tensile_strength": 580,
            "elongation": 10,
            "hardness": "HRB90-100",
            "conductivity": 18,
            "thermal_conductivity": 80,
            "k_factor": 0.33,
            "spring_back_factor": 0.84,
            "price": 95,
            "description": "预镀锡磷青铜带",
            "applications": ["连接器端子", "端子排", "接插件"],
            "plating_compatibility": ["Sn", "Au", "Ag"],
            "safety_standards": ["RoHS", "REACH", "ISO 10303-238"]
        },
        "SUS301": {
            "name": "不锈钢",
            "grade": "SUS301",
            "density": 7.93,
            "yield_strength": 500,
            "tensile_strength": 800,
            "elongation": 15,
            "hardness": "HRB95-105",
            "conductivity": 2,
            "thermal_conductivity": 16,
            "k_factor": 0.35,
            "spring_back_factor": 0.88,
            "price": 45,
            "description": "不锈钢弹片材料",
            "applications": ["卡扣", "弹簧接触件", "腐蚀环境端子"],
            "plating_compatibility": ["Ni", "Zn", "passivation"],
            "safety_standards": ["RoHS", "REACH", "ISO 10303-238", "FDA"]
        },
        "H62": {
            "name": "黄铜",
            "grade": "H62",
            "density": 8.43,
            "yield_strength": 300,
            "tensile_strength": 450,
            "elongation": 30,
            "hardness": "HRB65-75",
            "conductivity": 28,
            "thermal_conductivity": 120,
            "k_factor": 0.36,
            "spring_back_factor": 0.75,
            "price": 70,
            "description": "普通黄铜，成本低，易加工",
            "applications": ["电源插片", "端子基座", "连接器外壳"],
            "plating_compatibility": ["Sn", "Ni", "Cu"],
            "safety_standards": ["RoHS", "REACH", "ISO 10303-238"]
        },
        "H65": {
            "name": "黄铜",
            "grade": "H65",
            "density": 8.47,
            "yield_strength": 280,
            "tensile_strength": 420,
            "elongation": 35,
            "hardness": "HRB60-70",
            "conductivity": 32,
            "thermal_conductivity": 130,
            "k_factor": 0.37,
            "spring_back_factor": 0.72,
            "price": 72,
            "description": "高铜黄铜，延展性好",
            "applications": ["冲压端子", "接线端子", "端子排"],
            "plating_compatibility": ["Sn", "Ni", "Cu"],
            "safety_standards": ["RoHS", "REACH", "ISO 10303-238"]
        },
        "C2680": {
            "name": "黄铜",
            "grade": "C2680",
            "density": 8.5,
            "yield_strength": 290,
            "tensile_strength": 430,
            "elongation": 32,
            "hardness": "HRB62-72",
            "conductivity": 30,
            "thermal_conductivity": 125,
            "k_factor": 0.36,
            "spring_back_factor": 0.73,
            "price": 78,
            "description": "优质黄铜，性能稳定",
            "applications": ["精密端子", "连接器配件", "接插件"],
            "plating_compatibility": ["Sn", "Ni", "Cu", "SnCu"],
            "safety_standards": ["RoHS", "REACH", "ISO 10303-238"]
        },
        "T2": {
            "name": "紫铜",
            "grade": "T2",
            "density": 8.93,
            "yield_strength": 110,
            "tensile_strength": 200,
            "elongation": 50,
            "hardness": "HRB35",
            "conductivity": 102,
            "thermal_conductivity": 405,
            "k_factor": 0.42,
            "spring_back_factor": 0.58,
            "price": 68,
            "description": "高导电紫铜，导电性接近纯铜",
            "applications": ["大电流端子", "接地端子", "母排"],
            "plating_compatibility": ["Sn", "Ni", "Cu", "Ag"],
            "safety_standards": ["RoHS", "REACH", "ISO 10303-238"]
        },
        "C1100": {
            "name": "纯铜",
            "grade": "C1100",
            "density": 8.93,
            "yield_strength": 100,
            "tensile_strength": 195,
            "elongation": 55,
            "hardness": "HRB32",
            "conductivity": 105,
            "thermal_conductivity": 408,
            "k_factor": 0.43,
            "spring_back_factor": 0.55,
            "price": 66,
            "description": "高纯度电解铜，导电性能最优",
            "applications": ["超高频连接器", "高导电端子", "电池连接片"],
            "plating_compatibility": ["Sn", "Ni", "Cu", "Au", "Ag"],
            "safety_standards": ["RoHS", "REACH", "ISO 10303-238", "FDA"]
        },
        "SUS304": {
            "name": "不锈钢",
            "grade": "SUS304",
            "density": 7.93,
            "yield_strength": 205,
            "tensile_strength": 520,
            "elongation": 40,
            "hardness": "HRB70-85",
            "conductivity": 1.5,
            "thermal_conductivity": 16,
            "k_factor": 0.35,
            "spring_back_factor": 0.80,
            "price": 48,
            "description": "通用不锈钢，耐腐蚀性好",
            "applications": ["卡扣", "外壳", "非导电接触件"],
            "plating_compatibility": ["Ni", "passivation"],
            "safety_standards": ["RoHS", "REACH", "ISO 10303-238", "FDA"]
        },
        "C19400": {
            "name": "铜铁合金",
            "grade": "C19400",
            "density": 8.85,
            "yield_strength": 350,
            "tensile_strength": 450,
            "elongation": 15,
            "hardness": "HRB75-85",
            "conductivity": 85,
            "thermal_conductivity": 340,
            "k_factor": 0.38,
            "spring_back_factor": 0.70,
            "price": 75,
            "description": "高导电铜铁合金，强度适中",
            "applications": ["接插件", "端子", "连接器"],
            "plating_compatibility": ["Sn", "SnCu", "Ni"],
            "safety_standards": ["RoHS", "REACH", "ISO 10303-238"]
        }
    }

    PLATING_PROCESSES = {
        "Sn": {
            "name": "纯锡电镀",
            "thickness_options": ["0.8μm", "1.2μm", "2.0μm", "3.0μm", "5.0μm"],
            "default_thickness": "2.0μm",
            "price_per_um": 0.8,
            "hardness": "HV150-180",
            "contact_resistance": "<5mΩ",
            "solderability": "excellent",
            "corrosion_resistance": "good",
            "applications": ["通用端子", "PCB连接器", "汽车端子"],
            "notes": "注意锡须问题，可选用SnCu合金"
        },
        "SnCu": {
            "name": "锡铜合金电镀",
            "thickness_options": ["0.8μm", "1.2μm", "2.0μm", "3.0μm"],
            "default_thickness": "2.0μm",
            "price_per_um": 1.0,
            "hardness": "HV180-220",
            "contact_resistance": "<5mΩ",
            "solderability": "excellent",
            "corrosion_resistance": "good",
            "applications": ["高可靠性端子", "汽车电子", "消费电子"],
            "notes": "有效抑制锡须生长"
        },
        "Au": {
            "name": "金电镀",
            "thickness_options": ["0.05μm", "0.1μm", "0.2μm", "0.5μm", "1.0μm"],
            "default_thickness": "0.1μm",
            "price_per_um": 80.0,
            "hardness": "HV100-120",
            "contact_resistance": "<2mΩ",
            "solderability": "good",
            "corrosion_resistance": "excellent",
            "applications": ["高频连接器", "航空航天", "医疗设备"],
            "notes": "通常需要Ni打底"
        },
        "Ag": {
            "name": "银电镀",
            "thickness_options": ["0.5μm", "1.0μm", "2.0μm"],
            "default_thickness": "1.0μm",
            "price_per_um": 15.0,
            "hardness": "HV60-80",
            "contact_resistance": "<1mΩ",
            "solderability": "excellent",
            "corrosion_resistance": "fair",
            "applications": ["高频信号端子", "大电流端子", "继电器"],
            "notes": "注意硫化问题，可考虑防变色处理"
        },
        "Ni": {
            "name": "镍电镀",
            "thickness_options": ["1.0μm", "2.0μm", "5.0μm", "10μm"],
            "default_thickness": "2.0μm",
            "price_per_um": 0.5,
            "hardness": "HV300-400",
            "contact_resistance": ">10mΩ",
            "solderability": "poor",
            "corrosion_resistance": "excellent",
            "applications": ["打底镀层", "耐腐蚀要求", "磁性屏蔽"],
            "notes": "通常作为中间层使用"
        },
        "Pd": {
            "name": "钯电镀",
            "thickness_options": ["0.1μm", "0.2μm", "0.5μm"],
            "default_thickness": "0.2μm",
            "price_per_um": 35.0,
            "hardness": "HV250-300",
            "contact_resistance": "<3mΩ",
            "solderability": "good",
            "corrosion_resistance": "excellent",
            "applications": ["高可靠连接器", "医疗设备", "恶劣环境"],
            "notes": "可替代部分金镀层应用"
        },
        "SnNi": {
            "name": "锡镍合金电镀",
            "thickness_options": ["1.0μm", "2.0μm", "3.0μm"],
            "default_thickness": "2.0μm",
            "price_per_um": 1.5,
            "hardness": "HV200-250",
            "contact_resistance": "<8mΩ",
            "solderability": "good",
            "corrosion_resistance": "excellent",
            "applications": ["高耐蚀端子", "汽车户外应用", "工业连接器"],
            "notes": "良好的耐腐蚀性和耐磨性"
        },
        "Zn": {
            "name": "锌电镀",
            "thickness_options": ["5μm", "8μm", "12μm", "20μm"],
            "default_thickness": "8μm",
            "price_per_um": 0.3,
            "hardness": "HV80-120",
            "contact_resistance": ">20mΩ",
            "solderability": "poor",
            "corrosion_resistance": "good",
            "applications": ["钢铁件防腐", "屏蔽外壳", "非导电接触件"],
            "notes": "通常需要钝化处理"
        }
    }

    APPLICATION_REQUIREMENTS = {
        "automotive": {
            "name": "汽车电子",
            "temperature_range": "-40~150°C",
            "humidity_resistance": "95% RH",
            "vibration_resistance": "10-2000Hz",
            "cycle_requirement": "10000+",
            "recommended_materials": ["C5191", "C5210", "C7025"],
            "recommended_platings": ["SnCu", "Sn", "Au"]
        },
        "consumer": {
            "name": "消费电子",
            "temperature_range": "-20~85°C",
            "humidity_resistance": "85% RH",
            "vibration_resistance": "10-1000Hz",
            "cycle_requirement": "1000+",
            "recommended_materials": ["C5191", "SPTE", "C1020"],
            "recommended_platings": ["Sn", "SnCu", "Ni"]
        },
        "industrial": {
            "name": "工业控制",
            "temperature_range": "-40~125°C",
            "humidity_resistance": "95% RH",
            "vibration_resistance": "5-500Hz",
            "cycle_requirement": "5000+",
            "recommended_materials": ["C5210", "C7025", "C17200"],
            "recommended_platings": ["SnCu", "Au", "Pd"]
        },
        "aerospace": {
            "name": "航空航天",
            "temperature_range": "-55~175°C",
            "humidity_resistance": "95% RH",
            "vibration_resistance": "10-2000Hz",
            "cycle_requirement": "100000+",
            "recommended_materials": ["C17200", "C7025"],
            "recommended_platings": ["Au", "Pd", "Ag"]
        },
        "telecom": {
            "name": "通信设备",
            "temperature_range": "-40~85°C",
            "humidity_resistance": "95% RH",
            "vibration_resistance": "10-500Hz",
            "cycle_requirement": "5000+",
            "recommended_materials": ["C7025", "C5191"],
            "recommended_platings": ["SnCu", "Au", "Ag"]
        },
        "medical": {
            "name": "医疗设备",
            "temperature_range": "-40~125°C",
            "humidity_resistance": "95% RH",
            "vibration_resistance": "5-500Hz",
            "cycle_requirement": "10000+",
            "recommended_materials": ["C17200", "C7025", "SUS301"],
            "recommended_platings": ["Au", "Pd", "Ni"]
        }
    }

    def __init__(self):
        self._materials = self.TERMINAL_MATERIALS
        self._plating_processes = self.PLATING_PROCESSES
        self._application_requirements = self.APPLICATION_REQUIREMENTS

    def get_all_materials(self) -> Dict[str, dict]:
        """获取所有材料信息"""
        return self._materials

    def get_material(self, material_code: str) -> Optional[dict]:
        """获取特定材料信息"""
        return self._materials.get(material_code)

    def search_materials(self, criteria: dict) -> List[dict]:
        """根据条件搜索材料"""
        results = []
        for code, info in self._materials.items():
            match = True
            if "min_yield" in criteria and info["yield_strength"] < criteria["min_yield"]:
                match = False
            if "min_conductivity" in criteria and info["conductivity"] < criteria["min_conductivity"]:
                match = False
            if "max_price" in criteria and info["price"] > criteria["max_price"]:
                match = False
            if "application" in criteria:
                if criteria["application"] not in info["applications"]:
                    match = False
            if match:
                results.append({"code": code, **info})
        return results

    def get_all_platings(self) -> Dict[str, dict]:
        """获取所有电镀工艺"""
        return self._plating_processes

    def get_plating(self, plating_code: str) -> Optional[dict]:
        """获取特定电镀工艺"""
        return self._plating_processes.get(plating_code)

    def calculate_plating_cost(self, plating_code: str, thickness: float, area: float) -> float:
        """计算电镀成本"""
        plating = self._plating_processes.get(plating_code)
        if not plating:
            return 0.0
        return plating["price_per_um"] * thickness * area / 100

    def get_application_requirements(self, application_type: str) -> Optional[dict]:
        """获取应用场景要求"""
        return self._application_requirements.get(application_type)

    def smart_select_material(self, requirements: dict) -> List[dict]:
        """智能材料选型"""
        criteria = {}
        
        if "min_yield_strength" in requirements:
            criteria["min_yield"] = requirements["min_yield_strength"]
        if "min_conductivity" in requirements:
            criteria["min_conductivity"] = requirements["min_conductivity"]
        if "max_cost" in requirements:
            criteria["max_price"] = requirements["max_cost"]
        if "application" in requirements:
            criteria["application"] = requirements["application"]

        candidates = self.search_materials(criteria)
        
        candidates.sort(key=lambda x: (x["yield_strength"], -x["conductivity"], x["price"]))
        
        return candidates[:3]

    def smart_select_plating(self, material_code: str, requirements: dict) -> List[dict]:
        """智能电镀选型"""
        material = self._materials.get(material_code)
        if not material:
            return []

        compatible_platings = material.get("plating_compatibility", [])
        candidates = []

        for code in compatible_platings:
            plating = self._plating_processes.get(code)
            if plating:
                score = 0
                
                if requirements.get("high_conductivity") and plating["contact_resistance"] == "<2mΩ":
                    score += 3
                elif plating["contact_resistance"] == "<5mΩ":
                    score += 2
                
                if requirements.get("high_corrosion_resistance"):
                    if plating["corrosion_resistance"] == "excellent":
                        score += 3
                    elif plating["corrosion_resistance"] == "good":
                        score += 2
                
                if requirements.get("good_solderability"):
                    if plating["solderability"] == "excellent":
                        score += 3
                    elif plating["solderability"] == "good":
                        score += 2
                
                if requirements.get("cost_sensitive"):
                    avg_cost = plating["price_per_um"] * float(plating["default_thickness"].replace("μm", ""))
                    if avg_cost < 2:
                        score += 3
                    elif avg_cost < 10:
                        score += 2
                
                candidates.append({
                    "code": code,
                    **plating,
                    "score": score
                })

        candidates.sort(key=lambda x: -x["score"])
        return candidates[:3]

    def get_material_comparison(self, material_codes: List[str]) -> Dict[str, dict]:
        """材料对比"""
        result = {}
        for code in material_codes:
            material = self._materials.get(code)
            if material:
                result[code] = {
                    "name": material["name"],
                    "yield_strength": material["yield_strength"],
                    "tensile_strength": material["tensile_strength"],
                    "conductivity": material["conductivity"],
                    "price": material["price"],
                    "hardness": material["hardness"]
                }
        return result

    def get_plating_comparison(self, plating_codes: List[str]) -> Dict[str, dict]:
        """电镀工艺对比"""
        result = {}
        for code in plating_codes:
            plating = self._plating_processes.get(code)
            if plating:
                result[code] = {
                    "name": plating["name"],
                    "contact_resistance": plating["contact_resistance"],
                    "corrosion_resistance": plating["corrosion_resistance"],
                    "solderability": plating["solderability"],
                    "price_per_um": plating["price_per_um"]
                }
        return result

    def get_material_properties_for_calculation(self, material_code: str) -> Dict[str, float]:
        """获取材料计算所需属性"""
        material = self._materials.get(material_code)
        if not material:
            return {}
        
        return {
            "k_factor": material["k_factor"],
            "spring_back_factor": material["spring_back_factor"],
            "yield_strength": material["yield_strength"],
            "tensile_strength": material["tensile_strength"],
            "density": material["density"]
        }

    SAFETY_STANDARDS = {
        "RoHS": {
            "name": "RoHS指令",
            "description": "限制有害物质指令",
            "restricted_substances": ["铅", "汞", "镉", "六价铬", "多溴联苯", "多溴二苯醚"],
            "applicable_to": ["所有电子电气产品"],
            "compliance_requirement": "有害物质含量不超过限值",
            "notes": "适用于欧盟市场销售的产品"
        },
        "REACH": {
            "name": "REACH法规",
            "description": "化学品注册、评估、授权和限制法规",
            "restricted_substances": ["SVHC物质清单"],
            "applicable_to": ["所有化学物质和产品"],
            "compliance_requirement": "SVHC物质含量不超过0.1%",
            "notes": "适用于欧盟市场"
        },
        "FDA": {
            "name": "FDA认证",
            "description": "美国食品药品监督管理局认证",
            "restricted_substances": ["重金属", "有害物质"],
            "applicable_to": ["医疗设备", "食品接触材料"],
            "compliance_requirement": "符合FDA食品接触材料标准",
            "notes": "适用于美国市场医疗和食品接触产品"
        },
        "ISO 10303-238": {
            "name": "ISO 10303-238",
            "description": "金属材料数据交换标准",
            "restricted_substances": [],
            "applicable_to": ["金属材料"],
            "compliance_requirement": "材料数据符合标准格式",
            "notes": "国际标准"
        },
        "IEC 60335": {
            "name": "IEC 60335",
            "description": "家用电器安全标准",
            "restricted_substances": [],
            "applicable_to": ["家用电器"],
            "compliance_requirement": "符合电气安全要求",
            "notes": "国际电工委员会标准"
        },
        "GB 4943": {
            "name": "GB 4943",
            "description": "信息技术设备安全标准",
            "restricted_substances": [],
            "applicable_to": ["信息技术设备"],
            "compliance_requirement": "符合电气安全要求",
            "notes": "中国国家标准"
        },
        "UL 94": {
            "name": "UL 94",
            "description": "塑料燃烧性标准",
            "restricted_substances": [],
            "applicable_to": ["塑料材料"],
            "compliance_requirement": "符合阻燃等级要求",
            "notes": "美国安全认证标准"
        },
        "CCC": {
            "name": "CCC认证",
            "description": "中国强制性产品认证",
            "restricted_substances": [],
            "applicable_to": ["电子电气产品"],
            "compliance_requirement": "符合安全标准",
            "notes": "中国市场强制认证"
        }
    }

    SMALL_APPLIANCE_REQUIREMENTS = {
        "kitchen": {
            "category": "厨房电器",
            "examples": ["电饭煲", "电水壶", "微波炉", "咖啡机"],
            "temperature_range": "-10~150°C",
            "humidity_resistance": "95% RH",
            "required_standards": ["RoHS", "REACH", "IEC 60335", "CCC"],
            "recommended_materials": ["C5191", "H62", "C1020", "SPTE"],
            "recommended_platings": ["Sn", "SnCu", "Ni"]
        },
        "cleaning": {
            "category": "清洁电器",
            "examples": ["吸尘器", "扫地机器人", "洗衣机"],
            "temperature_range": "-20~100°C",
            "humidity_resistance": "90% RH",
            "required_standards": ["RoHS", "REACH", "IEC 60335", "CCC"],
            "recommended_materials": ["C5191", "C7025", "SUS301"],
            "recommended_platings": ["Sn", "SnCu", "Ni"]
        },
        "personal_care": {
            "category": "个人护理电器",
            "examples": ["电动牙刷", "吹风机", "剃须刀"],
            "temperature_range": "-10~85°C",
            "humidity_resistance": "85% RH",
            "required_standards": ["RoHS", "REACH", "IEC 60335", "CCC"],
            "recommended_materials": ["C5191", "C17200", "SUS301"],
            "recommended_platings": ["Sn", "Au", "Ag"]
        },
        "home_entertainment": {
            "category": "影音娱乐电器",
            "examples": ["电视", "音响", "游戏机"],
            "temperature_range": "-10~70°C",
            "humidity_resistance": "80% RH",
            "required_standards": ["RoHS", "REACH", "GB 4943", "CCC"],
            "recommended_materials": ["C7025", "C5191", "C1020"],
            "recommended_platings": ["SnCu", "Au", "Ag"]
        },
        "climate_control": {
            "category": "环境控制电器",
            "examples": ["空调", "加湿器", "空气净化器"],
            "temperature_range": "-20~80°C",
            "humidity_resistance": "95% RH",
            "required_standards": ["RoHS", "REACH", "IEC 60335", "CCC"],
            "recommended_materials": ["C5191", "H62", "SUS304"],
            "recommended_platings": ["Sn", "Ni"]
        }
    }

    def get_safety_standard_info(self, standard_code: str) -> Optional[dict]:
        """获取安规标准信息"""
        return self.SAFETY_STANDARDS.get(standard_code)

    def get_all_safety_standards(self) -> Dict[str, dict]:
        """获取所有安规标准"""
        return self.SAFETY_STANDARDS

    def check_material_compliance(self, material_code: str, standards: List[str]) -> dict:
        """检查材料合规性"""
        material = self._materials.get(material_code)
        if not material:
            return {"status": "error", "message": "材料不存在"}

        material_standards = material.get("safety_standards", [])
        compliance_result = {
            "material_code": material_code,
            "material_name": material["name"],
            "compliance": [],
            "non_compliant": [],
            "status": "compliant"
        }

        for standard in standards:
            if standard in material_standards:
                compliance_result["compliance"].append({
                    "standard": standard,
                    "status": "compliant",
                    "info": self.SAFETY_STANDARDS.get(standard, {}).get("description", "未知标准")
                })
            else:
                compliance_result["non_compliant"].append({
                    "standard": standard,
                    "status": "non_compliant",
                    "info": self.SAFETY_STANDARDS.get(standard, {}).get("description", "未知标准")
                })
                compliance_result["status"] = "non_compliant"

        return compliance_result

    def get_small_appliance_requirements(self, category: str) -> Optional[dict]:
        """获取小家电类别要求"""
        return self.SMALL_APPLIANCE_REQUIREMENTS.get(category)

    def get_all_small_appliance_categories(self) -> Dict[str, dict]:
        """获取所有小家电类别"""
        return self.SMALL_APPLIANCE_REQUIREMENTS

    def smart_select_for_appliance(self, appliance_category: str) -> dict:
        """根据小家电类别智能选型"""
        requirements = self.SMALL_APPLIANCE_REQUIREMENTS.get(appliance_category)
        if not requirements:
            return {"error": "未知的小家电类别"}

        materials = []
        for code in requirements.get("recommended_materials", []):
            mat = self._materials.get(code)
            if mat:
                materials.append({"code": code, **mat})

        platings = []
        for code in requirements.get("recommended_platings", []):
            plat = self._plating_processes.get(code)
            if plat:
                platings.append({"code": code, **plat})

        return {
            "category": requirements["category"],
            "examples": requirements["examples"],
            "temperature_range": requirements["temperature_range"],
            "humidity_resistance": requirements["humidity_resistance"],
            "required_standards": requirements["required_standards"],
            "recommended_materials": materials,
            "recommended_platings": platings
        }

    def generate_compliance_report(self, material_code: str, plating_code: str, 
                                  appliance_category: str) -> dict:
        """生成合规性报告"""
        material = self._materials.get(material_code)
        plating = self._plating_processes.get(plating_code)
        requirements = self.SMALL_APPLIANCE_REQUIREMENTS.get(appliance_category)

        report = {
            "material": {
                "code": material_code,
                "name": material["name"] if material else "未知",
                "compliance": {}
            },
            "plating": {
                "code": plating_code,
                "name": plating["name"] if plating else "未知"
            },
            "appliance_category": appliance_category,
            "required_standards": requirements["required_standards"] if requirements else [],
            "compliance_summary": {},
            "recommendations": []
        }

        if material and requirements:
            for standard in requirements["required_standards"]:
                compliant = standard in material.get("safety_standards", [])
                report["material"]["compliance"][standard] = {
                    "status": "compliant" if compliant else "non_compliant",
                    "description": self.SAFETY_STANDARDS.get(standard, {}).get("description", "")
                }

        all_compliant = all(
            status["status"] == "compliant" 
            for status in report["material"]["compliance"].values()
        )
        report["compliance_summary"]["overall_status"] = "compliant" if all_compliant else "non_compliant"
        report["compliance_summary"]["compliant_count"] = sum(
            1 for status in report["material"]["compliance"].values() 
            if status["status"] == "compliant"
        )
        report["compliance_summary"]["total_required"] = len(report["required_standards"])

        if not all_compliant:
            non_compliant_standards = [
                std for std, status in report["material"]["compliance"].items()
                if status["status"] == "non_compliant"
            ]
            report["recommendations"].append(
                f"材料{material_code}不符合以下标准: {', '.join(non_compliant_standards)}"
            )
            report["recommendations"].append("建议更换符合要求的材料")

        return report