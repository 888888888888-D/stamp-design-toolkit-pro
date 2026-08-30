#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
端子设计CAD图纸生成器
为每个系列生成完整的一整套设计图纸
"""

import json
import os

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
    },
}

AUX_TERMINALS = {
    "OT_M4": {"name": "OT环形端子M4", "type": "ot_ring", "bolt_diameter": 4.3,
              "wire_range": "0.5~4.0", "rated_current": "—",
              "material": "黄铜镀锡", "insulation": "黄绿双色PVC"},
    "U_M4": {"name": "U型叉形端子M4", "type": "u_fork", "bolt_diameter": 4.3,
             "wire_range": "0.5~4.0", "rated_current": "—",
             "material": "黄铜镀锡", "insulation": "PVC绝缘"},
    "tube": {"name": "管型预绝缘端子", "type": "tube",
             "wire_range": "0.5~4.0", "rated_current": "—",
             "material": "紫铜镀锡", "insulation": "PVC绝缘护套"},
}


def svg_header(W, H):
    return '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d">\n' % (W, H)


def svg_footer():
    return '</svg>\n'


def svg_defs_styles(series_id):
    s = '<defs>\n'
    s += '<style>\n'
    s += '.title { font-family: "Microsoft YaHei", sans-serif; font-size: 20px; font-weight: bold; fill: #1a1a1a; }\n'
    s += '.subtitle { font-family: "Microsoft YaHei", sans-serif; font-size: 14px; fill: #666; }\n'
    s += '.dim-text { font-family: Consolas, monospace; font-size: 11px; fill: #d32f2f; }\n'
    s += '.dim-line { stroke: #d32f2f; stroke-width: 1; fill: none; }\n'
    s += '.part-outline { stroke: #1565c0; stroke-width: 2; fill: none; }\n'
    s += '.section-line { stroke: #1565c0; stroke-width: 1; stroke-dasharray: 4,3; fill: none; }\n'
    s += '.insulation { fill: #f44336; fill-opacity: 0.3; stroke: #c62828; stroke-width: 1.5; stroke-dasharray: 6,3; }\n'
    s += '.table-border { stroke: #999; stroke-width: 1; fill: none; }\n'
    s += '.table-header { fill: #f5f5f5; }\n'
    s += '.table-text { font-family: "Microsoft YaHei", sans-serif; font-size: 11px; fill: #333; }\n'
    s += '</style>\n'
    s += '<pattern id="hatch-%s" patternUnits="userSpaceOnUse" width="6" height="6" patternTransform="rotate(45)">\n' % series_id
    s += '<line x1="0" y1="0" x2="0" y2="6" stroke="#90caf9" stroke-width="2"/>\n'
    s += '</pattern>\n'
    s += '</defs>\n'
    return s


def svg_title(W, title, subtitle):
    s = '<rect width="%d" height="500" fill="white"/>\n' % W
    s += '<text x="%d" y="30" text-anchor="middle" class="title">%s</text>\n' % (W/2, title)
    s += '<text x="%d" y="50" text-anchor="middle" class="subtitle">%s</text>\n' % (W/2, subtitle)
    return s


def svg_param_table(table_x, table_y, table_w, rows):
    s = ''
    row_h = 22
    col_n = len(rows[0])
    col_w = table_w / col_n
    for i, row in enumerate(rows):
        y = table_y + i * row_h
        for j, cell in enumerate(row):
            x = table_x + j * col_w
            cls = 'table-header' if i == 0 else ''
            s += '<rect x="%g" y="%g" width="%g" height="%g" class="table-border %s"/>\n' % (x, y, col_w, row_h, cls)
            bold = 'style="font-weight:bold;"' if i == 0 else ''
            s += '<text x="%g" y="%g" text-anchor="middle" class="table-text" %s>%s</text>\n' % (x + col_w/2, y + 15, bold, cell)
    return s


def svg_frame(W, H, title_text):
    s = '<rect x="20" y="15" width="%d" height="%d" fill="none" stroke="#333" stroke-width="1.5"/>\n' % (W-40, H-30)
    s += '<rect x="20" y="15" width="%d" height="25" fill="#f0f0f0" stroke="#333" stroke-width="1"/>\n' % (W-40)
    s += '<text x="40" y="32" class="table-text" style="font-weight:bold;">图纸名称：%s</text>\n' % title_text
    s += '<text x="%d" y="32" text-anchor="end" class="table-text">比例：1:1</text>\n' % (W-40)
    s += '<text x="%d" y="%d" text-anchor="middle" class="table-text">版本：V1.0 · 设计：端子设计部</text>\n' % (W/2, H-8)
    return s


def generate_male_part_drawing(series_id, params):
    W, H = 800, 500
    scale = 20
    cx, cy = W // 2, H // 2 - 30
    iw = params["insert_width"] * scale
    it = params["insert_thickness"] * scale
    tl = params["total_length_male"] * scale
    lw = iw * 1.5
    x0, y0 = cx - tl / 2, cy

    svg = svg_header(W, H)
    svg += svg_defs_styles(series_id)
    svg += svg_title(W, '%s系列 公端零件图' % series_id, '%s · %s' % (params["subtitle"], params["material_male"]))

    # 公端外形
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

    svg += '<g>\n'
    svg += '<path class="part-outline" d="%s"/>\n' % path_d

    # 插片倒角
    svg += '<path class="part-outline" d="M %g %g L %g %g L %g %g L %g %g"/>\n' % (
        x0, y0 - iw/2, x0 - 4, y0 - iw/2 + 4, x0 - 4, y0 + iw/2 - 4, x0, y0 + iw/2)

    # 锁扣凸台
    lb = params["lock_bump_height"] * scale
    svg += '<path class="part-outline" d="M %g %g q 1.5 -%g 3 0"/>\n' % (x0 + tl*0.25, y0 - iw/2, lb)
    svg += '<path class="part-outline" d="M %g %g q 1.5 %g 3 0"/>\n' % (x0 + tl*0.25, y0 + iw/2, lb)

    # 定位肩
    if params.get("shoulder_width"):
        sw = params["shoulder_width"] * scale
        sd = params["shoulder_distance"] * scale
        sx = x0 + sd
        svg += '<line class="part-outline" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (sx, y0 - sw/2, sx, y0 - iw/2)
        svg += '<line class="part-outline" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (sx, y0 + sw/2, sx, y0 + iw/2)

    # 压接区域剖面线
    svg += '<rect x="%g" y="%g" width="%g" height="%g" fill="url(#hatch-%s)"/>\n' % (
        x0 + tl*0.65, y0 - lw/2 + 3, tl*0.3, lw - 6, series_id)

    # 绝缘护套
    ins_x, ins_w, ins_h = x0 + tl * 0.62, tl * 0.4, iw + 20
    svg += '<rect class="insulation" x="%g" y="%g" width="%g" height="%g" rx="3"/>\n' % (ins_x, y0 - ins_h/2, ins_w, ins_h)

    # 中心线
    svg += '<line class="section-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (x0 - 10, y0, x0 + tl + 10, y0)

    # 尺寸标注：总长度
    dim_y1 = y0 + iw + 40
    svg += '<line class="dim-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (x0, dim_y1, x0 + tl, dim_y1)
    svg += '<text x="%g" y="%g" text-anchor="middle" class="dim-text">总长 %.1f</text>\n' % (x0 + tl/2, dim_y1 + 14, params["total_length_male"])

    # 插片宽度
    dim_x1 = x0 - 80
    svg += '<line class="dim-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (dim_x1, y0 - iw/2, dim_x1, y0 + iw/2)
    svg += '<text x="%g" y="%g" text-anchor="end" class="dim-text">%g</text>\n' % (dim_x1 - 6, y0 + 3, params["insert_width"])
    svg += '<text x="%g" y="%g" text-anchor="end" class="dim-text">插片宽</text>\n' % (dim_x1 - 6, y0 + 16)

    svg += '</g>\n'

    # 参数表
    rows = [
        ["项目", "参数值", "项目", "参数值"],
        ["产品型号", "%s公端" % series_id, "插片宽度", "%g mm" % params["insert_width"]],
        ["总长度", "%.1f mm" % params["total_length_male"], "料厚", "%.2f mm" % params["insert_thickness"]],
        ["材质", params["material_male"], "绝缘", params["insulation_male"]],
        ["线径范围", params["wire_range"], "额定电流", params["rated_current"]],
        ["表面处理", "镀锡/镀银", "锁扣高度", "%g mm" % params["lock_bump_height"]],
    ]
    svg += svg_param_table(50, H - 130, W - 100, rows)
    svg += svg_frame(W, H, '%s系列公端零件图' % series_id)
    svg += svg_footer()
    return svg


def generate_female_part_drawing(series_id, params):
    W, H = 800, 500
    scale = 20
    cx, cy = W // 2, H // 2 - 30
    iw = params["insert_width"] * scale
    tl = params["total_length_female"] * scale
    body_od = iw + 16
    body_id = iw + 2
    lw = body_od * 1.2
    x0, y0 = cx - tl / 2, cy

    svg = svg_header(W, H)
    svg += svg_defs_styles(series_id)
    # 母端用绿色
    svg = svg.replace('#1565c0', '#2e7d32').replace('#90caf9', '#a5d6a7').replace('#e3f2fd', '#e8f5e9')
    svg += svg_title(W, '%s系列 母端零件图' % series_id, '%s · %s' % (params["subtitle"], params["material_female"]))

    # 母端主体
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

    # 插口导入口
    svg += '<path class="part-outline" d="M %g %g L %g %g L %g %g L %g %g"/>\n' % (
        x0, y0 - body_id/2, x0 - 5, y0 - body_id/2 + 6, x0 - 5, y0 + body_id/2 - 6, x0, y0 + body_id/2)

    # 接触弹片
    sp_x = x0 + tl * 0.25
    sp_end = x0 + tl * 0.45
    sp_top = y0 - body_id/2 + 4
    sp_bot = y0 + body_id/2 - 4
    seg = (sp_end - sp_x) / 3
    svg += '<path class="part-outline" style="stroke: #c62828; stroke-width: 1.5;" d="M %g %g q %g -3 %g 0 q %g 3 %g 0"/>\n' % (
        sp_x, sp_top, seg, seg*2, seg, seg*2)
    svg += '<path class="part-outline" style="stroke: #c62828; stroke-width: 1.5;" d="M %g %g q %g 3 %g 0 q %g -3 %g 0"/>\n' % (
        sp_x, sp_bot, seg, seg*2, seg, seg*2)

    # 锁孔
    lh_x = x0 + tl * 0.35
    svg += '<rect x="%g" y="%g" width="6" height="4" rx="1" fill="none" stroke="#c62828" stroke-width="1"/>\n' % (lh_x - 3, y0 - body_od/2 - 0.5)
    svg += '<rect x="%g" y="%g" width="6" height="4" rx="1" fill="none" stroke="#c62828" stroke-width="1"/>\n' % (lh_x - 3, y0 + body_od/2 - 3.5)

    # 压接区
    svg += '<rect x="%g" y="%g" width="%g" height="%g" fill="url(#hatch-%s)"/>\n' % (
        x0 + tl*0.65, y0 - lw/2 + 5, tl*0.3, lw - 10, series_id)

    # 绝缘
    ins_x, ins_w, ins_h = x0 + tl * 0.18, tl * 0.5, body_od + 10
    svg += '<rect class="insulation" x="%g" y="%g" width="%g" height="%g" rx="4"/>\n' % (ins_x, y0 - ins_h/2, ins_w, ins_h)

    # 中心线
    svg += '<line class="section-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (x0 - 10, y0, x0 + tl + 10, y0)

    # 尺寸标注
    dim_y1 = y0 + body_od/2 + 40
    svg += '<line class="dim-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (x0, dim_y1, x0 + tl, dim_y1)
    svg += '<text x="%g" y="%g" text-anchor="middle" class="dim-text">总长 %.1f</text>\n' % (x0 + tl/2, dim_y1 + 14, params["total_length_female"])

    dim_x1 = x0 - 90
    svg += '<line class="dim-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (dim_x1, y0 - body_od/2, dim_x1, y0 + body_od/2)
    svg += '<text x="%g" y="%g" text-anchor="end" class="dim-text">外径 φ%.1f</text>\n' % (dim_x1 - 6, y0, body_od/scale)

    svg += '</g>\n'

    rows = [
        ["项目", "参数值", "项目", "参数值"],
        ["产品型号", "%s母端" % series_id, "插口内径", "%g mm" % params["insert_width"]],
        ["总长度", "%.1f mm" % params["total_length_female"], "筒身外径", "%.1f mm" % (body_od/scale)],
        ["材质", params["material_female"], "绝缘", params["insulation_female"]],
        ["线径范围", params["wire_range"], "额定电流", params["rated_current"]],
        ["接触方式", "双弧形弹性片", "锁扣方式", "锁孔防脱"],
    ]
    svg += svg_param_table(50, H - 130, W - 100, rows)
    svg += svg_frame(W, H, '%s系列母端零件图' % series_id)
    svg += svg_footer()
    return svg


def generate_assembly_drawing(series_id, params):
    W, H = 900, 550
    scale = 18
    cx, cy = W // 2, H // 2 - 50
    iw = params["insert_width"] * scale
    male_len = params["total_length_male"] * scale
    female_len = params["total_length_female"] * scale
    overlap = male_len * 0.35
    female_body_od = iw + 14
    male_left = cx - male_len - female_len/2 + overlap
    female_left = cx - female_len/2
    y0 = cy

    svg = svg_header(W, H)
    svg += svg_defs_styles(series_id)
    svg += svg_title(W, '%s系列 公母端装配图' % series_id, '插接状态示意图 · %s' % params["subtitle"])

    svg += '<style>\n'
    svg += '.male-out { stroke: #1565c0; stroke-width: 2; fill: #bbdefb; fill-opacity: 0.4; }\n'
    svg += '.female-out { stroke: #2e7d32; stroke-width: 2; fill: #c8e6c9; fill-opacity: 0.4; }\n'
    svg += '.contact-area { fill: #ffeb3b; fill-opacity: 0.5; stroke: #f9a825; stroke-width: 1.5; }\n'
    svg += '.s-line { stroke: #666; stroke-width: 1; stroke-dasharray: 5,3; fill: none; }\n'
    svg += '.label-t { font-family: "Microsoft YaHei", sans-serif; font-size: 12px; fill: #333; font-weight: bold; }\n'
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
    cl, cr = female_left + 5, female_left + female_len * 0.35
    svg += '<rect class="contact-area" x="%g" y="%g" width="%g" height="%g" rx="2"/>\n' % (cl, y0 - iw/2 - 1, cr - cl, iw + 2)

    # 中心线
    svg += '<line class="s-line" x1="%g" y1="%g" x2="%g" y2="%g"/>\n' % (male_left - 20, y0, female_left + female_len + 20, y0)

    # 标注
    svg += '<text x="%g" y="%g" text-anchor="middle" class="label-t" style="fill:#1565c0;">公端</text>\n' % (male_left + male_len/2, y0 - iw - 18)
    svg += '<text x="%g" y="%g" text-anchor="middle" class="label-t" style="fill:#2e7d32;">母端</text>\n' % (female_left + female_len/2, y0 - female_body_od/2 - 18)

    svg += '</g>\n'

    rows = [
        ["项目", "参数值", "项目", "参数值", "项目", "参数值"],
        ["系列", series_id, "插片宽度", "%g mm" % params["insert_width"], "额定电流", params["rated_current"]],
        ["公端材质", params["material_male"], "母端材质", params["material_female"], "线径范围", params["wire_range"]],
        ["公端长度", "%.1f mm" % params["total_length_male"], "母端长度", "%.1f mm" % params["total_length_female"], "插接深度", "%.1f mm" % (overlap/scale/10)],
        ["接触方式", "双弧弹性面接触", "锁扣方式", "凸台-锁孔", "插拔力", "≤30N"],
    ]
    svg += svg_param_table(50, H - 140, W - 100, rows)
    svg += svg_frame(W, H, '%s系列公母端装配图' % series_id)
    svg += svg_footer()
    return svg


def generate_strip_layout_drawing(series_id, params):
    W, H = 900, 600
    scale = 12
    strip_w = params["strip_width"] * scale
    step_d = params["step_distance"] * scale
    stations = params["stations"]
    margin_top = 100
    total_steps = stations + 1
    total_w = total_steps * step_d
    cx = W // 2
    start_x = cx - total_w / 2

    svg = svg_header(W, H)
    svg += svg_defs_styles(series_id)
    svg = svg.replace('#1565c0', '#e65100').replace('#90caf9', '#ffcc80').replace('#e3f2fd', '#fff3e0')
    svg += svg_title(W, '%s系列 连续模料带排样图' % series_id,
                     '高速冲压 · %d工位 · 步距%gmm · 料带宽%gmm' % (stations, params["step_distance"], params["strip_width"]))

    svg += '<style>\n'
    svg += '.strip-bg { fill: #fff3e0; stroke: #e65100; stroke-width: 2; }\n'
    svg += '.punch-area { fill: #ffcdd2; fill-opacity: 0.5; stroke: #c62828; stroke-width: 1.5; }\n'
    svg += '.pilot { fill: #1565c0; stroke: #0d47a1; stroke-width: 1; }\n'
    svg += '.st-label { font-family: "Microsoft YaHei", sans-serif; font-size: 11px; fill: #c62828; font-weight: bold; }\n'
    svg += '.st-sub { font-size: 10px; fill: #666; }\n'
    svg += '</style>\n'

    svg += '<g transform="translate(%g, %g)">\n' % (start_x, margin_top)

    # 料带背景
    svg += '<rect class="strip-bg" x="0" y="0" width="%g" height="%g"/>\n' % (total_w, strip_w)

    # 中心线
    svg += '<line class="section-line" x1="-20" y1="%g" x2="%g" y2="%g"/>\n' % (strip_w/2, total_w + 20, strip_w/2)

    # 导正孔
    ph_dia = 2 * scale
    ph_edge = 2.5 * scale
    for i in range(total_steps):
        mx = (i + 0.5) * step_d
        svg += '<circle class="pilot" cx="%g" cy="%g" r="%g"/>\n' % (mx, ph_edge, ph_dia/2)
        svg += '<circle class="pilot" cx="%g" cy="%g" r="%g"/>\n' % (mx, strip_w - ph_edge, ph_dia/2)

    # 各工位
    station_names = ["冲导正孔", "切边开粗", "精切外形+锁扣", "压接翼预弯", "整形", "切断落料"]
    insert_w = params["insert_width"] * scale
    for i in range(stations):
        mx = (i + 0.5) * step_d
        yc = strip_w / 2

        # 分隔线
        svg += '<line x1="%g" y1="0" x2="%g" y2="%g" stroke="#e65100" stroke-width="1" stroke-dasharray="3,2"/>\n' % ((i+1)*step_d, (i+1)*step_d, strip_w)

        # 工位标签
        svg += '<text x="%g" y="-10" text-anchor="middle" class="st-label">工位%d</text>\n' % (mx, i+1)
        svg += '<text x="%g" y="-23" text-anchor="middle" class="st-sub">%s</text>\n' % (mx, station_names[i])

        # 工件示意
        if i == 1:
            bw, bh = insert_w * 1.2, strip_w * 0.5
            svg += '<rect class="punch-area" x="%g" y="%g" width="%g" height="%g" rx="2"/>\n' % (mx - bw/2, yc - bh/2, bw, bh)
        elif i == 2:
            bw, bh = insert_w, strip_w * 0.42
            svg += '<rect class="punch-area" x="%g" y="%g" width="%g" height="%g" rx="1"/>\n' % (mx - bw/2, yc - bh/2, bw, bh)
            svg += '<rect class="punch-area" x="%g" y="%g" width="6" height="3" rx="1"/>\n' % (mx - 3, yc - bh/2 - 2)
            svg += '<rect class="punch-area" x="%g" y="%g" width="6" height="3" rx="1"/>\n' % (mx - 3, yc + bh/2 - 1)
        elif i == 3:
            bw, bh = insert_w * 1.4, strip_w * 0.45
            d = 'M %g %g L %g %g L %g %g L %g %g L %g %g L %g %g L %g %g L %g %g Z' % (
                mx - insert_w/2, yc - bh/2,
                mx - bw/2, yc - bh/2 + 4,
                mx - bw/2, yc + bh/2 - 4,
                mx - insert_w/2, yc + bh/2,
                mx + insert_w/2, yc + bh/2,
                mx + bw/2, yc + bh/2 - 4,
                mx + bw/2, yc - bh/2 + 4,
                mx + insert_w/2, yc - bh/2,
            )
            svg += '<path class="punch-area" d="%s"/>\n' % d
        elif i == 4:
            bw, bh = insert_w * 1.3, strip_w * 0.4
            d = 'M %g %g q %g -%g %g 0 q %g %g %g 0 L %g %g q -%g %g -%g 0 q -%g -%g -%g 0 Z' % (
                mx - bw/2, yc - bh/2,
                bw/4, bh/3, bw/2,
                bw/4, bh/3, bw/2,
                mx + bw/2, yc + bh/2,
                bw/4, bh/3, bw/2,
                bw/4, bh/3, bw/2,
            )
            svg += '<path class="punch-area" d="%s"/>\n' % d
        elif i == 5:
            bw, bh = insert_w * 1.3, strip_w * 0.38
            svg += '<rect class="punch-area" x="%g" y="%g" width="%g" height="%g" rx="2"/>\n' % (mx - bw/2, yc - bh/2, bw, bh)
            svg += '<text x="%g" y="%g" text-anchor="middle" style="font-size:10px;fill:#2e7d32;font-weight:bold;">↓ 成品落料</text>\n' % (mx, strip_w + 18)

    # 尺寸
    dim_y = strip_w + 40
    svg += '<line class="dim-line" x1="0" y1="%g" x2="%g" y2="%g"/>\n' % (dim_y, step_d, dim_y)
    svg += '<text x="%g" y="%g" text-anchor="middle" class="dim-text">步距 %g</text>\n' % (step_d/2, dim_y + 14, params["step_distance"])

    total_sw = stations * step_d
    dim_y2 = strip_w + 65
    svg += '<line class="dim-line" x1="0" y1="%g" x2="%g" y2="%g"/>\n' % (dim_y2, total_sw, dim_y2)
    svg += '<text x="%g" y="%g" text-anchor="middle" class="dim-text">总工步 %d×%g = %.1f mm</text>\n' % (
        total_sw/2, dim_y2 + 14, stations, params["step_distance"], stations * params["step_distance"])

    svg += '</g>\n'

    rows = [
        ["项目", "参数值", "项目", "参数值", "项目", "参数值"],
        ["系列", series_id, "料带宽度", "%g mm" % params["strip_width"], "步距", "%g mm" % params["step_distance"]],
        ["工位数", "%d 工位" % stations, "料厚", "%.2f mm" % params["insert_thickness"], "材质", params["material_male"]],
        ["导正孔", "φ2.0mm", "导正方式", "双边导正", "冲次速度", "200~400 SPM"],
        ["连接筋", "0.2~0.3mm", "切断方式", "最后工位切断", "排样方式", "单列直排"],
    ]
    svg += svg_param_table(50, H - 160, W - 100, rows)
    svg += svg_frame(W, H, '%s系列料带排样图' % series_id)
    svg += svg_footer()
    return svg


def generate_inspection_drawing(series_id, params):
    W, H = 900, 620

    svg = svg_header(W, H)
    svg += svg_title(W, '%s系列 关键尺寸检验图' % series_id, '质量控制 · 全尺寸检验规范 · AQL 0.65')

    svg += '<style>\n'
    svg += '.section-title { font-family: "Microsoft YaHei", sans-serif; font-size: 14px; font-weight: bold; fill: #1565c0; }\n'
    svg += '.table-border { stroke: #999; stroke-width: 1; fill: none; }\n'
    svg += '.table-header { fill: #e3f2fd; }\n'
    svg += '.table-text { font-family: "Microsoft YaHei", sans-serif; font-size: 11px; fill: #333; }\n'
    svg += '.critical { fill: #c62828; font-weight: bold; }\n'
    svg += '.important { fill: #e65100; }\n'
    svg += '.note-title { font-family: "Microsoft YaHei", sans-serif; font-size: 12px; font-weight: bold; fill: #333; }\n'
    svg += '.note-text { font-family: "Microsoft YaHei", sans-serif; font-size: 11px; fill: #555; }\n'
    svg += '</style>\n'

    # 公端检验表
    svg += '<text x="50" y="80" class="section-title">▎公端尺寸检验</text>\n'

    male_dims = [
        ["序号", "检验项目", "公称尺寸", "上偏差", "下偏差", "公差", "检验工具", "重要度", "判定"],
        ["1", "插片宽度", "%g mm" % params["insert_width"], "+0.05", "-0.03", "0.08", "千分尺", "★关键", "□Pass □Fail"],
        ["2", "插片厚度", "%.2f mm" % params["insert_thickness"], "+0.02", "-0.02", "0.04", "千分尺", "★关键", "□Pass □Fail"],
        ["3", "总长度", "%.1f mm" % params["total_length_male"], "+0.15", "-0.10", "0.25", "游标卡尺", "●重要", "□Pass □Fail"],
        ["4", "锁扣凸台高度", "%g mm" % params["lock_bump_height"], "+0.05", "-0.03", "0.08", "投影仪", "★关键", "□Pass □Fail"],
        ["5", "锁扣位置", "%.1f mm" % (params["total_length_male"]*0.25), "+0.10", "-0.10", "0.20", "投影仪", "●重要", "□Pass □Fail"],
    ]
    if params.get("shoulder_width"):
        male_dims.extend([
            ["6", "定位肩宽度", "%g mm" % params["shoulder_width"], "+0.05", "-0.05", "0.10", "千分尺", "●重要", "□Pass □Fail"],
            ["7", "定位肩距离", "%g mm" % params["shoulder_distance"], "+0.10", "-0.10", "0.20", "游标卡尺", "●重要", "□Pass □Fail"],
            ["8", "插片头部倒角", "C0.5", "+0.2", "-0.2", "0.4", "投影仪", "○一般", "□Pass □Fail"],
            ["9", "表面粗糙度", "Ra 1.6", "—", "—", "—", "粗糙度仪", "●重要", "□Pass □Fail"],
        ])
    else:
        male_dims.extend([
            ["6", "插片头部倒角", "C0.3", "+0.15", "-0.15", "0.30", "投影仪", "○一般", "□Pass □Fail"],
            ["7", "表面粗糙度", "Ra 1.6", "—", "—", "—", "粗糙度仪", "●重要", "□Pass □Fail"],
        ])

    row_h = 24
    col_ws = [40, 100, 90, 60, 60, 60, 70, 60, 100]
    x_pos = [0]
    for w in col_ws[:-1]:
        x_pos.append(x_pos[-1] + w)

    svg += '<g transform="translate(40, 90)">\n'
    for i, row in enumerate(male_dims):
        y = i * row_h
        for j, cell in enumerate(row):
            x = x_pos[j]
            w = col_ws[j]
            cls = 'table-header' if i == 0 else ''
            svg += '<rect x="%g" y="%g" width="%g" height="%g" class="table-border %s"/>\n' % (x, y, w, row_h, cls)
            bold = 'style="font-weight:bold;"' if i == 0 else ''
            color_cls = ''
            if i > 0 and j == 7:
                if '关键' in cell:
                    color_cls = 'critical'
                elif '重要' in cell:
                    color_cls = 'important'
            svg += '<text x="%g" y="%g" text-anchor="middle" class="table-text %s" %s>%s</text>\n' % (x + w/2, y + 16, color_cls, bold, cell)
    svg += '</g>\n'

    # 母端检验表
    svg += '<text x="50" y="380" class="section-title">▎母端尺寸检验</text>\n'

    female_dims = [
        ["序号", "检验项目", "公称尺寸", "上偏差", "下偏差", "公差", "检验工具", "重要度", "判定"],
        ["1", "插口宽度", "%g mm" % params["insert_width"], "+0.06", "-0.02", "0.08", "塞规", "★关键", "□Pass □Fail"],
        ["2", "筒身外径", "%.1f mm" % (params["insert_width"] + 0.8), "+0.10", "-0.05", "0.15", "千分尺", "●重要", "□Pass □Fail"],
        ["3", "总长度", "%.1f mm" % params["total_length_female"], "+0.15", "-0.10", "0.25", "游标卡尺", "●重要", "□Pass □Fail"],
        ["4", "接触片弹力", "15~25 N", "—", "—", "10", "推拉力计", "★关键", "□Pass □Fail"],
        ["5", "接触电阻", "≤5 mΩ", "—", "—", "—", "微欧计", "★关键", "□Pass □Fail"],
        ["6", "耐压测试", "AC 2kV/min", "—", "—", "—", "耐压测试仪", "★关键", "□Pass □Fail"],
        ["7", "插拔寿命", "≥5000次", "—", "—", "—", "插拔试验机", "●重要", "□Pass □Fail"],
        ["8", "外观", "无毛刺裂纹", "—", "—", "—", "目视/放大镜", "●重要", "□Pass □Fail"],
    ]

    svg += '<g transform="translate(40, 390)">\n'
    for i, row in enumerate(female_dims):
        y = i * row_h
        for j, cell in enumerate(row):
            x = x_pos[j]
            w = col_ws[j]
            cls = 'table-header' if i == 0 else ''
            svg += '<rect x="%g" y="%g" width="%g" height="%g" class="table-border %s"/>\n' % (x, y, w, row_h, cls)
            bold = 'style="font-weight:bold;"' if i == 0 else ''
            color_cls = ''
            if i > 0 and j == 7:
                if '关键' in cell:
                    color_cls = 'critical'
                elif '重要' in cell:
                    color_cls = 'important'
            svg += '<text x="%g" y="%g" text-anchor="middle" class="table-text %s" %s>%s</text>\n' % (x + w/2, y + 16, color_cls, bold, cell)
    svg += '</g>\n'

    svg += '<g transform="translate(40, %d)">\n' % (H - 90)
    svg += '<text x="0" y="0" class="note-title">检验说明：</text>\n'
    svg += '<text x="0" y="18" class="note-text">1. ★关键尺寸100%%全检，●重要尺寸抽检AQL 0.65，○一般尺寸抽检AQL 1.0</text>\n'
    svg += '<text x="0" y="34" class="note-text">2. 测量环境：温度20±5℃，相对湿度45%%~75%%</text>\n'
    svg += '</g>\n'

    svg += svg_frame(W, H, '%s系列关键尺寸检验图' % series_id)
    svg += svg_footer()
    return svg


def generate_aux_drawing(aux_id, params):
    W, H = 700, 500
    t = params["type"]
    name = params["name"]

    svg = svg_header(W, H)
    svg += svg_defs_styles('aux_' + aux_id)
    svg += svg_title(W, '%s 零件图' % name, '辅助类端子 · %s · %s' % (params["material"], params["insulation"]))

    cx, cy = W // 2, H // 2 - 30
    svg += '<g>\n'

    if t == "ot_ring":
        ring_od = 80
        ring_id = params["bolt_diameter"] * 8
        barrel_od = 50
        barrel_len = 120
        x0 = cx - barrel_len/2 + ring_od/4
        y0 = cy
        svg += '<circle class="part-outline" cx="%g" cy="%g" r="%g"/>\n' % (x0, y0, ring_od/2)
        svg += '<circle class="part-outline" cx="%g" cy="%g" r="%g"/>\n' % (x0, y0, ring_id/2)
        d = 'M %g %g L %g %g L %g %g L %g %g L %g %g L %g %g Z' % (
            x0 + ring_od/3, y0 - barrel_od/2 + 5,
            x0 + ring_od/2 + 20, y0 - barrel_od/2,
            x0 + ring_od/2 + barrel_len, y0 - barrel_od/2,
            x0 + ring_od/2 + barrel_len, y0 + barrel_od/2,
            x0 + ring_od/2 + 20, y0 + barrel_od/2,
            x0 + ring_od/3, y0 + barrel_od/2 - 5,
        )
        svg += '<path class="part-outline" d="%s"/>\n' % d
        svg += '<rect x="%g" y="%g" width="%g" height="%g" fill="url(#hatch-aux_%s)"/>\n' % (
            x0 + ring_od/2 + 25, y0 - barrel_od/2 + 4, barrel_len - 30, barrel_od - 8, aux_id)
        svg += '<rect class="insulation" x="%g" y="%g" width="40" height="%g" rx="3"/>\n' % (
            x0 + ring_od/2 + barrel_len - 10, y0 - barrel_od/2 - 3, barrel_od + 6)
    elif t == "u_fork":
        fork_w, fork_h = 60, 50
        fork_slot_w = params["bolt_diameter"] * 8
        barrel_od, barrel_len = 45, 100
        x0 = cx - barrel_len/2 - fork_w/2
        y0 = cy
        d = 'M %g %g L %g %g L %g %g L %g %g L %g %g L %g %g L %g %g Z' % (
            x0, y0 - fork_h/2,
            x0 + fork_w, y0 - fork_h/2,
            x0 + fork_w + 5, y0 - barrel_od/2,
            x0 + fork_w + barrel_len, y0 - barrel_od/2,
            x0 + fork_w + barrel_len, y0 + barrel_od/2,
            x0 + fork_w + 5, y0 + barrel_od/2,
            x0 + fork_w, y0 + fork_h/2,
        )
        svg += '<path class="part-outline" d="%s"/>\n' % d
        d2 = 'M %g %g L %g %g L %g %g L %g %g L %g %g L %g %g' % (
            x0, y0 - fork_slot_w/2,
            x0 + fork_w*0.6, y0 - fork_slot_w/2,
            x0 + fork_w*0.7, y0 - fork_slot_w/2 + 3,
            x0 + fork_w*0.7, y0 + fork_slot_w/2 - 3,
            x0 + fork_w*0.6, y0 + fork_slot_w/2,
            x0, y0 + fork_slot_w/2,
        )
        svg += '<path class="part-outline" d="%s"/>\n' % d2
        svg += '<rect class="insulation" x="%g" y="%g" width="35" height="%g" rx="3"/>\n' % (
            x0 + fork_w + barrel_len - 10, y0 - barrel_od/2 - 3, barrel_od + 6)
    elif t == "tube":
        tube_od, tube_len = 40, 120
        bell_len = 15
        x0 = cx - tube_len/2
        y0 = cy
        svg += '<rect class="part-outline" x="%g" y="%g" width="%g" height="%g" rx="2"/>\n' % (x0, y0 - tube_od/2, tube_len, tube_od)
        d = 'M %g %g L %g %g L %g %g L %g %g' % (
            x0, y0 - tube_od/2,
            x0 - bell_len, y0 - tube_od/2 - 8,
            x0 - bell_len, y0 + tube_od/2 + 8,
            x0, y0 + tube_od/2,
        )
        svg += '<path class="part-outline" d="%s"/>\n' % d
        svg += '<rect x="%g" y="%g" width="%g" height="%g" fill="url(#hatch-aux_%s)"/>\n' % (
            x0 + 15, y0 - tube_od/2 + 5, tube_len - 20, tube_od - 10, aux_id)
        svg += '<rect class="insulation" x="%g" y="%g" width="%g" height="%g" rx="3"/>\n' % (
            x0 + 10, y0 - tube_od/2 - 2, tube_len - 15, tube_od + 4)

    svg += '</g>\n'

    rows = [
        ["项目", "参数值", "项目", "参数值"],
        ["产品型号", name, "材质", params["material"]],
        ["线径范围", params["wire_range"], "额定电流", params["rated_current"]],
        ["绝缘类型", params["insulation"], "表面处理", "镀锡"],
        ["适用螺钉", 'M%g' % params.get("bolt_diameter", 4) if 'bolt_diameter' in params else '—', "压线方式", "管式压接"],
    ]
    svg += svg_param_table(50, H - 120, W - 100, rows)
    svg += svg_frame(W, H, '%s零件图' % name)
    svg += svg_footer()
    return svg


def generate_all_drawings(output_dir):
    os.makedirs(output_dir, exist_ok=True)
    all_drawings = []

    for series_id, params in TERMINAL_SERIES.items():
        series_dir = os.path.join(output_dir, series_id)
        os.makedirs(series_dir, exist_ok=True)
        print('\n[%s系列]' % series_id)

        items = [
            ('公端零件图', generate_male_part_drawing, '零件图', params['material_male'] + '，带完整尺寸标注'),
            ('母端零件图', generate_female_part_drawing, '零件图', params['material_female'] + '，带完整尺寸标注'),
            ('公母端装配图', generate_assembly_drawing, '装配图', '插接状态示意图，接触区域标注'),
            ('料带排样图', generate_strip_layout_drawing, '排样图', '高速冲压连续模排样，%d工位' % params['stations']),
            ('关键尺寸检验图', generate_inspection_drawing, '检验图', '全尺寸检验规范，AQL 0.65'),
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

    # 辅助类
    aux_dir = os.path.join(output_dir, "auxiliary")
    os.makedirs(aux_dir, exist_ok=True)
    print('\n[辅助类端子]')
    for aux_id, params in AUX_TERMINALS.items():
        fname = '%s-零件图.svg' % aux_id
        fpath = os.path.join(aux_dir, fname)
        svg = generate_aux_drawing(aux_id, params)
        with open(fpath, 'w', encoding='utf-8') as f:
            f.write(svg)
        all_drawings.append({
            "series": "auxiliary",
            "name": params["name"] + "零件图",
            "type": "零件图",
            "description": "%s，%s" % (params["material"], params["insulation"]),
            "filename": fname,
            "category": "辅助类端子",
            "path": fpath,
        })
        print('  生成: ' + fname)

    manifest_path = os.path.join(output_dir, "drawings_manifest.json")
    with open(manifest_path, 'w', encoding='utf-8') as f:
        json.dump(all_drawings, f, ensure_ascii=False, indent=2)

    print('\n总计生成 %d 张端子设计图纸' % len(all_drawings))
    return all_drawings


if __name__ == "__main__":
    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "端子设计CAD图纸")
    print("=" * 60)
    print("端子设计CAD图纸生成器")
    print("=" * 60)
    print("输出目录: " + output_dir)
    generate_all_drawings(output_dir)
    print("\n" + "=" * 60)
    print("生成完成！")
    print("=" * 60)
