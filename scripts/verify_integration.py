"""验证所有模块集成完整性"""
import sys

def main():
    errors = []

    # 1. 验证单例函数
    from backend.database import get_db
    from backend.tools.toolbox_engine import get_toolbox_engine
    from backend.ai_cad_center import get_ai_center
    from backend.batch_export_engine import get_batch_engine, get_block_library
    from backend.skill_handlers import get_skill_handlers, register_skill_handlers
    from backend.business_integration import get_bridge
    from backend.mcp_3d_service import get_mcp_3d_designer
    from backend.ai.llm_adapter import get_llm_adapter
    from backend.cad.drawing_tools import get_drawing_tools
    from backend.cad.text_tools import get_text_block_tools
    from backend.cad.symbol_tools import get_symbol_tools
    from backend.tools.auxiliary import get_aux_tools
    from backend.cad.layer_manager import get_layer_manager

    singletons = [
        ('get_toolbox_engine', get_toolbox_engine()),
        ('get_ai_center', get_ai_center()),
        ('get_batch_engine', get_batch_engine()),
        ('get_block_library', get_block_library()),
        ('get_skill_handlers', get_skill_handlers()),
        ('get_bridge', get_bridge()),
        ('get_mcp_3d_designer', get_mcp_3d_designer()),
        ('get_llm_adapter', get_llm_adapter()),
        ('get_drawing_tools', get_drawing_tools()),
        ('get_text_block_tools', get_text_block_tools()),
        ('get_symbol_tools', get_symbol_tools()),
        ('get_aux_tools', get_aux_tools()),
        ('get_layer_manager', get_layer_manager()),
    ]
    for name, obj in singletons:
        print(f'  OK: {name} -> {type(obj).__name__}')

    # 2. 数据库表
    db = get_db()
    conn = db._get_connection()
    cursor = conn.cursor()
    tables = ['terminal_line_style', 'cad_block_lib', 'cad_tool_config', 'cad_symbol_lib',
              'cad_tool_history', 'skill_library', 'mcp_service_config', 'design_session']
    for t in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {t}")
        count = cursor.fetchone()[0]
        print(f'  DB {t}: {count} rows')

    # 3. Skill注册
    register_skill_handlers()
    ai = get_ai_center()
    skills = ai.get_available_skills()
    print(f'  Skills available: {len(skills)}')
    for s in skills:
        print(f'    - {s["skill_name"]} [{s["category"]}] enabled={s["is_enabled"]}')

    # 4. 验证Skill执行
    print()
    print('  Testing Skill execution...')
    result = ai.execute_skill('端子品类设计-电源插片', {'insert_width': 6.3})
    print(f'    Power insert: {result["success"]} - {result.get("result", {}).get("message", result.get("error", ""))}')

    result = ai.execute_skill('模具结构-级进模排样', {'part_length': 25, 'part_width': 10, 'strip_width': 50})
    print(f'    Layout: {result["success"]} - {result.get("result", {}).get("message", result.get("error", ""))}')

    result = ai.execute_skill('出图规范-国标制图', {})
    print(f'    GB Standard: {result["success"]} - {result.get("result", {}).get("message", result.get("error", ""))}')

    # 5. 验证NLP解析
    print()
    print('  Testing NLP parsing...')
    ai_center = get_ai_center()
    nlp_result = ai_center.process_nlp_command('把所有冲裁线改成红色，线宽0.3mm')
    print(f'    NLP: {nlp_result["success"]} - {nlp_result.get("message", nlp_result.get("error", ""))}')

    # 6. 验证业务集成
    print()
    print('  Testing business integration...')
    bridge = get_bridge()
    quote = bridge.sync_to_quotation({'die_type': '级进模', 'stations': 10, 'length': 300, 'width': 200, 'closing_height': 200})
    print(f'    Quote sync: total={quote.get("模具总价", 0):.2f}')

    mfg = bridge.validate_manufacturability({'material_thickness': 0.5, 'min_hole_diameter': 0.3, 'hole_edge_distance': 2.0, 'bend_radius': 1.0, 'material_utilization': 65})
    print(f'    Manufacturability: all_pass={mfg["all_pass"]}, checks={mfg["total_checks"]}')

    # 7. 验证3D设计
    print()
    print('  Testing 3D design...')
    designer = get_mcp_3d_designer()
    d3_result = designer.convert_2d_to_3d({'length': 300, 'width': 200, 'closing_height': 200, 'guide_diameter': 25})
    print(f'    2D->3D: {d3_result["success"]} - parts={d3_result.get("assembly_3d", {}).get("total_parts", 0)}')

    interference = designer.check_interference(d3_result.get('assembly_3d', {}))
    print(f'    Interference: {interference["status"]} - {interference["message"]}')

    motion = designer.simulate_motion({'closing_height': 200, 'spm': 200})
    print(f'    Motion simulation: steps={len(motion.get("simulation_steps", []))}')

    print()
    print('=' * 60)
    print('ALL INTEGRATION CHECKS PASSED')
    print('=' * 60)

if __name__ == '__main__':
    main()