"""端子参数化设计 API —— /api/terminal_designer
提供端子图纸的参数化生成接口
"""

from __future__ import annotations

import logging
from flask import Blueprint, request, jsonify, send_file, Response
from io import StringIO

from webapp.response import ok, fail

logger = logging.getLogger(__name__)
bp = Blueprint("terminal_designer", __name__)


# 端子系列基础参数
SERIES_BASE_PARAMS = {
    "110": {
        "name": "110系列", "subtitle": "微电流信号与传感器",
        "insert_width": 2.8, "insert_thickness": 0.3,
        "total_length_male": 14.0, "total_length_female": 15.0,
        "wire_range": "0.3~0.5", "rated_current": "3A",
        "material_male": "磷铜镀锡", "material_female": "磷铜镀锡",
        "lock_bump_height": 0.2,
        "voltage": "AC 300V", "contact_resistance": "≤10mΩ",
        "insulation_resistance": "≥100MΩ", "withstand_voltage": "AC 1500V/min",
        "temperature_range": "-40℃~+105℃", "插拔力": "5~20N",
        "mating_cycles": "≥5000次",
    },
    "187": {
        "name": "187系列", "subtitle": "中小电流信号与辅助电源",
        "insert_width": 4.75, "insert_thickness": 0.35,
        "total_length_male": 18.0, "total_length_female": 19.5,
        "wire_range": "0.5~1.5", "rated_current": "8-10A",
        "material_male": "黄铜镀锡", "material_female": "磷铜镀银",
        "lock_bump_height": 0.4, "shoulder_width": 6.5, "shoulder_distance": 6.0,
        "voltage": "AC 300V", "contact_resistance": "≤8mΩ",
        "insulation_resistance": "≥100MΩ", "withstand_voltage": "AC 2000V/min",
        "temperature_range": "-40℃~+125℃", "插拔力": "10~30N",
        "mating_cycles": "≥5000次",
    },
    "205": {
        "name": "205系列", "subtitle": "欧规辅助电源",
        "insert_width": 5.2, "insert_thickness": 0.35,
        "total_length_male": 19.0, "total_length_female": 20.0,
        "wire_range": "0.5~1.5", "rated_current": "12A",
        "material_male": "黄铜镀锡", "material_female": "黄铜镀锡",
        "lock_bump_height": 0.4, "shoulder_width": 7.0, "shoulder_distance": 6.5,
        "voltage": "AC 300V", "contact_resistance": "≤8mΩ",
        "insulation_resistance": "≥100MΩ", "withstand_voltage": "AC 2000V/min",
        "temperature_range": "-40℃~+125℃", "插拔力": "10~30N",
        "mating_cycles": "≥5000次",
    },
    "250": {
        "name": "250系列(核心)", "subtitle": "主力电源与电机驱动",
        "insert_width": 6.35, "insert_thickness": 0.40,
        "total_length_male": 21.0, "total_length_female": 22.5,
        "wire_range": "0.5~4.0", "rated_current": "15-20A",
        "material_male": "磷铜镀银", "material_female": "磷铜镀银",
        "lock_bump_height": 0.5, "shoulder_width": 7.85, "shoulder_distance": 7.5,
        "voltage": "AC 500V", "contact_resistance": "≤5mΩ",
        "insulation_resistance": "≥1000MΩ", "withstand_voltage": "AC 2500V/min",
        "temperature_range": "-40℃~+150℃", "插拔力": "15~35N",
        "mating_cycles": "≥10000次",
    },
    "312": {
        "name": "312系列", "subtitle": "大电流主干供电",
        "insert_width": 7.92, "insert_thickness": 0.50,
        "total_length_male": 27.0, "total_length_female": 28.5,
        "wire_range": "2.5~6.0", "rated_current": "30-40A",
        "material_male": "磷铜镀银", "material_female": "黄铜镀锡",
        "lock_bump_height": 0.6, "shoulder_width": 10.0, "shoulder_distance": 10.0,
        "voltage": "AC 600V", "contact_resistance": "≤3mΩ",
        "insulation_resistance": "≥1000MΩ", "withstand_voltage": "AC 3000V/min",
        "temperature_range": "-40℃~+150℃", "插拔力": "20~40N",
        "mating_cycles": "≥10000次",
    },
    "375": {
        "name": "375系列", "subtitle": "超大电流总电源",
        "insert_width": 9.5, "insert_thickness": 0.60,
        "total_length_male": 32.0, "total_length_female": 33.5,
        "wire_range": "4.0~10.0", "rated_current": "40-60A",
        "material_male": "黄铜镀锡", "material_female": "磷铜镀银",
        "lock_bump_height": 0.7, "shoulder_width": 12.0, "shoulder_distance": 12.0,
        "voltage": "AC 600V", "contact_resistance": "≤2mΩ",
        "insulation_resistance": "≥1000MΩ", "withstand_voltage": "AC 3000V/min",
        "temperature_range": "-40℃~+150℃", "插拔力": "25~50N",
        "mating_cycles": "≥10000次",
    },
}


