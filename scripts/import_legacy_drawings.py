# -*- coding: utf-8 -*-
""" legacy 图纸批量导入脚本

将项目根目录「图纸」文件夹中的历史生产图纸（DXF/DWG）分类归档到
项目图纸库 _data/drawings/<分类>/ ，并登记到 drawings_data.json。

特性：
  - 幂等：按图纸名跳过已入库记录，可重复运行
  - 复制模式：不改动「图纸」源文件夹中的任何文件
  - 显式分类映射：每张图纸的类别/类型/描述由本脚本指定，确保准确

用法：
  .venv\\Scripts\\python.exe scripts\\import_legacy_drawings.py
"""

from __future__ import annotations

import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

SRC_DIR = os.path.join(PROJECT_ROOT, "图纸")

# 文件名 -> (分类, 图纸类型, 描述)
IMPORT_MAP = {
    # ---- 110系列端子（2.8mm 料宽） ----
    "110-3.6.dxf":               ("110系列端子", "零件图", "110系列 3.6 规格，含完整尺寸标注"),
    "110锁扣2条(1).dxf":         ("110系列端子", "排样图", "110系列锁扣一出二料带排样图纸"),
    "2.8铁90折YY.dxf":           ("110系列端子", "零件图", "2.8mm 铁料 90° 折弯端子（YY版）"),
    "2.8铁90折弯.dxf":           ("110系列端子", "折弯图", "2.8mm 铁料 90° 折弯端子"),
    # ---- 187系列端子（4.8mm 料宽） ----
    "187假旗型锁扣.dxf":         ("187系列端子", "零件图", "187系列假旗型锁扣端子"),
    "187公母锁扣.dxf":           ("187系列端子", "零件图", "187系列公母锁扣配套图纸"),
    "187横排插片.dxf":           ("187系列端子", "零件图", "187系列横排多联插片"),
    "187直插4条 -.dxf":          ("187系列端子", "排样图", "187系列直插一出四料带排样图纸"),
    "187真旗形锁扣(1).dxf":      ("187系列端子", "零件图", "187系列真旗形锁扣端子"),
    "187短身 二次成型上模.dxf":  ("187系列端子", "模具图", "187系列短身端子二次成型上模（17.2×15.4mm）"),
    "187缩短版4条 2套.dxf":      ("187系列端子", "排样图", "187系列缩短版一出四×2套料带排样图纸"),
    "187缩短版错排4条 -.dxf":    ("187系列端子", "排样图", "187系列缩短版错排一出四料带排样图纸"),
    "187锁扣4条 - 短身.dxf":     ("187系列端子", "排样图", "187系列短身锁扣一出四料带排样图纸"),
    "187锁扣4条(1).dxf":         ("187系列端子", "排样图", "187系列锁扣一出四料带排样图纸"),
    "4.8散粒插片.dxf":           ("187系列端子", "零件图", "4.8mm 散粒插片（187系列单件散粒产品图）"),
    # ---- 250系列端子（6.3mm 料宽） ----
    "250公母锁扣.dxf":           ("250系列端子", "零件图", "250系列公母锁扣配套图纸"),
    "250插片(1).dxf":            ("250系列端子", "零件图", "250系列插片（版本1）"),
    "250插片.dxf":               ("250系列端子", "零件图", "250系列插片"),
    "250直插锁扣3条.dxf":        ("250系列端子", "排样图", "250系列直插锁扣一出三料带排样图纸"),
    "250真旗型锁扣.dxf":         ("250系列端子", "零件图", "250系列真旗型锁扣端子"),
    "7522 250假旗直.dxf":        ("250系列端子", "零件图", "250系列假旗直式锁扣（料号7522）"),
    "s250直插. -.dxf":           ("250系列端子", "零件图", "S250 直插端子"),
    "博昌250公母锁扣.dwg":       ("250系列端子", "零件图", "博昌 250系列公母锁扣（DWG格式）"),
    "雷  250锁扣中短脚(1).dxf":  ("250系列端子", "零件图", "250系列锁扣中短脚（版本1）"),
    "雷总 6.3散打插片.dxf":      ("250系列端子", "零件图", "6.3mm 散打插片（250系列单件散粒产品图）"),
    # ---- 地环类端子（接地环） ----
    "3.2梅花地环.dxf":           ("地环类端子", "零件图", "3.2mm 梅花形接地环端子"),
    "4.2-7.0地环 -.dxf":         ("地环类端子", "零件图", "4.2-7.0mm 接地环端子"),
    "5.2-8.0地环 -.dxf":         ("地环类端子", "零件图", "5.2-8.0mm 接地环端子"),
    "6.9马蹄地环.dxf":           ("地环类端子", "零件图", "6.9mm 马蹄形接地环端子"),
    "8.5  4.2 梅花地环 -.dxf":   ("地环类端子", "零件图", "8.5/4.2mm 梅花形接地环端子"),
    # ---- 插片类端子（通用/无系列号） ----
    "0.3散粒插片.dxf":           ("插片类端子", "零件图", "0.3mm 料厚散粒插片"),
    "0.5 直角插片(1).dxf":       ("插片类端子", "零件图", "0.5mm 料厚直角插片（版本1）"),
    "3线横排插片2条.dxf":        ("插片类端子", "排样图", "三线横排插片一出二料带排样图纸"),
    "开关折弯散粒插片 -.dxf":    ("插片类端子", "折弯图", "开关用折弯散粒插片"),
    # ---- 冲针模具件 ----
    "冲针 定做.dxf":             ("冲针模具件", "标准件图", "定做冲针（易损件）"),
    "冲针 定做1.28.dxf":         ("冲针模具件", "标准件图", "定做冲针（版本1.28，易损件）"),
    "冲针 定做1.29.dxf":         ("冲针模具件", "标准件图", "定做冲针（版本1.29，易损件）"),
    # ---- 其他/辅助类 ----
    "11接线端子.dxf":            ("辅助类端子", "零件图", "接线端子产品图"),
    "WWL1103.dxf":               ("其他", "零件图", "WWL1103 客户料号图纸"),
    "雕刻2 商标.dxf":            ("其他", "其他", "商标雕刻图形（雕刻机用，130×37mm）"),
}


