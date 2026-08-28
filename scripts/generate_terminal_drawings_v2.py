#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
端子设计CAD图纸生成器 V2.0 - 增强版
为每个系列生成完整的一整套设计图纸
包含：多视图、剖面图、详细公差标注、技术要求、表面粗糙度、形位公差
"""

import os
import json

TERMINAL_SERIES = {
    "110": {
        "name": "110系列", "subtitle": "微电流信号与传感器",
        "insert_width": 2.8, "insert_thickness": 0.3,
        "total_length_male": 14.0, "total_length_female": 15.0,
        "wire_range": "0.3~0.5", "rated_current": "3A",
        "material_male": "磷铜镀锡", "material_female": "磷铜镀锡",
        "insulation_male": "PVC预绝缘(红)", "insulation_female": "PVC预绝缘",
        "lock_bump_height": 0.2, "shoulder_width": None, "shoulder_distance": None,
        "strip_width": 12.0, "step_distance": 8.0, "stations": 6,
        "voltage": "AC 300V", "contact_resistance": "≤10mΩ",
        "insulation_resistance": "≥100MΩ", "withstand_voltage": "AC 1500V/min",
        "temperature_range": "-40℃~+105℃", "插拔力": "5~20N",
        "mating_cycles": "≥5000次", "flame_rating": "UL94 V-0",
    },
    "187": {
        "name": "187系列", "subtitle": "中小电流信号与辅助电源",
        "insert_width": 4.75, "insert_thickness": 0.35,
        "total_length_male": 18.0, "total_length_female": 19.5,
        "wire_range": "0.5~1.5", "rated_current": "8-10A",
        "material_male": "黄铜镀锡", "material_female": "磷铜镀银",
        "insulation_male": "PVC预绝缘(红蓝)", "insulation_female": "尼龙全包覆",
        "lock_bump_height": 0.4, "shoulder_width": 6.5, "shoulder_distance": 6.0,
        "strip_width": 18.0, "step_distance": 10.0, "stations": 6,
        "voltage": "AC 300V", "contact_resistance": "≤8mΩ",
        "insulation_resistance": "≥100MΩ", "withstand_voltage": "AC 2000V/min",
        "temperature_range": "-40℃~+125℃", "插拔力": "10~30N",
        "mating_cycles": "≥5000次", "flame_rating": "UL94 V-0",
    },
    "205": {
        "name": "205系列", "subtitle": "欧规辅助电源",
        "insert_width": 5.2, "insert_thickness": 0.35,
        "total_length_male": 19.0, "total_length_female": 20.0,
        "wire_range": "0.5~1.5", "rated_current": "12A",
        "material_male": "黄铜镀锡", "material_female": "黄铜镀锡",
        "insulation_male": "PVC预绝缘", "insulation_female": "PVC红/蓝",
        "lock_bump_height": 0.4, "shoulder_width": 7.0, "shoulder_distance": 6.5,
        "strip_width": 20.0, "step_distance": 11.0, "stations": 6,
        "voltage": "AC 300V", "contact_resistance": "≤8mΩ",
        "insulation_resistance": "≥100MΩ", "withstand_voltage": "AC 2000V/min",
        "temperature_range": "-40℃~+125℃", "插拔力": "10~30N",
        "mating_cycles": "≥5000次", "flame_rating": "UL94 V-0",
    },
    "250": {
        "name": "250系列(核心)", "subtitle": "主力电源与电机驱动",
        "insert_width": 6.35, "insert_thickness": 0.40,
        "total_length_male": 21.0, "total_length_female": 22.5,
        "wire_range": "0.5~4.0", "rated_current": "15-20A",
        "material_male": "磷铜镀银", "material_female": "磷铜镀银",
        "insulation_male": "尼龙预绝缘", "insulation_female": "尼龙预绝缘",
        "lock_bump_height": 0.5, "shoulder_width": 7.85, "shoulder_distance": 7.5,
        "strip_width": 24.0, "step_distance": 15.0, "stations": 6,
        "voltage": "AC 500V", "contact_resistance": "≤5mΩ",
        "insulation_resistance": "≥1000MΩ", "withstand_voltage": "AC 2500V/min",
        "temperature_range": "-40℃~+150℃", "插拔力": "15~35N",
        "mating_cycles": "≥10000次", "flame_rating": "UL94 V-0",
    },
    "312": {
        "name": "312系列", "subtitle": "大电流主干供电",
        "insert_width": 7.92, "insert_thickness": 0.50,
        "total_length_male": 27.0, "total_length_female": 28.5,
        "wire_range": "2.5~6.0", "rated_current": "30-40A",
        "material_male": "磷铜镀银", "material_female": "黄铜镀锡",
        "insulation_male": "尼龙预绝缘", "insulation_female": "尼龙全包覆",
        "lock_bump_height": 0.6, "shoulder_width": 10.0, "shoulder_distance": 10.0,
        "strip_width": 28.0, "step_distance": 18.0, "stations": 6,
        "voltage": "AC 600V", "contact_resistance": "≤3mΩ",
        "insulation_resistance": "≥1000MΩ", "withstand_voltage": "AC 3000V/min",
        "temperature_range": "-40℃~+150℃", "插拔力": "20~40N",
        "mating_cycles": "≥10000次", "flame_rating": "UL94 V-0",
    },
    "375": {
        "name": "375系列", "subtitle": "超大电流总电源",
        "insert_width": 9.5, "insert_thickness": 0.60,
        "total_length_male": 32.0, "total_length_female": 33.5,
        "wire_range": "4.0~10.0", "rated_current": "40-60A",
        "material_male": "黄铜镀锡", "material_female": "磷铜镀银",
        "insulation_male": "PVC预绝缘", "insulation_female": "裸端/预绝缘",
        "lock_bump_height": 0.7, "shoulder_width": 12.0, "shoulder_distance": 12.0,
        "strip_width": 34.0, "step_distance": 22.0, "stations": 6,
        "voltage": "AC 600V", "contact_resistance": "≤2mΩ",
        "insulation_resistance": "≥1000MΩ", "withstand_voltage": "AC 3000V/min",
        "temperature_range": "-40℃~+150℃", "插拔力": "25~50N",
        "mating_cycles": "≥10000次", "flame_rating": "UL94 V-0",
    },
}

AUX_TERMINALS = {
    "OT_M4": {"name": "OT环形端子M4", "type": "ot_ring", "bolt_diameter": 4.3,
              "wire_range": "0.5~4.0", "rated_current": "—",
              "material": "黄铜镀锡", "insulation": "黄绿双色PVC",
              "voltage": "AC 600V", "temperature_range": "-40℃~+105℃"},
    "U_M4": {"name": "U型叉形端子M4", "type": "u_fork", "bolt_diameter": 4.3,
             "wire_range": "0.5~4.0", "rated_current": "—",
             "material": "黄铜镀锡", "insulation": "PVC绝缘",
             "voltage": "AC 600V", "temperature_range": "-40℃~+105℃"},
    "tube": {"name": "管型预绝缘端子", "type": "tube",
             "wire_range": "0.5~4.0", "rated_current": "—",
             "material": "紫铜镀锡", "insulation": "PVC绝缘护套",
             "voltage": "AC 600V", "temperature_range": "-40℃~+105℃"},
}


def svg_header(W, H):
    return '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d">\n' % (W, H)


def svg_footer():
    return '</svg>\n'


def svg_styles(series_id, color_scheme='blue'):
    colors = {
        'blue': ('#1565c0', '#90caf9', '#e3f2fd', '#0d47a1'),
        'green': ('#2e7d32', '#a5d6a7', '#e8f5e9', '#1b5e20'),
        'orange': ('#e65100', '#ffcc80', '#fff3e0', '#bf360c'),
    }
    c = colors.get(color_scheme, colors['blue'])
    s = '<defs>\n'
    s += '<style>\n'
    s += '.title { font-family: "Microsoft YaHei", sans-serif; font-size: 18px; font-weight: bold; fill: #1a1a1a; }\n'
    s += '.subtitle { font-family: "Microsoft YaHei", sans-serif; font-size: 12px; fill: #666; }\n'
    s += '.view-title { font-family: "Microsoft YaHei", sans-serif; font-size: 13px; font-weight: bold; fill: %s; }\n' % c[0]
    s += '.dim-text { font-family: Consolas, monospace; font-size: 10px; fill: #d32f2f; }\n'
    s += '.dim-line { stroke: #d32f2f; stroke-width: 0.8; fill: none; }\n'
    s += '.part-outline { stroke: %s; stroke-width: 1.5; fill: none; }\n' % c[0]
    s += '.section-line { stroke: %s; stroke-width: 1; stroke-dasharray: 4,3; fill: none; }\n' % c[0]
    s += '.hatch { fill: url(#hatch-%s); }\n' % series_id
    s += '.insulation { fill: #f44336; fill-opacity: 0.25; stroke: #c62828; stroke-width: 1.2; stroke-dasharray: 5,3; }\n'
    s += '.table-border { stroke: #999; stroke-width: 0.8; fill: none; }\n'
    s += '.table-header { fill: %s; }\n' % c[2]
    s += '.table-text { font-family: "Microsoft YaHei", sans-serif; font-size: 10px; fill: #333; }\n'
    s += '.tolerance-text { font-family: Consolas, monospace; font-size: 9px; fill: #d32f2f; }\n'
    s += '.gd-tolerance { font-family: Consolas, monospace; font-size: 9px; fill: #1a1a1a; }\n'
    s += '.tech-note { font-family: "Microsoft YaHei", sans-serif; font-size: 10px; fill: #333; }\n'
    s += '.tech-note-title { font-family: "Microsoft YaHei", sans-serif; font-size: 11px; font-weight: bold; fill: #1a1a1a; }\n'
    s += '.center-line { stroke: %s; stroke-width: 0.8; stroke-dasharray: 6,3; fill: none; }\n' % c[3]
    s += '.hidden-line { stroke: #999; stroke-width: 0.8; stroke-dasharray: 3,2; fill: none; }\n'
    s += '.surface-roughness { font-family: Consolas, monospace; font-size: 9px; fill: #333; }\n'
    s += '</style>\n'
    s += '<pattern id="hatch-%s" patternUnits="userSpaceOnUse" width="5" height="5" patternTransform="rotate(45)">\n' % series_id
    s += '<line x1="0" y1="0" x2="0" y2="5" stroke="%s" stroke-width="1.2"/>\n' % c[1]
    s += '</pattern>\n'
    s += '</defs>\n'
    return s


def svg_title_bar(W, title, subtitle):
    s = '<rect x="0" y="0" width="%d" height="45" fill="#f5f5f5" stroke="#ddd" stroke-width="0.5"/>\n' % W
    s += '<text x="%d" y="20" text-anchor="middle" class="title">%s</text>\n' % (W/2, title)
    s += '<text x="%d" y="37" text-anchor="middle" class="subtitle">%s</text>\n' % (W/2, subtitle)
    return s


def svg_param_table(table_x, table_y, table_w, rows):
    s = ''
    row_h = 20
    col_n = len(rows[0])
    col_w = table_w / col_n
    for i, row in enumerate(rows):
        y = table_y + i * row_h
        for j, cell in enumerate(row):
            x = table_x + j * col_w
            cls = 'table-header' if i == 0 else ''
            s += '<rect x="%g" y="%g" width="%g" height="%g" class="table-border %s"/>\n' % (x, y, col_w, row_h, cls)
            bold = 'style="font-weight:bold;"' if i == 0 else ''
            s += '<text x="%g" y="%g" text-anchor="middle" class="table-text" %s>%s</text>\n' % (x + col_w/2, y + 13, bold, cell)
    return s


def svg_title_block(x, y, w, h, drawing_name, drawing_no='', scale='1:1', 
                    material='', proportion='', designer='端子设计部', date='2026-07-26'):
    s = ''
    rh = h / 5
    col1, col2, col3 = w * 0.15, w * 0.5, w * 0.35
    # 外框
    s += '<rect x="%g" y="%g" width="%g" height="%g" class="table-border"/>\n' % (x, y, w, h)
    # 横线
    for i in range(1, 5):
        s += '<line x1="%g" y1="%g" x2="%g" y2="%g" class="table-border"/>\n' % (x, y + i*rh, x + w, y + i*rh)
    # 竖线
    s += '<line x1="%g" y1="%g" x2="%g" y2="%g" class="table-border"/>\n' % (x + col1, y, x + col1, y + h)
    s += '<line x1="%g" y1="%g" x2="%g" y2="%g" class="table-border"/>\n' % (x + col1 + col2, y, x + col1 + col2, y + h)
    # 内容
    s += '<text x="%g" y="%g" text-anchor="middle" class="table-text" style="font-weight:bold;">图名</text>\n' % (x + col1/2, y + rh*0.65)
    s += '<text x="%g" y="%g" text-anchor="middle" class="table-text" style="font-weight:bold;font-size:12px;">%s</text>\n' % (x + col1 + col2/2, y + rh*0.7, drawing_name)
    s += '<text x="%g" y="%g" text-anchor="middle" class="table-text" style="font-weight:bold;">比例</text>\n' % (x + col1 + col2 + col3/2, y + rh*0.65)
    s += '<text x="%g" y="%g" text-anchor="middle" class="table-text">%s</text>\n' % (x + col1 + col2 + col3/2, y + rh*1.65, scale)
    
    s += '<text x="%g" y="%g" text-anchor="middle" class="table-text" style="font-weight:bold;">材料</text>\n' % (x + col1/2, y + rh*1.65)
    s += '<text x="%g" y="%g" text-anchor="middle" class="table-text">%s</text>\n' % (x + col1 + col2/2, y + rh*1.65, material)
    
    s += '<text x="%g" y="%g" text-anchor="middle" class="table-text" style="font-weight:bold;">设计</text>\n' % (x + col1/2, y + rh*2.65)
    s += '<text x="%g" y="%g" text-anchor="middle" class="table-text">%s</text>\n' % (x + col1 + col2/2, y + rh*2.65, designer)
    s += '<text x="%g" y="%g" text-anchor="middle" class="table-text" style="font-weight:bold;">审核</text>\n' % (x + col1 + col2 + col3/2, y + rh*2.65)
    
    s += '<text x="%g" y="%g" text-anchor="middle" class="table-text" style="font-weight:bold;">图号</text>\n' % (x + col1/2, y + rh*3.65)
    s += '<text x="%g" y="%g" text-anchor="middle" class="table-text">%s</text>\n' % (x + col1 + col2/2, y + rh*3.65, drawing_no)
    s += '<text x="%g" y="%g" text-anchor="middle" class="table-text" style="font-weight:bold;">日期</text>\n' % (x + col1 + col2 + col3/2, y + rh*3.65)
    s += '<text x="%g" y="%g" text-anchor="middle" class="table-text">%s</text>\n' % (x + col1 + col2 + col3/2, y + rh*4.65, date)
    
    s += '<text x="%g" y="%g" text-anchor="middle" class="table-text" style="font-weight:bold;">版本</text>\n' % (x + col1/2, y + rh*4.65)
    s += '<text x="%g" y="%g" text-anchor="middle" class="table-text">V1.0</text>\n' % (x + col1 + col2/2, y + rh*4.65)
    return s


def dim_horizontal(x1, x2, y, text, offset=0):
    """水平尺寸标注"""
    s = ''
    s += '<line class="dim-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (x1, y, x2, y)
    s += '<line class="dim-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (x1, y-3, x1, y+3)
    s += '<line class="dim-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (x2, y-3, x2, y+3)
    s += '<text x="%g" y="%g" text-anchor="middle" class="dim-text">%s</text>\n' % ((x1+x2)/2, y - 5 + offset, text)
    return s


def dim_vertical(y1, y2, x, text, offset=0):
    """垂直尺寸标注"""
    s = ''
    s += '<line class="dim-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (x, y1, x, y2)
    s += '<line class="dim-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (x-3, y1, x+3, y1)
    s += '<line class="dim-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (x-3, y2, x+3, y2)
    s += '<text x="%g" y="%g" text-anchor="end" class="dim-text" transform="rotate(-90 %g %g)">%s</text>\n' % (x - 8 + offset, (y1+y2)/2, (y1+y2)/2, x, text)
    return s


def surface_roughness_symbol(x, y, value='Ra1.6'):
    """表面粗糙度符号"""
    s = '<path d="M %g %g L %g %g L %g %g" stroke="#333" stroke-width="1" fill="none"/>\n' % (
        x, y, x+5, y-8, x+10, y)
    s += '<text x="%g" y="%g" text-anchor="middle" class="surface-roughness">%s</text>\n' % (x+5, y-10, value)
    return s


def generate_male_part_drawing_v2(series_id, params):
    """V2.0 公端零件图 - 包含主视图、俯视图、侧视图、剖面图、详细公差"""
    W, H = 900, 750
    scale = 18
    iw = params["insert_width"] * scale
    it = params["insert_thickness"] * scale
    tl = params["total_length_male"] * scale
    lw = iw * 1.5
    x0, y0 = 180, 150

    svg = svg_header(W, H)
    svg += svg_styles(series_id, 'blue')
    svg += '<rect width="%d" height="%d" fill="white"/>\n' % (W, H)
    svg += svg_title_bar(W, '%s系列 公端零件图' % series_id, 
                         '%s · %s · 精密高速冲压件' % (params["subtitle"], params["material_male"]))

    # ===== 主视图 =====
    svg += '<text x="%g" y="%g" class="view-title">主视图</text>\n' % (x0, y0 - 15)
    
    path_d = 'M %g %g ' % (x0, y0 - iw/2)
    path_d += 'L %g %g ' % (x0 + tl*0.35, y0 - iw/2)
    path_d += 'L %g %g ' % (x0 + tl*0.4, y0 - iw/2 - 3)
    path_d += 'L %g %g ' % (x0 + tl*0.45, y0 - iw/2 - 3)
    path_d += 'L %g %g ' % (x0 + tl*0.45, y0 - (iw + 8)/2)
    path_d += 'L %g %g ' % (x0 + tl*0.6, y0 - (iw + 8)/2)
    path_d += 'L %g %g ' % (x0 + tl*0.65, y0 - lw/2)
    path_d += 'L %g %g ' % (x0 + tl, y0 - lw/2)
    path_d += 'L %g %g ' % (x0 + tl, y0 + lw/2)
    path_d += 'L %g %g ' % (x0 + tl*0.65, y0 + lw/2)
    path_d += 'L %g %g ' % (x0 + tl*0.6, y0 + (iw + 8)/2)
    path_d += 'L %g %g ' % (x0 + tl*0.45, y0 + (iw + 8)/2)
    path_d += 'L %g %g ' % (x0 + tl*0.45, y0 + iw/2 + 3)
    path_d += 'L %g %g ' % (x0 + tl*0.4, y0 + iw/2 + 3)
    path_d += 'L %g %g ' % (x0 + tl*0.35, y0 + iw/2)
    path_d += 'L %g %g Z' % (x0, y0 + iw/2)

    svg += '<g id="main-view">\n'
    svg += '<path class="part-outline" d="%s"/>\n' % path_d

    # 插片倒角
    svg += '<path class="part-outline" d="M %g %g L %g %g L %g %g L %g %g"/>\n' % (
        x0, y0 - iw/2, x0 - 5, y0 - iw/2 + 5, x0 - 5, y0 + iw/2 - 5, x0, y0 + iw/2)

    # 锁扣凸台
    lb = params["lock_bump_height"] * scale
    svg += '<path class="part-outline" d="M %g %g q 2 -%g 4 0"/>\n' % (x0 + tl*0.25, y0 - iw/2, lb)
    svg += '<path class="part-outline" d="M %g %g q 2 %g 4 0"/>\n' % (x0 + tl*0.25, y0 + iw/2, lb)

    # 定位肩
    if params.get("shoulder_width"):
        sw = params["shoulder_width"] * scale
        sd = params["shoulder_distance"] * scale
        sx = x0 + sd
        svg += '<line class="part-outline" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (sx, y0 - sw/2, sx, y0 - iw/2)
        svg += '<line class="part-outline" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (sx, y0 + sw/2, sx, y0 + iw/2)

    # 压接区域剖面线
    svg += '<rect x="%g" y="%g" width="%g" height="%g" class="hatch"/>\n' % (
        x0 + tl*0.65, y0 - lw/2 + 4, tl*0.3, lw - 8)

    # 绝缘护套
    ins_x, ins_w, ins_h = x0 + tl * 0.62, tl * 0.4, iw + 22
    svg += '<rect class="insulation" x="%g" y="%g" width="%g" height="%g" rx="3"/>\n' % (ins_x, y0 - ins_h/2, ins_w, ins_h)

    # 中心线
    svg += '<line class="center-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (x0 - 15, y0, x0 + tl + 15, y0)

    # 水平尺寸标注
    svg += dim_horizontal(x0, x0 + tl, y0 + iw/2 + 30, '%.1f' % params["total_length_male"])
    svg += dim_horizontal(x0, x0 + tl*0.35, y0 + iw/2 + 55, '插片长 %.1f' % (tl*0.35/scale))
    svg += dim_horizontal(x0 + tl*0.65, x0 + tl, y0 + iw/2 + 55, '压接区 %.1f' % (tl*0.35/scale))

    # 垂直尺寸标注
    svg += dim_vertical(y0 - iw/2, y0 + iw/2, x0 - 45, '%g' % params["insert_width"])
    svg += dim_vertical(y0 - lw/2, y0 + lw/2, x0 - 70, '压接宽 %.1f' % (lw/scale))

    # 表面粗糙度
    svg += surface_roughness_symbol(x0 + tl*0.2, y0 - iw/2 - 20, 'Ra1.6')

    # A-A 剖面指示
    sect_y = y0 - iw/2 - 35
    svg += '<line class="section-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (
        x0 + tl*0.3, sect_y - 10, x0 + tl*0.3, sect_y + 10)
    svg += '<text x="%g" y="%g" class="view-title" style="font-size:11px;">A-A</text>\n' % (x0 + tl*0.3 + 8, sect_y)

    svg += '</g>\n'

    # ===== 俯视图 =====
    tv_y = y0 + 180
    svg += '<text x="%g" y="%g" class="view-title">俯视图</text>\n' % (x0, tv_y - 15)
    svg += '<g id="top-view">\n'

    # 俯视图 - 只看到厚度方向
    svg += '<rect class="part-outline" x="%g" y="%g" width="%g" height="%g" rx="1"/>\n' % (
        x0, tv_y - it/2, tl, it)
    
    # 倒角示意
    svg += '<line class="hidden-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (
        x0 - 3, tv_y - it/2 - 2, x0, tv_y - it/2)
    svg += '<line class="hidden-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (
        x0 - 3, tv_y + it/2 + 2, x0, tv_y + it/2)

    # 中心线
    svg += '<line class="center-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (x0 - 10, tv_y, x0 + tl + 10, tv_y)

    # 料厚尺寸
    svg += dim_vertical(tv_y - it/2, tv_y + it/2, x0 - 40, 't=%.2f' % params["insert_thickness"])

    svg += '</g>\n'

    # ===== 侧视图（右视图）=====
    sv_x = x0 + tl + 120
    svg += '<text x="%g" y="%g" class="view-title">右视图</text>\n' % (sv_x - 30, y0 - 15)
    svg += '<g id="right-view">\n'

    # 侧视图 - 看到插片宽度和厚度
    svg += '<rect class="part-outline" x="%g" y="%g" width="%g" height="%g" rx="0.5"/>\n' % (
        sv_x - it/2, y0 - iw/2, it, iw)
    
    # 倒角
    svg += '<path class="part-outline" d="M %g %g L %g %g L %g %g"/>\n' % (
        sv_x - it/2 - 2, y0 - iw/2 + 3, sv_x - it/2, y0 - iw/2, sv_x - it/2, y0 - iw/2 + 3)

    # 中心线
    svg += '<line class="center-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (sv_x, y0 - iw/2 - 10, sv_x, y0 + iw/2 + 10)

    svg += '</g>\n'

    # ===== A-A 剖面图 =====
    sec_x, sec_y = sv_x + 80, y0 + 20
    svg += '<text x="%g" y="%g" class="view-title">A-A 剖视</text>\n' % (sec_x - 25, sec_y - 30)
    svg += '<g id="section-a-a">\n'

    # 剖面 - 插片部分
    sec_w = iw
    sec_h = it
    svg += '<rect x="%g" y="%g" width="%g" height="%g" class="hatch" stroke="#1565c0" stroke-width="1.5"/>\n' % (
        sec_x - sec_w/2, sec_y - sec_h/2, sec_w, sec_h)

    # 剖面标注
    svg += dim_horizontal(sec_x - sec_w/2, sec_x + sec_w/2, sec_y + sec_h/2 + 20, '%g' % params["insert_width"])
    svg += dim_vertical(sec_y - sec_h/2, sec_y + sec_h/2, sec_x + sec_w/2 + 20, '%.2f' % params["insert_thickness"])

    svg += '</g>\n'

    # ===== 尺寸参数表 =====
    table_x = 40
    table_y = H - 280
    rows = [
        ["序号", "尺寸名称", "公称尺寸", "上偏差", "下偏差", "公差", "检验工具"],
        ["1", "插片宽度B", "%g mm" % params["insert_width"], "+0.05", "-0.03", "0.08", "千分尺"],
        ["2", "料厚t", "%.2f mm" % params["insert_thickness"], "+0.02", "-0.02", "0.04", "千分尺"],
        ["3", "总长度L", "%.1f mm" % params["total_length_male"], "+0.15", "-0.10", "0.25", "游标卡尺"],
        ["4", "插片长度", "%.1f mm" % (tl*0.35/scale), "+0.10", "-0.10", "0.20", "投影仪"],
        ["5", "锁扣凸台高度", "%g mm" % params["lock_bump_height"], "+0.05", "-0.03", "0.08", "投影仪"],
        ["6", "锁扣位置", "%.1f mm" % (tl*0.25/scale), "+0.10", "-0.10", "0.20", "投影仪"],
    ]
    if params.get("shoulder_width"):
        rows.extend([
            ["7", "定位肩宽度", "%g mm" % params["shoulder_width"], "+0.05", "-0.05", "0.10", "千分尺"],
            ["8", "定位肩距离", "%g mm" % params["shoulder_distance"], "+0.10", "-0.10", "0.20", "游标卡尺"],
            ["9", "头部倒角", "C0.5", "+0.2", "-0.2", "0.4", "投影仪"],
        ])
    else:
        rows.extend([
            ["7", "头部倒角", "C0.3", "+0.15", "-0.15", "0.30", "投影仪"],
        ])

    svg += svg_param_table(table_x, table_y, 500, rows)

    # ===== 技术要求 =====
    tech_x = 570
    tech_y = H - 280
    svg += '<text x="%g" y="%g" class="tech-note-title">技术要求</text>\n' % (tech_x, tech_y)
    tech_notes = [
        "1. 材料: %s" % params["material_male"],
        "2. 表面处理: 镀锡/镀银 厚度3~5μm",
        "3. 表面粗糙度: Ra≤1.6μm（接触区）",
        "4. 毛刺高度: ≤0.03mm",
        "5. 平面度: ≤0.05mm/10mm",
        "6. 无裂纹、无变形、无锈蚀",
        "7. 额定电流: %s" % params["rated_current"],
        "8. 工作温度: %s" % params["temperature_range"],
        "9. 插拔寿命: %s" % params["mating_cycles"],
        "10. 阻燃等级: %s" % params["flame_rating"],
    ]
    for i, note in enumerate(tech_notes):
        svg += '<text x="%g" y="%g" class="tech-note">%s</text>\n' % (tech_x, tech_y + 20 + i*18, note)

    # 标题栏
    svg += svg_title_block(
        W - 280 - 20, H - 130, 280, 100,
        drawing_name='%s公端零件图' % series_id,
        drawing_no='TS-%s-M-001' % series_id,
        material=params["material_male"],
        scale='2:1',
    )

    # 图框
    svg += '<rect x="15" y="15" width="%d" height="%d" fill="none" stroke="#333" stroke-width="1"/>\n' % (W-30, H-30)
    svg += '<rect x="15" y="15" width="%d" height="20" fill="#f0f0f0" stroke="#333" stroke-width="0.5"/>\n' % (W-30)
    svg += '<text x="25" y="29" class="table-text" style="font-weight:bold;">端子设计图纸 · 共10套 · 第1张</text>\n'
    svg += '<text x="%d" y="29" text-anchor="end" class="table-text">比例 2:1</text>\n' % (W - 25)

    svg += svg_footer()
    return svg


def generate_female_part_drawing_v2(series_id, params):
    """V2.0 母端零件图 - 多视图、剖面、详细公差"""
    W, H = 900, 750
    scale = 18
    iw = params["insert_width"] * scale
    tl = params["total_length_female"] * scale
    body_od = iw + 18
    body_id = iw + 2
    lw = body_od * 1.2
    x0, y0 = 180, 150

    svg = svg_header(W, H)
    svg += svg_styles(series_id, 'green')
    svg += '<rect width="%d" height="%d" fill="white"/>\n' % (W, H)
    svg += svg_title_bar(W, '%s系列 母端零件图' % series_id,
                         '%s · %s · 精密高速冲压件' % (params["subtitle"], params["material_female"]))

    # ===== 主视图 =====
    svg += '<text x="%g" y="%g" class="view-title">主视图</text>\n' % (x0, y0 - 15)

    path_d = 'M %g %g ' % (x0, y0 - body_id/2)
    path_d += 'L %g %g ' % (x0 + 4, y0 - body_id/2 - 2)
    path_d += 'L %g %g ' % (x0 + tl*0.15, y0 - body_id/2 - 2)
    path_d += 'L %g %g ' % (x0 + tl*0.2, y0 - body_od/2)
    path_d += 'L %g %g ' % (x0 + tl*0.55, y0 - body_od/2)
    path_d += 'L %g %g ' % (x0 + tl*0.6, y0 - body_od/2 + 3)
    path_d += 'L %g %g ' % (x0 + tl*0.65, y0 - lw/2)
    path_d += 'L %g %g ' % (x0 + tl, y0 - lw/2)
    path_d += 'L %g %g ' % (x0 + tl, y0 + lw/2)
    path_d += 'L %g %g ' % (x0 + tl*0.65, y0 + lw/2)
    path_d += 'L %g %g ' % (x0 + tl*0.6, y0 + body_od/2 - 3)
    path_d += 'L %g %g ' % (x0 + tl*0.55, y0 + body_od/2)
    path_d += 'L %g %g ' % (x0 + tl*0.2, y0 + body_od/2)
    path_d += 'L %g %g ' % (x0 + tl*0.15, y0 + body_id/2 + 2)
    path_d += 'L %g %g ' % (x0 + 4, y0 + body_id/2 + 2)
    path_d += 'L %g %g ' % (x0, y0 + body_id/2)
    path_d += 'L %g %g Z' % (x0, y0 - body_id/2)

    svg += '<g>\n'
    svg += '<path class="part-outline" d="%s"/>\n' % path_d

    # 导入口
    svg += '<path class="part-outline" d="M %g %g L %g %g L %g %g L %g %g"/>\n' % (
        x0, y0 - body_id/2, x0 - 6, y0 - body_id/2 + 7, x0 - 6, y0 + body_id/2 - 7, x0, y0 + body_id/2)

    # 接触弹片
    sp_x = x0 + tl * 0.25
    sp_end = x0 + tl * 0.45
    sp_top = y0 - body_id/2 + 5
    sp_bot = y0 + body_id/2 - 5
    seg = (sp_end - sp_x) / 3
    svg += '<path class="part-outline" style="stroke: #c62828; stroke-width: 1.2;" d="M %g %g q %g -3 %g 0 q %g 3 %g 0"/>\n' % (
        sp_x, sp_top, seg, seg*2, seg, seg*2)
    svg += '<path class="part-outline" style="stroke: #c62828; stroke-width: 1.2;" d="M %g %g q %g 3 %g 0 q %g -3 %g 0"/>\n' % (
        sp_x, sp_bot, seg, seg*2, seg, seg*2)

    # 锁孔
    lh_x = x0 + tl * 0.35
    svg += '<rect x="%g" y="%g" width="6" height="3.5" rx="1" fill="none" stroke="#c62828" stroke-width="1"/>\n' % (lh_x - 3, y0 - body_od/2 - 0.5)
    svg += '<rect x="%g" y="%g" width="6" height="3.5" rx="1" fill="none" stroke="#c62828" stroke-width="1"/>\n' % (lh_x - 3, y0 + body_od/2 - 3)

    # 压接区剖面线
    svg += '<rect x="%g" y="%g" width="%g" height="%g" class="hatch"/>\n' % (
        x0 + tl*0.65, y0 - lw/2 + 5, tl*0.3, lw - 10)

    # 绝缘
    ins_x, ins_w, ins_h = x0 + tl * 0.18, tl * 0.5, body_od + 12
    svg += '<rect class="insulation" x="%g" y="%g" width="%g" height="%g" rx="4"/>\n' % (ins_x, y0 - ins_h/2, ins_w, ins_h)

    # 中心线
    svg += '<line class="center-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (x0 - 15, y0, x0 + tl + 15, y0)

    # 尺寸标注
    svg += dim_horizontal(x0, x0 + tl, y0 + body_od/2 + 30, '%.1f' % params["total_length_female"])
    svg += dim_horizontal(x0, x0 + tl*0.55, y0 + body_od/2 + 55, '筒身长 %.1f' % (tl*0.55/scale))

    svg += dim_vertical(y0 - body_od/2, y0 + body_od/2, x0 - 50, '外径φ%.1f' % (body_od/scale))
    svg += dim_vertical(y0 - body_id/2, y0 + body_id/2, x0 - 80, '内径φ%g' % params["insert_width"])

    # 表面粗糙度
    svg += surface_roughness_symbol(sp_x, sp_top - 15, 'Ra0.8')

    # B-B 剖面指示
    svg += '<line class="section-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (
        x0 + tl*0.35, y0 - body_od/2 - 30, x0 + tl*0.35, y0 - body_od/2 - 20)
    svg += '<text x="%g" y="%g" class="view-title" style="font-size:11px;">B-B</text>\n' % (x0 + tl*0.35 + 8, y0 - body_od/2 - 22)

    svg += '</g>\n'

    # ===== 俯视图 =====
    tv_y = y0 + 180
    svg += '<text x="%g" y="%g" class="view-title">俯视图</text>\n' % (x0, tv_y - 15)
    svg += '<g>\n'

    # 料厚方向
    th = params["insert_thickness"] * scale
    svg += '<rect class="part-outline" x="%g" y="%g" width="%g" height="%g" rx="1"/>\n' % (x0, tv_y - th/2, tl, th)

    svg += '<line class="center-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (x0 - 10, tv_y, x0 + tl + 10, tv_y)
    svg += dim_vertical(tv_y - th/2, tv_y + th/2, x0 - 40, 't=%.2f' % params["insert_thickness"])

    svg += '</g>\n'

    # ===== B-B 剖面图 =====
    sec_x, sec_y = x0 + tl + 120, y0 + 20
    svg += '<text x="%g" y="%g" class="view-title">B-B 剖视</text>\n' % (sec_x - 25, sec_y - 30)
    svg += '<g>\n'

    # 筒壁剖面
    tw = th * 1.2  # 筒壁厚度
    sw = body_od
    sh = tw
    svg += '<rect x="%g" y="%g" width="%g" height="%g" class="hatch" stroke="#2e7d32" stroke-width="1.5"/>\n' % (
        sec_x - sw/2, sec_y - sh/2, sw, sh)
    # 内部空心
    svg += '<rect x="%g" y="%g" width="%g" height="%g" fill="white" stroke="none"/>\n' % (
        sec_x - body_id/2 + 1, sec_y - sh/2 + 1, body_id - 2, sh - 2)
    svg += '<rect x="%g" y="%g" width="%g" height="%g" fill="none" stroke="#2e7d32" stroke-width="1"/>\n' % (
        sec_x - body_id/2, sec_y - sh/2, body_id, sh)

    svg += dim_horizontal(sec_x - sw/2, sec_x + sw/2, sec_y + sh/2 + 20, '外径φ%.1f' % (sw/scale))
    svg += dim_vertical(sec_y - sh/2, sec_y + sh/2, sec_x + sw/2 + 20, '%.2f' % (sh/scale))

    svg += '</g>\n'

    # ===== 尺寸参数表 =====
    table_x = 40
    table_y = H - 280
    rows = [
        ["序号", "尺寸名称", "公称尺寸", "上偏差", "下偏差", "公差", "检验工具"],
        ["1", "插口宽度", "%g mm" % params["insert_width"], "+0.06", "-0.02", "0.08", "塞规"],
        ["2", "筒身外径", "%.1f mm" % (body_od/scale), "+0.10", "-0.05", "0.15", "千分尺"],
        ["3", "总长度", "%.1f mm" % params["total_length_female"], "+0.15", "-0.10", "0.25", "游标卡尺"],
        ["4", "料厚", "%.2f mm" % params["insert_thickness"], "+0.02", "-0.02", "0.04", "千分尺"],
        ["5", "锁孔位置", "%.1f mm" % (tl*0.35/scale), "+0.10", "-0.10", "0.20", "投影仪"],
        ["6", "接触片弹力", "15~25 N", "—", "—", "10", "推拉力计"],
        ["7", "接触电阻", "≤5 mΩ", "—", "—", "—", "微欧计"],
        ["8", "插拔寿命", "≥5000次", "—", "—", "—", "插拔试验机"],
    ]
    svg += svg_param_table(table_x, table_y, 500, rows)

    # ===== 技术要求 =====
    tech_x = 570
    tech_y = H - 280
    svg += '<text x="%g" y="%g" class="tech-note-title">技术要求</text>\n' % (tech_x, tech_y)
    tech_notes = [
        "1. 材料: %s" % params["material_female"],
        "2. 表面处理: 镀锡/镀银 厚度3~5μm",
        "3. 接触区粗糙度: Ra≤0.8μm",
        "4. 接触片弹力: 15~25N（250系列）",
        "5. 接触电阻: %s" % params["contact_resistance"],
        "6. 耐压: %s" % params["withstand_voltage"],
        "7. 绝缘电阻: %s" % params["insulation_resistance"],
        "8. 额定电流: %s" % params["rated_current"],
        "9. 工作温度: %s" % params["temperature_range"],
        "10. 阻燃等级: %s" % params["flame_rating"],
    ]
    for i, note in enumerate(tech_notes):
        svg += '<text x="%g" y="%g" class="tech-note">%s</text>\n' % (tech_x, tech_y + 20 + i*18, note)

    # 标题栏
    svg += svg_title_block(
        W - 280 - 20, H - 130, 280, 100,
        drawing_name='%s母端零件图' % series_id,
        drawing_no='TS-%s-F-002' % series_id,
        material=params["material_female"],
        scale='2:1',
    )

    # 图框
    svg += '<rect x="15" y="15" width="%d" height="%d" fill="none" stroke="#333" stroke-width="1"/>\n' % (W-30, H-30)
    svg += '<rect x="15" y="15" width="%d" height="20" fill="#f0f0f0" stroke="#333" stroke-width="0.5"/>\n' % (W-30)
    svg += '<text x="25" y="29" class="table-text" style="font-weight:bold;">端子设计图纸 · 共10套 · 第2张</text>\n'
    svg += '<text x="%d" y="29" text-anchor="end" class="table-text">比例 2:1</text>\n' % (W - 25)

    svg += svg_footer()
    return svg


def generate_assembly_drawing_v2(series_id, params):
    """V2.0 装配图 - 含多视图、接触区放大、插拔参数"""
    W, H = 900, 700
    scale = 16
    iw = params["insert_width"] * scale
    male_len = params["total_length_male"] * scale
    female_len = params["total_length_female"] * scale
    overlap = male_len * 0.35
    female_body_od = iw + 16
    male_left = 280
    female_left = male_left + male_len - overlap
    y0 = 160

    svg = svg_header(W, H)
    svg += svg_styles(series_id, 'blue')
    svg += '<rect width="%d" height="%d" fill="white"/>\n' % (W, H)
    svg += svg_title_bar(W, '%s系列 公母端装配图' % series_id,
                         '插接状态 · %s · 高速精密连接器' % params["subtitle"])

    svg += '<style>\n'
    svg += '.male-out { stroke: #1565c0; stroke-width: 1.5; fill: #bbdefb; fill-opacity: 0.4; }\n'
    svg += '.female-out { stroke: #2e7d32; stroke-width: 1.5; fill: #c8e6c9; fill-opacity: 0.4; }\n'
    svg += '.contact-area { fill: #ffeb3b; fill-opacity: 0.6; stroke: #f9a825; stroke-width: 1.5; }\n'
    svg += '.s-line { stroke: #666; stroke-width: 1; stroke-dasharray: 5,3; fill: none; }\n'
    svg += '.label-t { font-family: "Microsoft YaHei", sans-serif; font-size: 12px; fill: #333; font-weight: bold; }\n'
    svg += '.view-label { font-family: "Microsoft YaHei", sans-serif; font-size: 12px; font-weight: bold; fill: #1565c0; }\n'
    svg += '</style>\n'

    svg += '<g>\n'

    # 公端
    path_m = 'M %g %g ' % (male_left, y0 - iw/2)
    path_m += 'L %g %g ' % (male_left + male_len*0.35, y0 - iw/2)
    path_m += 'L %g %g ' % (male_left + male_len*0.4, y0 - iw/2 - 3)
    path_m += 'L %g %g ' % (male_left + male_len*0.6, y0 - iw/2 + 2)
    path_m += 'L %g %g ' % (male_left + male_len, y0 - iw/2 + 8)
    path_m += 'L %g %g ' % (male_left + male_len, y0 + iw/2 + 8)
    path_m += 'L %g %g ' % (male_left + male_len*0.6, y0 + iw/2 - 2)
    path_m += 'L %g %g ' % (male_left + male_len*0.4, y0 + iw/2 + 3)
    path_m += 'L %g %g ' % (male_left + male_len*0.35, y0 + iw/2)
    path_m += 'L %g %g Z' % (male_left, y0 + iw/2)
    svg += '<path class="male-out" d="%s"/>\n' % path_m

    # 母端
    path_f = 'M %g %g ' % (female_left, y0 - female_body_od/2)
    path_f += 'L %g %g ' % (female_left + female_len*0.6, y0 - female_body_od/2)
    path_f += 'L %g %g ' % (female_left + female_len, y0 - female_body_od/2 + 10)
    path_f += 'L %g %g ' % (female_left + female_len, y0 + female_body_od/2 - 10)
    path_f += 'L %g %g ' % (female_left + female_len*0.6, y0 + female_body_od/2)
    path_f += 'L %g %g Z' % (female_left, y0 + female_body_od/2)
    svg += '<path class="female-out" d="%s"/>\n' % path_f

    # 接触区
    cl, cr = female_left + 8, female_left + female_len * 0.35
    svg += '<rect class="contact-area" x="%g" y="%g" width="%g" height="%g" rx="2"/>\n' % (cl, y0 - iw/2 - 1, cr - cl, iw + 2)

    # 中心线
    svg += '<line class="center-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (male_left - 20, y0, female_left + female_len + 20, y0)

    # 标注
    svg += '<text x="%g" y="%g" text-anchor="middle" class="label-t" style="fill:#1565c0;">公端</text>\n' % (male_left + male_len/2, y0 - iw - 18)
    svg += '<text x="%g" y="%g" text-anchor="middle" class="label-t" style="fill:#2e7d32;">母端</text>\n' % (female_left + female_len/2, y0 - female_body_od/2 - 18)
    svg += '<text x="%g" y="%g" text-anchor="middle" class="label-t" style="fill:#f9a825;font-size:10px;">接触区</text>\n' % ((cl+cr)/2, y0 - iw/2 - 8)

    # 整体尺寸
    total_len = female_left + female_len - male_left
    svg += dim_horizontal(male_left, female_left + female_len, y0 + female_body_od/2 + 40,
                          '插接总长 %.1f mm' % (total_len/scale))
    svg += dim_horizontal(male_left, female_left, y0 + female_body_od/2 + 65,
                          '插接深度 %.1f mm' % (overlap/scale))

    svg += '</g>\n'

    # ===== 接触区放大图 =====
    zoom_x, zoom_y = 120, 350
    svg += '<text x="%g" y="%g" class="view-label">接触区放大 5:1</text>\n' % (zoom_x, zoom_y - 15)
    svg += '<g transform="translate(%g %g) scale(2.5)">\n' % (zoom_x - 30, zoom_y + 20)

    # 放大的接触区
    ziw = 15
    zthick = 2
    z_body_id = ziw + 2
    z_body_od = ziw + 6
    zy = 0

    # 公端插片
    svg += '<rect x="-30" y="%g" width="60" height="%g" fill="#bbdefb" stroke="#1565c0" stroke-width="0.6"/>\n' % (-ziw/2, ziw)
    # 母端筒壁上
    svg += '<rect x="5" y="%g" width="50" height="%g" fill="#c8e6c9" stroke="#2e7d32" stroke-width="0.6"/>\n' % (-z_body_od/2, zthick)
    svg += '<rect x="5" y="%g" width="50" height="%g" fill="#c8e6c9" stroke="#2e7d32" stroke-width="0.6"/>\n' % (z_body_od/2 - zthick, zthick)
    # 弹片
    svg += '<path d="M 10 %g q 5 -2 10 0 q 5 2 10 0" stroke="#c62828" stroke-width="0.6" fill="none"/>\n' % (-z_body_id/2)
    svg += '<path d="M 10 %g q 5 2 10 0 q 5 -2 10 0" stroke="#c62828" stroke-width="0.6" fill="none"/>\n' % (z_body_id/2 - zthick + 1)
    # 接触点
    svg += '<circle cx="20" cy="%g" r="1.5" fill="#f9a825"/>\n' % (-ziw/2 - 0.5)
    svg += '<circle cx="20" cy="%g" r="1.5" fill="#f9a825"/>\n' % (ziw/2 + 0.5)

    svg += '<text x="20" y="-10" text-anchor="middle" style="font-size:5px;fill:#c62828;">双弧弹性接触</text>'

    svg += '</g>\n'

    # ===== 插拔力曲线示意 =====
    curve_x, curve_y = 450, 320
    svg += '<text x="%g" y="%g" class="view-label">插拔力特性曲线</text>\n' % (curve_x, curve_y - 15)
    cw, ch = 280, 140
    svg += '<rect x="%g" y="%g" width="%g" height="%g" fill="#fafafa" stroke="#ddd" stroke-width="0.8"/>\n' % (curve_x, curve_y, cw, ch)
    # 坐标轴
    svg += '<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="#999" stroke-width="0.8"/>\n' % (curve_x + 20, curve_y + ch - 15, curve_x + cw - 10, curve_y + ch - 15)
    svg += '<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="#999" stroke-width="0.8"/>\n' % (curve_x + 20, curve_y + 10, curve_x + 20, curve_y + ch - 15)
    # 曲线（插入力先升后降，拔出力峰值）
    curve_d = 'M %g %g ' % (curve_x + 20, curve_y + ch - 15)
    pts = [(30, 100), (50, 70), (70, 40), (90, 30), (110, 35), (130, 50), (150, 60), (170, 55), (190, 45), (210, 50), (230, 70), (250, 90)]
    for px, py in pts:
        curve_d += 'L %g %g ' % (curve_x + 20 + px, curve_y + py)
    svg += '<path d="%s" stroke="#1565c0" stroke-width="1.2" fill="none"/>\n' % curve_d
    # 标注
    svg += '<text x="%g" y="%g" style="font-size:9px;fill:#666;">位移</text>\n' % (curve_x + cw - 25, curve_y + ch - 2)
    svg += '<text x="%g" y="%g" style="font-size:9px;fill:#666;" transform="rotate(-90 %g %g)">力</text>\n' % (curve_x + 8, curve_y + 40, curve_x + 8, curve_y + 40)
    svg += '<text x="%g" y="%g" style="font-size:9px;fill:#c62828;">最大插入力</text>\n' % (curve_x + 45, curve_y + 35)
    svg += '<text x="%g" y="%g" style="font-size:9px;fill:#2e7d32;">保持力</text>\n' % (curve_x + 130, curve_y + 50)

    # ===== 装配参数表 =====
    table_x = 40
    table_y = H - 200
    rows = [
        ["项目", "参数值", "项目", "参数值", "项目", "参数值"],
        ["系列型号", series_id, "插片宽度", "%g mm" % params["insert_width"], "额定电流", params["rated_current"]],
        ["公端材质", params["material_male"], "母端材质", params["material_female"], "线径范围", params["wire_range"]],
        ["公端长度", "%.1f mm" % params["total_length_male"], "母端长度", "%.1f mm" % params["total_length_female"], "插接深度", "%.1f mm" % (overlap/scale)],
        ["接触方式", "双弧弹性面接触", "锁扣方式", "凸台-锁孔防脱", "插拔力", params["插拔力"]],
        ["额定电压", params["voltage"], "接触电阻", params["contact_resistance"], "绝缘电阻", params["insulation_resistance"]],
        ["耐压", params["withstand_voltage"], "工作温度", params["temperature_range"], "插拔寿命", params["mating_cycles"]],
    ]
    svg += svg_param_table(table_x, table_y, W - 80, rows)

    # 标题栏
    svg += svg_title_block(
        W - 280 - 20, H - 95, 280, 80,
        drawing_name='%s公母端装配图' % series_id,
        drawing_no='TS-%s-A-003' % series_id,
        material=params["material_male"] + '/' + params["material_female"],
        scale='2:1',
    )

    # 图框
    svg += '<rect x="15" y="15" width="%d" height="%d" fill="none" stroke="#333" stroke-width="1"/>\n' % (W-30, H-30)
    svg += '<rect x="15" y="15" width="%d" height="20" fill="#f0f0f0" stroke="#333" stroke-width="0.5"/>\n' % (W-30)
    svg += '<text x="25" y="29" class="table-text" style="font-weight:bold;">端子设计图纸 · 共10套 · 第3张</text>\n'
    svg += '<text x="%d" y="29" text-anchor="end" class="table-text">比例 2:1</text>\n' % (W - 25)

    svg += svg_footer()
    return svg


def generate_all_drawings_v2(output_dir):
    """生成 V2.0 全套图纸"""
    os.makedirs(output_dir, exist_ok=True)
    all_drawings = []

    for series_id, params in TERMINAL_SERIES.items():
        series_dir = os.path.join(output_dir, series_id)
        os.makedirs(series_dir, exist_ok=True)
        print('\n[%s系列]' % series_id)

        items = [
            ('公端零件图', generate_male_part_drawing_v2, '零件图', params['material_male'] + '，多视图+剖面+公差'),
            ('母端零件图', generate_female_part_drawing_v2, '零件图', params['material_female'] + '，多视图+剖面+公差'),
            ('公母端装配图', generate_assembly_drawing_v2, '装配图', '插接状态+接触区放大+插拔曲线'),
        ]

        for name_suffix, gen_func, dtype, desc in items:
            fname = '%s-%s.svg' % (series_id, name_suffix)
            fpath = os.path.join(series_dir, fname)
            svg = gen_func(series_id, params)
            with open(fpath, 'w', encoding='utf-8') as f:
                f.write(svg)
            all_drawings.append({
                "series": series_id,
                "name": "%s系列%s" % (series_id, name_suffix),
                "type": dtype,
                "description": "%s，%s" % (params["subtitle"], desc),
                "filename": fname,
                "category": "%s系列端子" % series_id,
                "path": fpath,
            })
            print('  生成: ' + fname)

    manifest_path = os.path.join(output_dir, "drawings_manifest.json")
    with open(manifest_path, 'w', encoding='utf-8') as f:
        json.dump(all_drawings, f, ensure_ascii=False, indent=2)

    print('\n总计生成 %d 张增强版端子图纸' % len(all_drawings))
    return all_drawings


if __name__ == "__main__":
    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "端子设计CAD图纸_V2")
    print("=" * 60)
    print("端子设计CAD图纸生成器 V2.0 - 增强版")
    print("=" * 60)
    print("输出目录: " + output_dir)
    generate_all_drawings_v2(output_dir)
    print("\n" + "=" * 60)
    print("生成完成！")
    print("=" * 60)