@bp.route("/series", methods=["GET"])
def get_series_list():
    """获取所有端子系列列表"""
    try:
        series_list = []
        for sid, params in SERIES_BASE_PARAMS.items():
            series_list.append({
                "id": sid,
                "name": params["name"],
                "subtitle": params["subtitle"],
                "insert_width": params["insert_width"],
                "insert_thickness": params["insert_thickness"],
                "rated_current": params["rated_current"],
                "wire_range": params["wire_range"],
                "temperature_range": params["temperature_range"],
                "mating_cycles": params["mating_cycles"],
            })
        return ok({"series": series_list})
    except Exception as e:
        logger.exception("获取系列列表失败")
        return fail(str(e), 500)


@bp.route("/series/<series_id>", methods=["GET"])
def get_series_params(series_id: str):
    """获取指定系列的详细参数"""
    try:
        if series_id not in SERIES_BASE_PARAMS:
            return fail("系列不存在", 404)
        return ok(SERIES_BASE_PARAMS[series_id])
    except Exception as e:
        logger.exception("获取系列参数失败")
        return fail(str(e), 500)


def generate_male_svg(params: dict, scale: float = 25.0) -> str:
    """生成公端 SVG"""
    W, H = 800, 500
    iw = params.get("insert_width", 6.35) * scale
    it = params.get("insert_thickness", 0.4) * scale
    tl = params.get("total_length", 21.0) * scale
    lb = params.get("lock_bump_height", 0.5) * scale
    material = params.get("material", "磷铜镀银")
    series = params.get("series", "250")

    x0, y0 = 100, H / 2
    crimp_w = iw * 1.6

    svg = f'<?xml version="1.0" encoding="UTF-8"?>\n'
    svg += f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">\n'
    svg += f'<rect width="{W}" height="{H}" fill="white"/>\n'
    svg += '<defs>\n'
    svg += '<pattern id="hatch" patternUnits="userSpaceOnUse" width="6" height="6" patternTransform="rotate(45)">\n'
    svg += '<line x1="0" y1="0" x2="0" y2="6" stroke="#90caf9" stroke-width="1.5"/>\n'
    svg += '</pattern>\n'
    svg += '</defs>\n'

    # 标题
    svg += f'<text x="{W/2}" y="30" text-anchor="middle" font-family="Microsoft YaHei" font-size="18" font-weight="bold" fill="#1565c0">{series}系列 公端零件图</text>\n'
    svg += f'<text x="{W/2}" y="52" text-anchor="middle" font-family="Microsoft YaHei" font-size="11" fill="#666">材料: {material} · 插片宽 {params.get("insert_width",6.35)}mm · 料厚 {params.get("insert_thickness",0.4)}mm</text>\n'

    # 主视图路径
    path_d = f'M {x0} {y0 - iw/2} '
    path_d += f'L {x0 + tl*0.35} {y0 - iw/2} '
    path_d += f'L {x0 + tl*0.42} {y0 - iw/2 - 4} '
    path_d += f'L {x0 + tl*0.5} {y0 - iw/2 - 4} '
    path_d += f'L {x0 + tl*0.55} {y0 - iw - 8} '
    path_d += f'L {x0 + tl*0.62} {y0 - iw - 6} '
    path_d += f'L {x0 + tl*0.68} {y0 - crimp_w/2} '
    path_d += f'L {x0 + tl} {y0 - crimp_w/2} '
    path_d += f'L {x0 + tl} {y0 + crimp_w/2} '
    path_d += f'L {x0 + tl*0.68} {y0 + crimp_w/2} '
    path_d += f'L {x0 + tl*0.62} {y0 + iw + 6} '
    path_d += f'L {x0 + tl*0.55} {y0 + iw + 8} '
    path_d += f'L {x0 + tl*0.5} {y0 + iw/2 + 4} '
    path_d += f'L {x0 + tl*0.42} {y0 + iw/2 + 4} '
    path_d += f'L {x0 + tl*0.35} {y0 + iw/2} '
    path_d += f'L {x0} {y0 + iw/2} Z'

    svg += f'<path d="{path_d}" fill="url(#hatch)" stroke="#1565c0" stroke-width="2"/>\n'

    # 头部倒角
    svg += f'<path d="M {x0} {y0 - iw/2} L {x0 - 6} {y0 - iw/2 + 6} L {x0 - 6} {y0 + iw/2 - 6} L {x0} {y0 + iw/2}" fill="none" stroke="#1565c0" stroke-width="2"/>\n'

    # 锁扣凸台
    lbx = x0 + tl * 0.22
    svg += f'<path d="M {lbx} {y0 - iw/2} q 4 -{lb} 8 0" fill="none" stroke="#c62828" stroke-width="1.5"/>\n'
    svg += f'<path d="M {lbx} {y0 + iw/2} q 4 {lb} 8 0" fill="none" stroke="#c62828" stroke-width="1.5"/>\n'

    # 中心线
    svg += f'<line x1="{x0 - 15}" y1="{y0}" x2="{x0 + tl + 20}" y2="{y0}" stroke="#0d47a1" stroke-width="1" stroke-dasharray="8,4"/>\n'

    # 尺寸标注 - 总长度
    dim_y = y0 + crimp_w/2 + 40
    svg += f'<line x1="{x0}" y1="{dim_y}" x2="{x0 + tl}" y2="{dim_y}" stroke="#d32f2f" stroke-width="1"/>\n'
    svg += f'<line x1="{x0}" y1="{dim_y-4}" x2="{x0}" y2="{dim_y+4}" stroke="#d32f2f" stroke-width="1"/>\n'
    svg += f'<line x1="{x0+tl}" y1="{dim_y-4}" x2="{x0+tl}" y2="{dim_y+4}" stroke="#d32f2f" stroke-width="1"/>\n'
    svg += f'<text x="{x0 + tl/2}" y="{dim_y - 6}" text-anchor="middle" font-family="Consolas" font-size="11" fill="#d32f2f">总长 {params.get("total_length", 21.0)} mm</text>\n'

    # 尺寸标注 - 插片宽度
    dim_x = x0 - 50
    svg += f'<line x1="{dim_x}" y1="{y0 - iw/2}" x2="{dim_x}" y2="{y0 + iw/2}" stroke="#d32f2f" stroke-width="1"/>\n'
    svg += f'<line x1="{dim_x-4}" y1="{y0 - iw/2}" x2="{dim_x+4}" y2="{y0 - iw/2}" stroke="#d32f2f" stroke-width="1"/>\n'
    svg += f'<line x1="{dim_x-4}" y1="{y0 + iw/2}" x2="{dim_x+4}" y2="{y0 + iw/2}" stroke="#d32f2f" stroke-width="1"/>\n'
    svg += f'<text x="{dim_x - 8}" y="{y0}" text-anchor="end" font-family="Consolas" font-size="11" fill="#d32f2f" transform="rotate(-90 {dim_x - 8} {y0})">宽 {params.get("insert_width", 6.35)} mm</text>\n'

    # 尺寸标注 - 料厚
    tv_y = y0 + 120
    svg += f'<rect x="{x0}" y="{tv_y - it/2}" width="{tl}" height="{it}" fill="#e3f2fd" stroke="#1565c0" stroke-width="1.5"/>\n'
    svg += f'<text x="{x0 + tl/2}" y="{tv_y - it/2 - 8}" text-anchor="middle" font-size="11" fill="#666">俯视图 · 料厚 t={params.get("insert_thickness", 0.4)} mm</text>\n'
    svg += f'<line x1="{x0 - 10}" y1="{tv_y}" x2="{x0 + tl + 10}" y2="{tv_y}" stroke="#0d47a1" stroke-width="1" stroke-dasharray="6,3"/>\n'

    # 技术参数表
    table_x = x0 + tl + 80
    table_y = 80
    table_w = 260
    rows = [
        ("参数名称", "参数值"),
        ("系列型号", f"{series}系列"),
        ("插片宽度", f'{params.get("insert_width", 6.35)} mm'),
        ("料厚", f'{params.get("insert_thickness", 0.4)} mm'),
        ("总长度", f'{params.get("total_length", 21.0)} mm'),
        ("锁扣高度", f'{params.get("lock_bump_height", 0.5)} mm'),
        ("材料", material),
        ("额定电流", params.get("rated_current", "15-20A")),
        ("线径范围", params.get("wire_range", "0.5~4.0") + " mm²"),
        ("工作温度", params.get("temperature_range", "-40℃~+150℃")),
        ("插拔寿命", params.get("mating_cycles", "≥10000次")),
    ]
    row_h = 22
    for i, (k, v) in enumerate(rows):
        y = table_y + i * row_h
        bg = '#e3f2fd' if i == 0 else 'white'
        fw = 'bold' if i == 0 else 'normal'
        fs = '11' if i == 0 else '10'
        svg += f'<rect x="{table_x}" y="{y}" width="{table_w}" height="{row_h}" fill="{bg}" stroke="#90caf9" stroke-width="0.8"/>\n'
        svg += f'<text x="{table_x + 10}" y="{y + 14}" font-family="Microsoft YaHei" font-size="{fs}" fill="#333" font-weight="{fw}">{k}</text>\n'
        svg += f'<text x="{table_x + table_w - 10}" y="{y + 14}" text-anchor="end" font-family="Consolas" font-size="10" fill="#333" font-weight="{fw}">{v}</text>\n'

    svg += '</svg>\n'
    return svg


