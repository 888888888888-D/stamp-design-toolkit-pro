"""
回弹预测模型
基于理论模型和经验模型预测钣金弯曲回弹角度
"""




class SpringbackModel:
    """回弹预测模型"""

    def predict_springback(self, material_type: str, thickness: float,
                           inner_radius: float, bend_angle: float,
                           tensile_strength: float) -> float:
        """综合回弹预测

        Args:
            material_type: 材料类型
            thickness: 板厚 (mm)
            inner_radius: 弯曲内半径 (mm)
            bend_angle: 弯曲角度 (°)
            tensile_strength: 抗拉强度 (MPa)

        Returns:
            回弹角度 (°)
        """
        theoretical = self.theoretical_model(material_type, thickness,
                                             inner_radius, bend_angle, tensile_strength)
        empirical = self.empirical_model(material_type, thickness,
                                         inner_radius, bend_angle, tensile_strength)

        # 综合两种模型
        springback_angle = theoretical["springback_angle"] * 0.4 + empirical["springback_angle"] * 0.6

        return round(springback_angle, 3)

    def theoretical_model(self, material_type: str, thickness: float,
                          inner_radius: float, bend_angle: float,
                          tensile_strength: float) -> dict:
        """理论模型

        修正(P0-6): 原公式两项相减后inner_radius完全消去，回弹与弯曲半径无关
        标准公式: Δα = (3 × σs × α × r) / (E × t)
        回弹量必须随 r/t 增大而增大，保留半径敏感性
        """
        elastic_modulus_map = {
            "碳钢": 206000,
            "不锈钢": 193000,
            "铝合金": 70000,
            "铜合金": 105000,
            "钛合金": 110000,
        }
        E = elastic_modulus_map.get(material_type, 206000)
        sigma_s = tensile_strength * 0.6

        # 修正: 使用标准回弹公式，保留半径项
        if thickness > 0 and E > 0:
            springback_angle = (3 * sigma_s * bend_angle * inner_radius) / (E * thickness)
        else:
            springback_angle = 0

        rel_radius = inner_radius / thickness if thickness > 0 else float('inf')

        return {
            "model": "理论模型",
            "springback_angle": round(abs(springback_angle), 3),
            "elastic_modulus": E,
            "yield_strength": round(sigma_s, 1),
            "relative_radius": round(rel_radius, 2),
            "formula": "Δα = (3 × σs × α × r) / (E × t)"
        }

    def empirical_model(self, material_type: str, thickness: float,
                        inner_radius: float, bend_angle: float,
                        tensile_strength: float) -> dict:
        """经验模型

        基于实验数据的经验公式
        Δα = α × (C1 × (R/t) + C2 × (σs/E) + C3)
        """
        coef = {
            "碳钢": (0.0042, 1.8, -0.003),
            "不锈钢": (0.0055, 2.2, -0.004),
            "铝合金": (0.0035, 1.5, -0.002),
            "铜合金": (0.0038, 1.6, -0.0025),
            "钛合金": (0.0065, 2.5, -0.005),
        }
        C1, C2, C3 = coef.get(material_type, coef["碳钢"])

        E_map = {"碳钢": 206000, "不锈钢": 193000, "铝合金": 70000, "铜合金": 105000, "钛合金": 110000}
        E = E_map.get(material_type, 206000)
        sigma_s = tensile_strength * 0.6

        ratio = inner_radius / thickness if thickness > 0 else 10
        springback_angle = bend_angle * (C1 * ratio + C2 * (sigma_s / E) + C3)
        springback_angle = max(0, springback_angle)

        return {
            "model": "经验模型",
            "springback_angle": round(springback_angle, 3),
            "coefficients": {"C1": C1, "C2": C2, "C3": C3},
            "relative_radius": round(ratio, 2),
            "formula": "Δα = α × (C1×(R/t) + C2×(σs/E) + C3)"
        }

    def _get_recommendation(self, springback: float, thickness: float) -> str:
        if springback < 0.5:
            return "回弹量很小，通常无需补偿"
        elif springback < 2:
            return "建议采用过弯法补偿，过弯角度约{:.1f}°".format(springback)
        elif springback < 5:
            return "建议采用校正弯曲，保压时间延长至1-2秒"
        else:
            return "回弹量较大，建议采用热弯曲或分步弯曲工艺"