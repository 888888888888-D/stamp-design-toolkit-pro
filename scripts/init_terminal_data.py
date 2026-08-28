"""
小家电五金冲压端子知识库 - 公共数据初始化脚本
将端子知识库全部业务数据导入 SQLite 数据库。
可独立运行，也可在应用启动时自动调用。

用法:
    python scripts/init_terminal_data.py          # 初始化（跳过已存在数据）
    python scripts/init_terminal_data.py --force  # 强制重新初始化
"""

import json
import os
import sys
from datetime import datetime

# 确保项目根目录在 sys.path 中
_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _project_root)


def init_terminal_data(force: bool = False) -> dict:
    """初始化端子数据库

    Args:
        force: 是否强制重新初始化（清空已有数据）

    Returns:
        dict: 初始化统计结果
    """
    from backend.database import get_db
    from core.terminal_data import (
        TERMINAL_CATEGORIES,
        TERMINAL_MATERIAL_LIBRARY,
        ELECTROPLATING_PROCESSES,
        TERMINAL_DEFECT_KNOWLEDGE,
        TERMINAL_CLEARANCE_TABLE,
        TERMINAL_SPRINGBACK_TABLE,
        APPLIANCE_SAFETY_PARAMETERS,
    )

    db = get_db()
    # 确保数据库和表结构存在
    db.init_database()
    conn = db.get_connection()
    cursor = conn.cursor()

    stats = {
        "categories": 0,
        "terminal_types": 0,
        "materials": 0,
        "plating_processes": 0,
        "defects": 0,
        "total": 0,
    }

    if force:
        cursor.execute("DELETE FROM terminal_calc_history")
        cursor.execute("DELETE FROM terminal_defect_lib")
        cursor.execute("DELETE FROM electroplating_process")
        cursor.execute("DELETE FROM terminal_material")
        cursor.execute("DELETE FROM terminal_type_lib")
        cursor.execute("DELETE FROM terminal_category")
        conn.commit()
        print("[FORCE] 已清空所有端子数据表")

    # 检查是否已有数据
    cursor.execute("SELECT COUNT(*) FROM terminal_category")
    if cursor.fetchone()[0] > 0 and not force:
        print("[SKIP] 端子数据已存在，跳过初始化。使用 --force 强制重新初始化。")
        cursor.execute("SELECT COUNT(*) FROM terminal_category")
        stats["categories"] = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM terminal_type_lib")
        stats["terminal_types"] = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM terminal_material")
        stats["materials"] = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM electroplating_process")
        stats["plating_processes"] = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM terminal_defect_lib")
        stats["defects"] = cursor.fetchone()[0]
        stats["total"] = sum(stats.values())
        return stats

    print("=" * 60)
    print("  小家电五金冲压端子知识库 - 数据初始化")
    print(f"  开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    # 1. 导入端子分类与类型
    print("\n[1/5] 导入端子分类与类型...")
    for cat in TERMINAL_CATEGORIES:
        cursor.execute(
            "INSERT INTO terminal_category (category_name, category_code, description, applications) VALUES (?, ?, ?, ?)",
            (cat["name"], cat["code"], cat.get("description", ""),
             json.dumps(cat.get("applications", []), ensure_ascii=False))
        )
        cat_id = cursor.lastrowid
        stats["categories"] += 1

        for child in cat.get("children", []):
            cursor.execute(
                "INSERT INTO terminal_type_lib (category_id, terminal_name, model_spec, structure_desc, core_params, typical_app, notes) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (cat_id, child["name"], child.get("spec", ""),
                 child.get("structure", ""),
                 json.dumps(child.get("performance", {}), ensure_ascii=False),
                 child.get("material", ""),
                 json.dumps(child.get("die_key_points", []), ensure_ascii=False))
            )
            stats["terminal_types"] += 1

        print(f"  ✓ {cat['name']} ({len(cat.get('children', []))} 个子类型)")

    # 2. 导入材料库
    print("\n[2/5] 导入端子专用材料库...")
    for code, mat in TERMINAL_MATERIAL_LIBRARY.items():
        cursor.execute(
            """INSERT INTO terminal_material
               (material_code, material_name, density, shear_strength, elastic_modulus,
                yield_strength, tensile_strength, k_factor, springback_coefficient,
                hardness, conductivity, elongation, category, price_per_kg, applications, feature)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (code, mat["name"], mat["density"], mat["shear_strength"],
             mat["elastic_modulus"], mat["yield_strength"], mat.get("tensile_strength", 0),
             mat["k_factor"], mat["springback_coefficient"],
             mat["hardness"], mat["conductivity"], mat["elongation"],
             mat["category"], mat["price_per_kg"],
             json.dumps(mat.get("applications", []), ensure_ascii=False),
             mat.get("feature", ""))
        )
        stats["materials"] += 1
    print(f"  ✓ 共导入 {stats['materials']} 种材料")

    # 3. 导入电镀工艺库
    print("\n[3/5] 导入电镀工艺库...")
    for key, proc in ELECTROPLATING_PROCESSES.items():
        cursor.execute(
            """INSERT INTO electroplating_process
               (process_name, plating_material, typical_thickness, contact_resistance,
                temperature_range, corrosion_resistance, solderability, cost_per_sqm_um, applications, standard)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (proc["name"], proc["material"], proc["typical_thickness"],
             proc["contact_resistance"], proc["temperature_range"],
             proc["corrosion_resistance"], proc["solderability"],
             proc["cost_per_sqm_um"],
             json.dumps(proc.get("applications", []), ensure_ascii=False),
             proc.get("standard", ""))
        )
        stats["plating_processes"] += 1
    print(f"  ✓ 共导入 {stats['plating_processes']} 种电镀工艺")

    # 4. 导入缺陷知识库
    print("\n[4/5] 导入端子缺陷知识库...")
    for key, defect in TERMINAL_DEFECT_KNOWLEDGE.items():
        cursor.execute(
            """INSERT INTO terminal_defect_lib
               (defect_name, category, phenomenon, causes, die_solution, process_solution, drawing_solution)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (defect["name"], defect["category"], defect["phenomenon"],
             json.dumps(defect.get("causes", {}), ensure_ascii=False),
             json.dumps(defect.get("die_solution", []), ensure_ascii=False),
             json.dumps(defect.get("process_solution", []), ensure_ascii=False),
             json.dumps(defect.get("drawing_solution", []), ensure_ascii=False))
        )
        stats["defects"] += 1
    print(f"  ✓ 共导入 {stats['defects']} 条缺陷知识")

    # 5. 提交事务
    print("\n[5/5] 提交事务...")
    conn.commit()

    stats["total"] = sum([
        stats["categories"], stats["terminal_types"],
        stats["materials"], stats["plating_processes"], stats["defects"]
    ])

    print("\n" + "=" * 60)
    print("  初始化完成!")
    print(f"  端子分类:     {stats['categories']} 个")
    print(f"  端子类型:     {stats['terminal_types']} 个")
    print(f"  材料数据:     {stats['materials']} 条")
    print(f"  电镀工艺:     {stats['plating_processes']} 条")
    print(f"  缺陷知识:     {stats['defects']} 条")
    print(f"  总计:         {stats['total']} 条记录")
    print("=" * 60)

    return stats


def verify_terminal_data() -> dict:
    """验证端子数据完整性"""
    from backend.database import get_db
    db = get_db()
    db.init_database()
    conn = db.get_connection()
    cursor = conn.cursor()

    result = {}

    cursor.execute("SELECT COUNT(*) FROM terminal_category")
    result["categories"] = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM terminal_type_lib")
    result["terminal_types"] = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM terminal_material")
    result["materials"] = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM electroplating_process")
    result["plating_processes"] = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM terminal_defect_lib")
    result["defects"] = cursor.fetchone()[0]

    # 按分类统计端子类型
    cursor.execute("""
        SELECT c.category_name, COUNT(t.id) as cnt
        FROM terminal_category c
        LEFT JOIN terminal_type_lib t ON c.id = t.category_id
        GROUP BY c.id
        ORDER BY c.id
    """)
    result["by_category"] = [(row[0], row[1]) for row in cursor.fetchall()]

    # 按分类统计缺陷
    cursor.execute("""
        SELECT category, COUNT(*) as cnt
        FROM terminal_defect_lib
        GROUP BY category
        ORDER BY cnt DESC
    """)
    result["defects_by_category"] = [(row[0], row[1]) for row in cursor.fetchall()]

    return result


def print_verification(result: dict):
    """打印验证报告"""
    print("\n" + "=" * 60)
    print("  端子数据完整性验证报告")
    print("=" * 60)
    print(f"\n  端子分类:     {result['categories']} 个")
    print(f"  端子类型:     {result['terminal_types']} 个")
    print(f"  材料数据:     {result['materials']} 条")
    print(f"  电镀工艺:     {result['plating_processes']} 条")
    print(f"  缺陷知识:     {result['defects']} 条")

    print("\n  端子类型分布:")
    for cat_name, cnt in result.get("by_category", []):
        print(f"    {cat_name}: {cnt} 个类型")

    print("\n  缺陷知识分布:")
    for cat_name, cnt in result.get("defects_by_category", []):
        print(f"    {cat_name}: {cnt} 条")

    total = result["categories"] + result["terminal_types"] + result["materials"] + \
            result["plating_processes"] + result["defects"]
    print(f"\n  总计: {total} 条记录")
    print("=" * 60)


if __name__ == "__main__":
    force = "--force" in sys.argv or "-f" in sys.argv
    verify = "--verify" in sys.argv or "-v" in sys.argv

    if verify:
        result = verify_terminal_data()
        print_verification(result)
    else:
        stats = init_terminal_data(force=force)
        if stats["total"] > 0:
            # 验证结果
            result = verify_terminal_data()
            print_verification(result)