def generate_female_svg(params: dict, scale: float = 25.0) -> str:
    """生成母端 SVG"""
    W, H = 800, 500
    iw = params.get("insert_width", 6.35) * scale
    tl = params.get("total_length", 22.5) * scale
    body_od = iw + 20
    material = params.get("material", "磷铜镀银")
    series = params.get("series", "250")

    x0, y0 = 100, H / 2
    crimp_w = body_od * 1.3

    svg = f'<?xml version="1.0" encoding="UTF-8"?>\n'
    svg += f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">\n'
    svg += f'<rect width="{W}" height="{H}" fill="white"/>\n'
    svg += '<defs>\n'
    svg += '<pattern id="hatch-f" patternUnits="userSpaceOnUse" width="6" height="6" patternTransform="rotate(45)">\n'
    svg += '<line x1="0" y1="0" x2="0" y2="6" stroke="#a5d6a7" stroke-width="1.5"/>\n'
    svg += '</pattern>\n'
    svg += '</defs>\n'

    svg += f'<text x="{W/2}" y="30" text-anchor="middle" font-family="Microsoft YaHei" font-size="18" font-weight="bold" fill="#2e7d32">{series}系列 母端零件图</text>\n'
    svg += f'<text x="{W/2}" y="52" text-anchor="middle" font-family="Microsoft YaHei" font-size="11" fill="#666">材料: {material} · 插口宽 {params.get("insert_width",6.35)}mm · 双弧弹性接触</text>\n'

    # 主视图
    path_d = f'M {x0} {y0 - (iw+2)/2} '
    path_d += f'L {x0 + 6} {y0 - (iw+2)/2 - 4} '
    path_d += f'L {x0 + tl*0.15} {y0 - (iw+2)/2 - 4} '
    path_d += f'L {x0 + tl*0.22} {y0 - body_od/2} '
    path_d += f'L {x0 + tl*0.55} {y0 - body_od/2} '
    path_d += f'L {x0 + tl*0.62} {y0 - body_od/2 + 5} '
    path_d += f'L {x0 + tl*0.68} {y0 - crimp_w/2} '
    path_d += f'L {x0 + tl} {y0 - crimp_w/2} '
    path_d += f'L {x0 + tl} {y0 + crimp_w/2} '
    path_d += f'L {x0 + tl*0.68} {y0 + crimp_w/2} '
    path_d += f'L {x0 + tl*0.62} {y0 + body_od/2 - 5} '
    path_d += f'L {x0 + tl*0.55} {y0 + body_od/2} '
    path_d += f'L {x0 + tl*0.22} {y0 + body_od/2} '
    path_d += f'L {x0 + tl*0.15} {y0 + (iw+2)/2 + 4} '
    path_d += f'L {x0 + 6} {y0 + (iw+2)/2 + 4} '
    path_d += f'L {x0} {y0 + (iw+2)/2} Z'

    svg += f'<path d="{path_d}" fill="url(#hatch-f)" stroke="#2e7d32" stroke-width="2"/>\n'

    # 导入口喇叭口
    svg += f'<path d="M {x0} {y0 - (iw+2)/2} L {x0 - 8} {y0 - (iw+2)/2 + 9} L {x0 - 8} {y0 + (iw+2)/2 - 9} L {x0} {y0 + (iw+2)/2}" fill="none" stroke="#2e7d32" stroke-width="2"/>\n'

    # 接触弹片
    sp_x = x0 + tl * 0.25
    sp_seg = tl * 0.08
    sp_top = y0 - (iw+2)/2 + 4
    sp_bot = y0 + (iw+2)/2 - 4
    svg += f'<path d="M {sp_x} {sp_top} q {sp_seg} -3 {sp_seg*2} 0 q {sp_seg} 3 {sp_seg*2} 0" fill="none" stroke="#c62828" stroke-width="1.5"/>\n'
    svg += f'<path d="M {sp_x} {sp_bot} q {sp_seg} 3 {sp_seg*2} 0 q {sp_seg} -3 {sp_seg*2} 0" fill="none" stroke="#c62828" stroke-width="1.5"/>\n'

    # 锁孔
    lh_x = x0 + tl * 0.35
    svg += f'<rect x="{lh_x - 4}" y="{y0 - body_od/2 - 1}" width="8" height="4" rx="1.5" fill="none" stroke="#c62828" stroke-width="1.2"/>\n'
    svg += f'<rect x="{lh_x - 4}" y="{y0 + body_od/2 - 3}" width="8" height="4" rx="1.5" fill="none" stroke="#c62828" stroke-width="1.2"/>\n'

    # 中心线
    svg += f'<line x1="{x0 - 15}" y1="{y0}" x2="{x0 + tl + 20}" y2="{y0}" stroke="#1b5e20" stroke-width="1" stroke-dasharray="8,4"/>\n'

    # 尺寸标注
    dim_y = y0 + crimp_w/2 + 40
    svg += f'<line x1="{x0}" y1="{dim_y}" x2="{x0 + tl}" y2="{dim_y}" stroke="#d32f2f" stroke-width="1"/>\n'
    svg += f'<text x="{x0 + tl/2}" y="{dim_y - 6}" text-anchor="middle" font-family="Consolas" font-size="11" fill="#d32f2f">总长 {params.get("total_length", 22.5)} mm</text>\n'

    dim_x = x0 - 55
    svg += f'<line x1="{dim_x}" y1="{y0 - body_od/2}" x2="{dim_x}" y2="{y0 + body_od/2}" stroke="#d32f2f" stroke-width="1"/>\n'
    svg += f'<text x="{dim_x - 8}" y="{y0}" text-anchor="end" font-family="Consolas" font-size="11" fill="#d32f2f" transform="rotate(-90 {dim_x - 8} {y0})">外径 {round(body_od/scale, 2)} mm</text>\n'

    # 技术参数表
    table_x = x0 + tl + 80
    table_y = 80
    table_w = 260
    rows = [
        ("参数名称", "参数值"),
        ("系列型号", f"{series}系列"),
        ("插口宽度", f'{params.get("insert_width", 6.35)} mm'),
        ("筒身外径", f'{round(body_od/scale, 2)} mm'),
        ("总长度", f'{params.get("total_length", 22.5)} mm'),
        ("材料", material),
        ("接触方式", "双弧弹性面接触"),
        ("接触电阻", params.get("contact_resistance", "≤5mΩ")),
        ("额定电流", params.get("rated_current", "15-20A")),
        ("插拔力", params.get("插拔力", "15~35N")),
        ("插拔寿命", params.get("mating_cycles", "≥10000次")),
    ]
    row_h = 22
    for i, (k, v) in enumerate(rows):
        y = table_y + i * row_h
        bg = '#e8f5e9' if i == 0 else 'white'
        fw = 'bold' if i == 0 else 'normal'
        svg += f'<rect x="{table_x}" y="{y}" width="{table_w}" height="{row_h}" fill="{bg}" stroke="#a5d6a7" stroke-width="0.8"/>\n'
        svg += f'<text x="{table_x + 10}" y="{y + 14}" font-family="Microsoft YaHei" font-size="{11 if i == 0 else 10}" fill="#333" font-weight="{fw}">{k}</text>\n'
        svg += f'<text x="{table_x + table_w - 10}" y="{y + 14}" text-anchor="end" font-family="Consolas" font-size="10" fill="#333" font-weight="{fw}">{v}</text>\n'

    svg += '</svg>\n'
    return svg


