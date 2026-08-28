"""
模架选型模块
基于 GB/T 2851-2008 标准进行模架选型
"""

from typing import Optional


class MoldBaseSelector:
    """模架选型（基于GB/T 2851-2008）"""

    MOLD_BASE_TYPES = {
        "diagonal": "对角导柱模架",
        "rear": "后侧导柱模架",
        "center": "中间导柱模架",
        "four_guide": "四导柱模架",
    }

    STANDARD_SIZES = [
        # (长度, 宽度, 闭合高度范围)
        (125, 100, (120, 160)),
        (160, 125, (140, 190)),
        (200, 160, (160, 220)),
        (250, 200, (190, 260)),
        (315, 250, (220, 300)),
        (400, 315, (260, 350)),
        (500, 400, (300, 400)),
        (630, 500, (350, 460)),
    ]

    def select_mold_base(self, die_length: float, die_width: float,
                         die_height: float, mold_base_type: str = "diagonal") -> dict:
        """根据模具尺寸选型

        Args:
            die_length: 凹模长度 (mm)
            die_width: 凹模宽度 (mm)
            die_height: 凹模高度 (mm)
            mold_base_type: 模架类型

        Returns:
            选型结果
        """
        add_margin = 60
        required_length = die_length + add_margin
        required_width = die_width + add_margin

        selected_size = None
        for size in self.STANDARD_SIZES:
            if size[0] >= required_length and size[1] >= required_width:
                selected_size = size
                break

        if selected_size is None:
            selected_size = self.STANDARD_SIZES[-1]

        return {
            "mold_base_type": self.MOLD_BASE_TYPES.get(mold_base_type, mold_base_type),
            "mold_base_length": selected_size[0],
            "mold_base_width": selected_size[1],
            "closing_height_range": selected_size[2],
            "die_length": die_length,
            "die_width": die_width,
            "die_height": die_height,
            "standard": "GB/T 2851-2008",
            "guide_post_diameter": self._get_guide_post_diameter(selected_size[0]),
            "guide_post_length": int(selected_size[2][1] * 0.8),
        }

    def _get_guide_post_diameter(self, mold_length: float) -> int:
        if mold_length <= 160:
            return 20
        elif mold_length <= 250:
            return 25
        elif mold_length <= 400:
            return 32
        elif mold_length <= 500:
            return 40
        else:
            return 50

    def get_standard_sizes(self) -> list:
        """获取标准尺寸列表"""
        return [
            {
                "length": s[0],
                "width": s[1],
                "closing_height_min": s[2][0],
                "closing_height_max": s[2][1],
                "guide_post_diameter": self._get_guide_post_diameter(s[0])
            }
            for s in self.STANDARD_SIZES
        ]

    def check_compatibility(self, die_length: float, die_width: float,
                            mold_base_length: float, mold_base_width: float) -> bool:
        """检查模具与模架的兼容性"""
        min_margin = 30
        return (mold_base_length >= die_length + min_margin * 2 and
                mold_base_width >= die_width + min_margin * 2)