def main() -> int:
    from backend.drawing_manager import DrawingManager

    mgr = DrawingManager()
    existing_names = {d.name for d in mgr.get_all_drawings()}

    imported, skipped, failed = [], [], []
    for fname, (category, drawing_type, description) in IMPORT_MAP.items():
        name = os.path.splitext(fname)[0]
        if name in existing_names:
            skipped.append(fname)
            continue
        src = os.path.join(SRC_DIR, fname)
        if not os.path.exists(src):
            failed.append((fname, "源文件不存在"))
            continue
        info = mgr.upload_file(src, category=category, copy_mode=True)
        if info is None:
            failed.append((fname, "upload_file 返回 None"))
            continue
        # 显式覆盖分类/类型/描述，确保准确（upload_file 内部按名称猜测）
        info.category = category
        info.drawing_type = drawing_type
        info.description = description
        imported.append((fname, category))

    mgr._save_drawings()

    print(f"导入完成: 成功 {len(imported)} / 跳过 {len(skipped)} / 失败 {len(failed)}")
    for fname, cat in imported:
        print(f"  [OK] {cat:<10} {fname}")
    for fname in skipped:
        print(f"  [SKIP] {fname}")
    for fname, why in failed:
        print(f"  [FAIL] {fname} -> {why}")

    stats: dict[str, int] = {}
    for d in mgr.get_all_drawings():
        stats[d.category] = stats.get(d.category, 0) + 1
    print("\n全库分类统计:")
    for cat, n in sorted(stats.items(), key=lambda kv: -kv[1]):
        print(f"  {cat}: {n}")
    print(f"总计: {len(mgr.get_all_drawings())} 张")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