def generate_assembly_svg(params: dict, scale: float = 25.0) -> str:
    """生成装配图 SVG"""
    W, H = 800, 500
    iw = params.get("insert_width", 6.35) * scale
    male_len = params.get("male_length", 21.0) * scale
    female_len = params.get("female_length", 22.5) * scale
    overlap = male_len * 0.4
    series = params.get("series", "250")

    male_x = 120
    female_x = male_x + male_len - overlap
    y0 = H / 2
    female_od = iw + 18

    svg = f'<?xml version="1.0" encoding="UTF-8"?>\n'
    svg += f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">\n'
    svg += f'<rect width="{W}" height="{H}" fill="white"/>\n'

    svg += f'<text x="{W/2}" y="30" text-anchor="middle" font-family="Microsoft YaHei" font-size="18" font-weight="bold" fill="#1565c0">{series}系列 公母端装配图</text>\n'
    svg += f'<text x="{W/2}" y="52" text-anchor="middle" font-family="Microsoft YaHei" font-size="11" fill="#666">插接状态 · 双弧弹性接触 · 额定电流 {params.get("rated_current", "15-20A")}</text>\n'

    # 公端
    svg += f'<rect x="{male_x}" y="{y0 - iw/2}" width="{male_len}" height="{iw}" fill="#bbdefb" stroke="#1565c0" stroke-width="2"/>\n'
    # 公端倒角
    svg += f'<path d="M {male_x} {y0 - iw/2} L {male_x - 6} {y0 - iw/2 + 6} L {male_x - 6} {y0 + iw/2 - 6} L {male_x} {y0 + iw/2}" fill="none" stroke="#1565c0" stroke-width="2"/>\n'

    # 母端
    svg += f'<rect x="{female_x}" y="{y0 - female_od/2}" width="{female_len}" height="{female_od}" fill="#c8e6c9" fill-opacity="0.6" stroke="#2e7d32" stroke-width="2"/>\n'

    # 接触区
    contact_x = female_x + 10
    contact_w = female_len * 0.3
    svg += f'<rect x="{contact_x}" y="{y0 - iw/2 - 2}" width="{contact_w}" height="{iw + 4}" fill="#ffeb3b" fill-opacity="0.5" stroke="#f9a825" stroke-width="1.5" rx="2"/>\n'

    # 中心线
    total_r = female_x + female_len - male_x
    svg += f'<line x1="{male_x - 15}" y1="{y0}" x2="{female_x + female_len + 15}" y2="{y0}" stroke="#666" stroke-width="1" stroke-dasharray="8,4"/>\n'

    # 标签
    svg += f'<text x="{male_x + male_len/2}" y="{y0 - iw/2 - 12}" text-anchor="middle" font-size="12" fill="#1565c0" font-weight="bold">公端</text>\n'
    svg += f'<text x="{female_x + female_len/2}" y="{y0 - female_od/2 - 12}" text-anchor="middle" font-size="12" fill="#2e7d32" font-weight="bold">母端</text>\n'
    svg += f'<text x="{contact_x + contact_w/2}" y="{y0 - iw/2 - 10}" text-anchor="middle" font-size="10" fill="#e65100" font-weight="bold">接触区</text>\n'

    # 尺寸标注
    dim_y = y0 + female_od/2 + 40
    svg += f'<line x1="{male_x}" y1="{dim_y}" x2="{female_x + female_len}" y2="{dim_y}" stroke="#d32f2f" stroke-width="1"/>\n'
    svg += f'<text x="{(male_x + female_x + female_len)/2}" y="{dim_y - 6}" text-anchor="middle" font-family="Consolas" font-size="11" fill="#d32f2f">插接总长 {round(total_r/scale, 1)} mm</text>\n'

    dim_y2 = dim_y + 25
    svg += f'<line x1="{male_x}" y1="{dim_y2}" x2="{female_x}" y2="{dim_y2}" stroke="#d32f2f" stroke-width="1"/>\n'
    svg += f'<text x="{(male_x + female_x)/2}" y="{dim_y2 - 6}" text-anchor="middle" font-family="Consolas" font-size="10" fill="#d32f2f">插接深度 {round(overlap/scale, 1)} mm</text>\n'

    # 参数表
    table_x = 50
    table_y = y0 + 80
    table_w = W - 100
    rows = [
        ("系列", series, "插片宽度", f'{params.get("insert_width", 6.35)} mm', "额定电流", params.get("rated_current", "15-20A")),
        ("公端材质", params.get("male_material", "磷铜镀银"), "母端材质", params.get("female_material", "磷铜镀银"), "线径范围", params.get("wire_range", "0.5~4.0") + " mm²"),
        ("接触方式", "双弧弹性面接触", "锁扣方式", "凸台-锁孔防脱", "插拔力", params.get("插拔力", "15~35N")),
        ("额定电压", params.get("voltage", "AC 500V"), "接触电阻", params.get("contact_resistance", "≤5mΩ"), "绝缘电阻", params.get("insulation_resistance", "≥1000MΩ")),
        ("工作温度", params.get("temperature_range", "-40℃~+150℃"), "耐压", params.get("withstand_voltage", "AC 2500V/min"), "插拔寿命", params.get("mating_cycles", "≥10000次")),
    ]

    col_w = table_w / 6
    row_h = 26
    header = ["项目", "参数", "项目", "参数", "项目", "参数"]
    for j, h in enumerate(header):
        x = table_x + j * col_w
        svg += f'<rect x="{x}" y="{table_y}" width="{col_w}" height="{row_h}" fill="#e3f2fd" stroke="#90caf9" stroke-width="0.8"/>\n'
        svg += f'<text x="{x + col_w/2}" y="{table_y + 16}" text-anchor="middle" font-size="11" fill="#1565c0" font-weight="bold">{h}</text>\n'
    for i, row in enumerate(rows):
        y = table_y + (i + 1) * row_h
        for j, cell in enumerate(row):
            x = table_x + j * col_w
            svg += f'<rect x="{x}" y="{y}" width="{col_w}" height="{row_h}" fill="white" stroke="#bbdefb" stroke-width="0.5"/>\n'
            is_label = j % 2 == 0
            fw = 'bold' if is_label else 'normal'
            fc = '#666' if is_label else '#333'
            ff = 'Microsoft YaHei' if is_label else 'Consolas'
            svg += f'<text x="{x + col_w/2}" y="{y + 16}" text-anchor="middle" font-family="{ff}" font-size="10" fill="{fc}" font-weight="{fw}">{cell}</text>\n'

    svg += '</svg>\n'
    return svg


