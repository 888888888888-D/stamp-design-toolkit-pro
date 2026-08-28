"""
端子成本核算模块
提供端子产品成本计算、模具报价、降本分析等功能
支持小家电端子全流程成本管理
"""

from typing import Dict, List, Optional


class TerminalCostCalculator:
    """端子成本核算模块"""

    MATERIAL_COSTS = {
        "C5191": 85.0,
        "C5210": 90.0,
        "C17200": 280.0,
        "C1020": 65.0,
        "C7025": 120.0,
        "C7521": 75.0,
        "SPTE": 95.0,
        "SUS301": 45.0,
        "H62": 70.0,
        "H65": 72.0,
        "C2680": 78.0,
        "T2": 68.0,
        "C1100": 66.0
    }

    PLATING_COSTS = {
        "Sn": {"cost_per_um": 0.8, "min_thickness": 0.8, "max_thickness": 5.0},
        "SnCu": {"cost_per_um": 1.0, "min_thickness": 0.8, "max_thickness": 3.0},
        "Au": {"cost_per_um": 80.0, "min_thickness": 0.05, "max_thickness": 1.0},
        "Ag": {"cost_per_um": 15.0, "min_thickness": 0.5, "max_thickness": 2.0},
        "Ni": {"cost_per_um": 0.5, "min_thickness": 1.0, "max_thickness": 10.0},
        "Pd": {"cost_per_um": 35.0, "min_thickness": 0.1, "max_thickness": 0.5},
        "SnNi": {"cost_per_um": 1.5, "min_thickness": 1.0, "max_thickness": 3.0}
    }

    PROCESS_COSTS = {
        "blanking": {"cost_per_station": 0.002, "description": "冲裁"},
        "bending": {"cost_per_station": 0.003, "description": "折弯"},
        "forming": {"cost_per_station": 0.004, "description": "成型"},
        "piercing": {"cost_per_station": 0.002, "description": "冲孔"},
        "coining": {"cost_per_station": 0.005, "description": "压印"},
        "embossing": {"cost_per_station": 0.003, "description": "压花"},
        "cutting": {"cost_per_station": 0.002, "description": "切断"},
        "curling": {"cost_per_station": 0.006, "description": "卷圆"}
    }

    DIE_COST_FACTORS = {
        "precision_level": {
            "standard": 1.0,
            "high": 1.5,
            "ultra": 2.0
        },
        "material": {
            "SKD11": 1.0,
            "DC53": 1.2,
            "SKH51": 1.8,
            "ASP60": 2.5
        },
        "surface_treatment": {
            "none": 1.0,
            "TiN": 1.15,
            "TiCN": 1.2,
            "DLC": 1.3,
            "TiAlN": 1.25
        }
    }

    OVERHEAD_RATE = 0.3
    PROFIT_RATE = 0.2

    def __init__(self):
        self._material_costs = self.MATERIAL_COSTS
        self._plating_costs = self.PLATING_COSTS
        self._process_costs = self.PROCESS_COSTS
        self._die_cost_factors = self.DIE_COST_FACTORS

    def calculate_material_cost(self, material_code: str, length: float, width: float, 
                               thickness: float, units: int = 1) -> float:
        """计算材料成本"""
        if material_code not in self._material_costs:
            raise ValueError(f"未知材料: {material_code}")
        
        density = self._get_material_density(material_code)
        volume = length * width * thickness / 1000  # mm³ -> cm³
        weight = volume * density
        cost_per_kg = self._material_costs[material_code]
        
        return weight * cost_per_kg * units / 1000

    def _get_material_density(self, material_code: str) -> float:
        """获取材料密度"""
        densities = {
            "C5191": 8.8,
            "C5210": 8.8,
            "C17200": 8.25,
            "C1020": 8.94,
            "C7025": 8.9,
            "C7521": 8.9,
            "SPTE": 8.8,
            "SUS301": 7.93
        }
        return densities.get(material_code, 8.8)

    def calculate_plating_cost(self, plating_code: str, thickness: float, 
                              surface_area: float, units: int = 1) -> float:
        """计算电镀成本"""
        if plating_code not in self._plating_costs:
            raise ValueError(f"未知电镀工艺: {plating_code}")
        
        plating_info = self._plating_costs[plating_code]
        thickness = max(plating_info["min_thickness"], min(plating_info["max_thickness"], thickness))
        
        return plating_info["cost_per_um"] * thickness * surface_area * units / 100

    def calculate_process_cost(self, stations: List[dict], units: int = 1) -> float:
        """计算加工成本"""
        total_cost = 0.0
        
        for station in stations:
            process_type = station.get("type")
            if process_type in self._process_costs:
                total_cost += self._process_costs[process_type]["cost_per_station"]
        
        return total_cost * units

    def calculate_packaging_cost(self, units: int, packaging_type: str = "standard") -> float:
        """计算包装成本"""
        packaging_costs = {
            "standard": 0.001,
            "antistatic": 0.002,
            "reel": 0.003,
            "custom": 0.005
        }
        
        cost_per_unit = packaging_costs.get(packaging_type, 0.001)
        return cost_per_unit * units

    def calculate_total_product_cost(self, material_cost: float, plating_cost: float,
                                   process_cost: float, packaging_cost: float) -> float:
        """计算产品总成本"""
        direct_cost = material_cost + plating_cost + process_cost + packaging_cost
        overhead = direct_cost * self.OVERHEAD_RATE
        
        return direct_cost + overhead

    def calculate_unit_price(self, total_cost: float, units: int = 1) -> float:
        """计算单价"""
        unit_cost = total_cost / units
        profit = unit_cost * self.PROFIT_RATE
        
        return unit_cost + profit

    def calculate_die_cost(self, stations: int, strip_width: float, total_length: float,
                          precision_level: str = "standard", die_material: str = "SKD11",
                          surface_treatment: str = "none") -> float:
        """计算模具成本"""
        base_cost = 5000 + stations * 800 + (strip_width * total_length) * 0.5
        
        precision_factor = self._die_cost_factors["precision_level"].get(precision_level, 1.0)
        material_factor = self._die_cost_factors["material"].get(die_material, 1.0)
        treatment_factor = self._die_cost_factors["surface_treatment"].get(surface_treatment, 1.0)
        
        return base_cost * precision_factor * material_factor * treatment_factor

    def calculate_die_quotation(self, die_cost: float, lead_time_days: int = 20) -> float:
        """计算模具报价"""
        overhead = die_cost * 0.25
        profit = die_cost * 0.3
        rush_fee = 0.0
        
        if lead_time_days < 15:
            rush_fee = die_cost * 0.15
        elif lead_time_days < 10:
            rush_fee = die_cost * 0.3
        
        return die_cost + overhead + profit + rush_fee

    def calculate_break_even(self, die_cost: float, unit_profit: float) -> int:
        """计算盈亏平衡点"""
        return int(die_cost / unit_profit) + 1

    def generate_cost_report(self, product_info: dict) -> dict:
        """生成成本报告"""
        length = product_info.get("length", 20)
        width = product_info.get("width", 10)
        thickness = product_info.get("thickness", 0.2)
        material_code = product_info.get("material", "C5191")
        plating_code = product_info.get("plating", "Sn")
        plating_thickness = product_info.get("plating_thickness", 2.0)
        stations = product_info.get("stations", 5)
        process_list = product_info.get("process_list", [])
        units = product_info.get("units", 100000)
        precision_level = product_info.get("precision_level", "standard")
        die_material = product_info.get("die_material", "SKD11")
        surface_treatment = product_info.get("surface_treatment", "none")

        surface_area = (length * width * 2 + length * thickness * 2 + width * thickness * 2) / 100

        material_cost = self.calculate_material_cost(material_code, length, width, thickness, units)
        plating_cost = self.calculate_plating_cost(plating_code, plating_thickness, surface_area, units)
        process_cost = self.calculate_process_cost(process_list, units)
        packaging_cost = self.calculate_packaging_cost(units)
        
        total_cost = self.calculate_total_product_cost(material_cost, plating_cost, process_cost, packaging_cost)
        unit_price = self.calculate_unit_price(total_cost, units)
        
        die_cost = self.calculate_die_cost(stations, product_info.get("strip_width", 50), 
                                          product_info.get("total_length", 150),
                                          precision_level, die_material, surface_treatment)
        die_quotation = self.calculate_die_quotation(die_cost)
        
        break_even = self.calculate_break_even(die_cost, unit_price * 0.8)

        return {
            "product_info": product_info,
            "cost_breakdown": {
                "material": round(material_cost, 2),
                "plating": round(plating_cost, 2),
                "process": round(process_cost, 2),
                "packaging": round(packaging_cost, 2),
                "overhead": round(total_cost - material_cost - plating_cost - process_cost - packaging_cost, 2),
                "total": round(total_cost, 2)
            },
            "unit_price": round(unit_price, 4),
            "die_cost": round(die_cost, 2),
            "die_quotation": round(die_quotation, 2),
            "break_even": break_even,
            "analysis": {
                "material_ratio": round(material_cost / total_cost * 100, 1),
                "plating_ratio": round(plating_cost / total_cost * 100, 1),
                "process_ratio": round(process_cost / total_cost * 100, 1),
                "packaging_ratio": round(packaging_cost / total_cost * 100, 1),
                "overhead_ratio": round((total_cost - material_cost - plating_cost - process_cost - packaging_cost) / total_cost * 100, 1)
            }
        }

    def optimize_cost(self, product_info: dict, target_cost: float) -> dict:
        """成本优化建议"""
        report = self.generate_cost_report(product_info)
        current_cost = report["unit_price"]
        savings_needed = current_cost - target_cost
        
        if savings_needed <= 0:
            return {"status": "optimal", "message": "当前成本已低于目标成本", "suggestions": []}
        
        suggestions = []
        potential_savings = []

        materials = [("C1020", 65), ("SPTE", 95), ("C5191", 85), ("C5210", 90), ("C7025", 120), ("C17200", 280)]
        current_material_cost = self.MATERIAL_COSTS.get(product_info.get("material"), 85)
        
        for mat_code, cost in materials:
            if cost < current_material_cost:
                savings = (current_material_cost - cost) / current_material_cost * 100
                if savings > 0:
                    potential_savings.append({
                        "type": "material",
                        "suggestion": f"更换材料为{mat_code}",
                        "potential_savings": round(savings, 1),
                        "risk": "中等" if mat_code in ["C1020", "SPTE"] else "低"
                    })

        platings = [("Sn", 0.8), ("SnCu", 1.0), ("Ni", 0.5), ("SnNi", 1.5)]
        current_plating_cost = self.PLATING_COSTS.get(product_info.get("plating", "Sn"), {}).get("cost_per_um", 0.8)
        
        for plat_code, cost in platings:
            if cost < current_plating_cost:
                savings = (current_plating_cost - cost) / current_plating_cost * 100
                if savings > 0:
                    potential_savings.append({
                        "type": "plating",
                        "suggestion": f"更换电镀工艺为{plat_code}",
                        "potential_savings": round(savings, 1),
                        "risk": "低" if plat_code in ["Sn", "SnCu"] else "中等"
                    })

        if len(product_info.get("process_list", [])) > 3:
            potential_savings.append({
                "type": "process",
                "suggestion": "优化工序减少工位",
                "potential_savings": 15,
                "risk": "高"
            })

        potential_savings.sort(key=lambda x: -x["potential_savings"])

        total_savings = 0
        selected_suggestions = []
        for suggestion in potential_savings:
            if total_savings < savings_needed / current_cost * 100:
                selected_suggestions.append(suggestion)
                total_savings += suggestion["potential_savings"]

        return {
            "status": "optimization_needed",
            "current_cost": round(current_cost, 4),
            "target_cost": target_cost,
            "savings_needed": round(savings_needed, 4),
            "potential_savings": total_savings,
            "suggestions": selected_suggestions
        }

    def _get_material_density(self, material_code: str) -> float:
        """获取材料密度"""
        densities = {
            "C5191": 8.8,
            "C5210": 8.8,
            "C17200": 8.25,
            "C1020": 8.94,
            "C7025": 8.9,
            "C7521": 8.9,
            "SPTE": 8.8,
            "SUS301": 7.93,
            "H62": 8.43,
            "H65": 8.47,
            "C2680": 8.5,
            "T2": 8.93,
            "C1100": 8.93
        }
        return densities.get(material_code, 8.8)

    def calculate_faston_cost(self, config: dict) -> dict:
        """计算FASTON端子成本"""
        length = config.get("body_length", 25)
        width = config.get("body_width", 8)
        thickness = config.get("thickness", 0.3)
        material = config.get("material", "C5191")
        plating = config.get("plating", "Sn")
        plating_thickness = config.get("plating_thickness", 2.0)
        units = config.get("units", 100000)

        surface_area = (length * width * 2 + length * thickness * 2 + width * thickness * 2) / 100

        material_cost = self.calculate_material_cost(material, length, width, thickness, units)
        plating_cost = self.calculate_plating_cost(plating, plating_thickness, surface_area, units)
        process_cost = self.calculate_process_cost([
            {"type": "blanking"}, {"type": "piercing"}, {"type": "bending"}, 
            {"type": "forming"}, {"type": "cutting"}
        ], units)
        packaging_cost = self.calculate_packaging_cost(units, "reel")

        total_cost = self.calculate_total_product_cost(material_cost, plating_cost, process_cost, packaging_cost)
        unit_price = self.calculate_unit_price(total_cost, units)

        die_cost = self.calculate_die_cost(6, 60, 200, "high", "SKD11", "TiN")
        die_quotation = self.calculate_die_quotation(die_cost)
        break_even = self.calculate_break_even(die_cost, unit_price * 0.8)

        return {
            "terminal_type": "FASTON快接端子",
            "cost_breakdown": {
                "material": round(material_cost, 2),
                "plating": round(plating_cost, 2),
                "process": round(process_cost, 2),
                "packaging": round(packaging_cost, 2),
                "overhead": round(total_cost - material_cost - plating_cost - process_cost - packaging_cost, 2),
                "total": round(total_cost, 2)
            },
            "unit_price": round(unit_price, 4),
            "die_cost": round(die_cost, 2),
            "die_quotation": round(die_quotation, 2),
            "break_even": break_even,
            "analysis": {
                "material_ratio": round(material_cost / total_cost * 100, 1),
                "plating_ratio": round(plating_cost / total_cost * 100, 1),
                "process_ratio": round(process_cost / total_cost * 100, 1),
                "packaging_ratio": round(packaging_cost / total_cost * 100, 1)
            }
        }

    def calculate_power_insert_cost(self, config: dict) -> dict:
        """计算电源插片端子成本"""
        insert_width = config.get("insert_width", 6.3)
        insert_length = config.get("insert_length", 20)
        body_width = config.get("body_width", 12)
        body_length = config.get("body_length", 15)
        thickness = config.get("thickness", 0.5)
        material = config.get("material", "H62")
        plating = config.get("plating", "Sn")
        plating_thickness = config.get("plating_thickness", 3.0)
        units = config.get("units", 100000)

        length = insert_length + body_length
        width = max(insert_width, body_width)

        surface_area = (length * width * 2 + length * thickness * 2 + width * thickness * 2) / 100

        material_cost = self.calculate_material_cost(material, length, width, thickness, units)
        plating_cost = self.calculate_plating_cost(plating, plating_thickness, surface_area, units)
        process_cost = self.calculate_process_cost([
            {"type": "blanking"}, {"type": "piercing"}, {"type": "bending"}, 
            {"type": "forming"}, {"type": "coining"}, {"type": "cutting"}
        ], units)
        packaging_cost = self.calculate_packaging_cost(units, "reel")

        total_cost = self.calculate_total_product_cost(material_cost, plating_cost, process_cost, packaging_cost)
        unit_price = self.calculate_unit_price(total_cost, units)

        die_cost = self.calculate_die_cost(7, 80, 250, "high", "SKD11", "TiCN")
        die_quotation = self.calculate_die_quotation(die_cost)
        break_even = self.calculate_break_even(die_cost, unit_price * 0.8)

        return {
            "terminal_type": "电源插片端子",
            "cost_breakdown": {
                "material": round(material_cost, 2),
                "plating": round(plating_cost, 2),
                "process": round(process_cost, 2),
                "packaging": round(packaging_cost, 2),
                "overhead": round(total_cost - material_cost - plating_cost - process_cost - packaging_cost, 2),
                "total": round(total_cost, 2)
            },
            "unit_price": round(unit_price, 4),
            "die_cost": round(die_cost, 2),
            "die_quotation": round(die_quotation, 2),
            "break_even": break_even,
            "analysis": {
                "material_ratio": round(material_cost / total_cost * 100, 1),
                "plating_ratio": round(plating_cost / total_cost * 100, 1),
                "process_ratio": round(process_cost / total_cost * 100, 1),
                "packaging_ratio": round(packaging_cost / total_cost * 100, 1)
            }
        }

    def calculate_crimp_cost(self, config: dict) -> dict:
        """计算冷压端子成本"""
        barrel_diameter = config.get("barrel_diameter", 4.0)
        barrel_length = config.get("barrel_length", 12)
        wing_width = config.get("wing_width", 6)
        thickness = config.get("thickness", 0.3)
        material = config.get("material", "C5191")
        plating = config.get("plating", "Sn")
        plating_thickness = config.get("plating_thickness", 2.0)
        units = config.get("units", 100000)

        length = barrel_length + 5
        width = max(barrel_diameter, wing_width)

        surface_area = (length * width * 2 + length * thickness * 2 + width * thickness * 2) / 100

        material_cost = self.calculate_material_cost(material, length, width, thickness, units)
        plating_cost = self.calculate_plating_cost(plating, plating_thickness, surface_area, units)
        process_cost = self.calculate_process_cost([
            {"type": "blanking"}, {"type": "piercing"}, {"type": "curling"}, 
            {"type": "forming"}, {"type": "cutting"}
        ], units)
        packaging_cost = self.calculate_packaging_cost(units, "standard")

        total_cost = self.calculate_total_product_cost(material_cost, plating_cost, process_cost, packaging_cost)
        unit_price = self.calculate_unit_price(total_cost, units)

        die_cost = self.calculate_die_cost(5, 50, 180, "standard", "SKD11", "none")
        die_quotation = self.calculate_die_quotation(die_cost)
        break_even = self.calculate_break_even(die_cost, unit_price * 0.8)

        return {
            "terminal_type": "冷压接线端子",
            "cost_breakdown": {
                "material": round(material_cost, 2),
                "plating": round(plating_cost, 2),
                "process": round(process_cost, 2),
                "packaging": round(packaging_cost, 2),
                "overhead": round(total_cost - material_cost - plating_cost - process_cost - packaging_cost, 2),
                "total": round(total_cost, 2)
            },
            "unit_price": round(unit_price, 4),
            "die_cost": round(die_cost, 2),
            "die_quotation": round(die_quotation, 2),
            "break_even": break_even,
            "analysis": {
                "material_ratio": round(material_cost / total_cost * 100, 1),
                "plating_ratio": round(plating_cost / total_cost * 100, 1),
                "process_ratio": round(process_cost / total_cost * 100, 1),
                "packaging_ratio": round(packaging_cost / total_cost * 100, 1)
            }
        }

    def calculate_spring_contact_cost(self, config: dict) -> dict:
        """计算弹片接触端子成本"""
        beam_length = config.get("beam_length", 15)
        beam_width = config.get("beam_width", 3)
        base_width = config.get("base_width", 8)
        base_length = config.get("base_length", 6)
        thickness = config.get("thickness", 0.2)
        material = config.get("material", "C17200")
        plating = config.get("plating", "Au")
        plating_thickness = config.get("plating_thickness", 0.1)
        units = config.get("units", 100000)

        length = base_length + beam_length
        width = max(base_width, beam_width)

        surface_area = (length * width * 2 + length * thickness * 2 + width * thickness * 2) / 100

        material_cost = self.calculate_material_cost(material, length, width, thickness, units)
        plating_cost = self.calculate_plating_cost(plating, plating_thickness, surface_area, units)
        process_cost = self.calculate_process_cost([
            {"type": "blanking"}, {"type": "piercing"}, {"type": "bending"}, 
            {"type": "coining"}, {"type": "cutting"}
        ], units)
        packaging_cost = self.calculate_packaging_cost(units, "antistatic")

        total_cost = self.calculate_total_product_cost(material_cost, plating_cost, process_cost, packaging_cost)
        unit_price = self.calculate_unit_price(total_cost, units)

        die_cost = self.calculate_die_cost(6, 40, 150, "ultra", "SKH51", "DLC")
        die_quotation = self.calculate_die_quotation(die_cost)
        break_even = self.calculate_break_even(die_cost, unit_price * 0.8)

        return {
            "terminal_type": "弹片接触端子",
            "cost_breakdown": {
                "material": round(material_cost, 2),
                "plating": round(plating_cost, 2),
                "process": round(process_cost, 2),
                "packaging": round(packaging_cost, 2),
                "overhead": round(total_cost - material_cost - plating_cost - process_cost - packaging_cost, 2),
                "total": round(total_cost, 2)
            },
            "unit_price": round(unit_price, 4),
            "die_cost": round(die_cost, 2),
            "die_quotation": round(die_quotation, 2),
            "break_even": break_even,
            "analysis": {
                "material_ratio": round(material_cost / total_cost * 100, 1),
                "plating_ratio": round(plating_cost / total_cost * 100, 1),
                "process_ratio": round(process_cost / total_cost * 100, 1),
                "packaging_ratio": round(packaging_cost / total_cost * 100, 1)
            }
        }

    def calculate_idc_cost(self, config: dict) -> dict:
        """计算IDC刺破端子成本"""
        pitch = config.get("pitch", 2.54)
        num_positions = config.get("num_positions", 2)
        body_length = config.get("body_length", 10)
        body_width = config.get("body_width", 4.0)
        thickness = config.get("thickness", 0.2)
        material = config.get("material", "C5191")
        plating = config.get("plating", "Sn")
        plating_thickness = config.get("plating_thickness", 1.0)
        units = config.get("units", 100000)

        length = body_length + 5
        width = body_width * num_positions

        surface_area = (length * width * 2 + length * thickness * 2 + width * thickness * 2) / 100

        material_cost = self.calculate_material_cost(material, length, width, thickness, units)
        plating_cost = self.calculate_plating_cost(plating, plating_thickness, surface_area, units)
        process_cost = self.calculate_process_cost([
            {"type": "blanking"}, {"type": "piercing"}, {"type": "forming"}, 
            {"type": "embossing"}, {"type": "cutting"}
        ], units)
        packaging_cost = self.calculate_packaging_cost(units, "reel")

        total_cost = self.calculate_total_product_cost(material_cost, plating_cost, process_cost, packaging_cost)
        unit_price = self.calculate_unit_price(total_cost, units)

        die_cost = self.calculate_die_cost(5, 60, 200, "high", "SKD11", "TiN")
        die_quotation = self.calculate_die_quotation(die_cost)
        break_even = self.calculate_break_even(die_cost, unit_price * 0.8)

        return {
            "terminal_type": "IDC刺破端子",
            "cost_breakdown": {
                "material": round(material_cost, 2),
                "plating": round(plating_cost, 2),
                "process": round(process_cost, 2),
                "packaging": round(packaging_cost, 2),
                "overhead": round(total_cost - material_cost - plating_cost - process_cost - packaging_cost, 2),
                "total": round(total_cost, 2)
            },
            "unit_price": round(unit_price, 4),
            "die_cost": round(die_cost, 2),
            "die_quotation": round(die_quotation, 2),
            "break_even": break_even,
            "analysis": {
                "material_ratio": round(material_cost / total_cost * 100, 1),
                "plating_ratio": round(plating_cost / total_cost * 100, 1),
                "process_ratio": round(process_cost / total_cost * 100, 1),
                "packaging_ratio": round(packaging_cost / total_cost * 100, 1)
            }
        }

    def analyze_cost_reduction(self, product_info: dict) -> dict:
        """降本分析"""
        report = self.generate_cost_report(product_info)
        analysis = {
            "cost_composition": report["analysis"],
            "reduction_opportunities": [],
            "quick_wins": [],
            "medium_term": [],
            "long_term": []
        }

        if report["analysis"]["material_ratio"] > 40:
            analysis["reduction_opportunities"].append({
                "area": "材料成本",
                "current_ratio": report["analysis"]["material_ratio"],
                "potential_savings": "10-20%",
                "actions": [
                    "评估材料替代方案",
                    "优化材料利用率",
                    "协商原材料采购价格"
                ]
            })
            analysis["quick_wins"].append("评估材料替代方案")

        if report["analysis"]["plating_ratio"] > 20:
            analysis["reduction_opportunities"].append({
                "area": "电镀成本",
                "current_ratio": report["analysis"]["plating_ratio"],
                "potential_savings": "15-30%",
                "actions": [
                    "优化镀层厚度",
                    "评估替代电镀工艺",
                    "提高电镀良率"
                ]
            })
            analysis["quick_wins"].append("优化镀层厚度")

        if report["analysis"]["process_ratio"] > 15:
            analysis["reduction_opportunities"].append({
                "area": "加工成本",
                "current_ratio": report["analysis"]["process_ratio"],
                "potential_savings": "10-25%",
                "actions": [
                    "优化工序合并",
                    "提高冲压速度",
                    "减少工位数量"
                ]
            })
            analysis["medium_term"].append("优化工序合并")

        if report["analysis"]["packaging_ratio"] > 5:
            analysis["reduction_opportunities"].append({
                "area": "包装成本",
                "current_ratio": report["analysis"]["packaging_ratio"],
                "potential_savings": "20-40%",
                "actions": [
                    "优化包装方案",
                    "使用标准化包装",
                    "提高包装效率"
                ]
            })
            analysis["quick_wins"].append("优化包装方案")

        analysis["long_term"].extend([
            "自动化生产线投资",
            "精益生产优化",
            "供应商整合"
        ])

        total_potential_savings = sum([
            self._parse_savings(op["potential_savings"]) for op in analysis["reduction_opportunities"]
        ]) / len(analysis["reduction_opportunities"]) if analysis["reduction_opportunities"] else 0

        analysis["summary"] = {
            "total_potential_savings": f"{total_potential_savings:.0f}%",
            "recommendation": self._generate_cost_recommendation(analysis)
        }

        return analysis

    def _parse_savings(self, savings_str: str) -> float:
        """解析节省百分比范围"""
        parts = savings_str.replace("%", "").split("-")
        if len(parts) == 2:
            return (float(parts[0]) + float(parts[1])) / 2
        return float(parts[0])

    def _generate_cost_recommendation(self, analysis: dict) -> str:
        """生成成本优化建议"""
        if not analysis["reduction_opportunities"]:
            return "当前成本结构良好，建议维持现状并持续监控。"
        
        priorities = sorted(analysis["reduction_opportunities"], 
                          key=lambda x: self._parse_savings(x["potential_savings"]), reverse=True)
        
        top_opportunity = priorities[0]
        return f"优先关注{top_opportunity['area']}优化，预计可节省{top_opportunity['potential_savings']}。建议立即实施快速改善措施，同时制定中长期降本计划。"

    def compare_die_options(self, die_specs: List[dict]) -> dict:
        """模具方案对比"""
        comparisons = []
        
        for spec in die_specs:
            die_cost = self.calculate_die_cost(
                spec.get("stations", 8),
                spec.get("strip_width", 50),
                spec.get("total_length", 200),
                spec.get("precision_level", "standard"),
                spec.get("die_material", "SKD11"),
                spec.get("surface_treatment", "none")
            )
            quotation = self.calculate_die_quotation(die_cost, spec.get("lead_time", 20))
            
            comparisons.append({
                "name": spec.get("name", "方案"),
                "die_cost": round(die_cost, 2),
                "quotation": round(quotation, 2),
                "precision_level": spec.get("precision_level", "standard"),
                "material": spec.get("die_material", "SKD11"),
                "surface_treatment": spec.get("surface_treatment", "none"),
                "lead_time": spec.get("lead_time", 20),
                "cost_per_station": round(die_cost / spec.get("stations", 8), 2),
                "recommendation": self._evaluate_die_option(spec)
            })
        
        comparisons.sort(key=lambda x: x["quotation"])
        
        return {
            "comparisons": comparisons,
            "best_value": comparisons[0] if comparisons else None,
            "summary": f"共{len(comparisons)}个方案，最优方案为{comparisons[0]['name'] if comparisons else '无'}"
        }

    def _evaluate_die_option(self, spec: dict) -> str:
        """评估模具方案"""
        score = 0
        
        if spec.get("precision_level") == "ultra":
            score += 2
        elif spec.get("precision_level") == "high":
            score += 1
        
        if spec.get("die_material") in ["SKH51", "ASP60"]:
            score += 2
        elif spec.get("die_material") == "DC53":
            score += 1
        
        if spec.get("surface_treatment") in ["DLC", "TiAlN"]:
            score += 2
        elif spec.get("surface_treatment") in ["TiCN", "TiN"]:
            score += 1
        
        if spec.get("lead_time", 20) <= 15:
            score += 1
        
        if score >= 6:
            return "推荐 - 高性能方案"
        elif score >= 4:
            return "良好 - 平衡方案"
        else:
            return "基础 - 经济型方案"