@bp.route("/generate", methods=["POST"])
def generate_drawing():
    """参数化生成端子图纸"""
    try:
        data = request.get_json() or {}
        drawing_type = data.get("type", "male")
        series = data.get("series", "250")

        base_params = SERIES_BASE_PARAMS.get(series, SERIES_BASE_PARAMS["250"]).copy()

        params = {
            "series": series,
            "insert_width": float(data.get("insert_width", base_params["insert_width"])),
            "insert_thickness": float(data.get("insert_thickness", base_params["insert_thickness"])),
            "total_length": float(data.get("total_length", base_params["total_length_male"])),
            "lock_bump_height": float(data.get("lock_bump_height", base_params["lock_bump_height"])),
            "material": data.get("material", base_params["material_male"]),
            "rated_current": base_params["rated_current"],
            "wire_range": base_params["wire_range"],
            "temperature_range": base_params["temperature_range"],
            "mating_cycles": base_params["mating_cycles"],
            "contact_resistance": base_params["contact_resistance"],
            "insulation_resistance": base_params["insulation_resistance"],
            "withstand_voltage": base_params["withstand_voltage"],
            "voltage": base_params["voltage"],
            "插拔力": base_params["插拔力"],
            "male_length": base_params["total_length_male"],
            "female_length": base_params["total_length_female"],
            "male_material": base_params["material_male"],
            "female_material": base_params["material_female"],
        }

        scale = float(data.get("scale", 25.0))

        if drawing_type == "male":
            svg = generate_male_svg(params, scale)
        elif drawing_type == "female":
            params["total_length"] = float(data.get("total_length", base_params["total_length_female"]))
            params["material"] = data.get("material", base_params["material_female"])
            svg = generate_female_svg(params, scale)
        elif drawing_type == "assembly":
            svg = generate_assembly_svg(params, scale)
        else:
            return fail("不支持的图纸类型", 400)

        return ok({
            "svg": svg,
            "params": params,
            "type": drawing_type,
        })
    except Exception as e:
        logger.exception("生成图纸失败")
        return fail(str(e), 500)


@bp.route("/download", methods=["POST"])
def download_drawing():
    """下载生成的图纸"""
    try:
        data = request.get_json() or {}
        drawing_type = data.get("type", "male")
        series = data.get("series", "250")

        base_params = SERIES_BASE_PARAMS.get(series, SERIES_BASE_PARAMS["250"]).copy()
        params = {
            "series": series,
            "insert_width": float(data.get("insert_width", base_params["insert_width"])),
            "insert_thickness": float(data.get("insert_thickness", base_params["insert_thickness"])),
            "total_length": float(data.get("total_length", base_params["total_length_male"])),
            "lock_bump_height": float(data.get("lock_bump_height", base_params["lock_bump_height"])),
            "material": data.get("material", base_params["material_male"]),
            "rated_current": base_params["rated_current"],
            "wire_range": base_params["wire_range"],
            "temperature_range": base_params["temperature_range"],
            "mating_cycles": base_params["mating_cycles"],
            "contact_resistance": base_params["contact_resistance"],
            "insulation_resistance": base_params["insulation_resistance"],
            "withstand_voltage": base_params["withstand_voltage"],
            "voltage": base_params["voltage"],
            "插拔力": base_params["插拔力"],
            "male_length": base_params["total_length_male"],
            "female_length": base_params["total_length_female"],
            "male_material": base_params["material_male"],
            "female_material": base_params["material_female"],
        }

        scale = float(data.get("scale", 25.0))

        if drawing_type == "male":
            svg = generate_male_svg(params, scale)
            filename = f"{series}-公端-参数化设计.svg"
        elif drawing_type == "female":
            params["total_length"] = float(data.get("total_length", base_params["total_length_female"]))
            params["material"] = data.get("material", base_params["material_female"])
            svg = generate_female_svg(params, scale)
            filename = f"{series}-母端-参数化设计.svg"
        elif drawing_type == "assembly":
            svg = generate_assembly_svg(params, scale)
            filename = f"{series}-装配图-参数化设计.svg"
        else:
            return fail("不支持的图纸类型", 400)

        return Response(
            svg,
            mimetype="image/svg+xml",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except Exception as e:
        logger.exception("下载图纸失败")
        return fail(str(e), 500)
