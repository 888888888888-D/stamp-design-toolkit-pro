"""检查数据库表是否存在"""
from backend.database import get_db, init_database

init_database()
db = get_db()
conn = db.get_connection()
cursor = conn.cursor()

cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in cursor.fetchall()]
print("Existing tables:")
for t in sorted(tables):
    print(f"  {t}")

new_tables = ['terminal_line_style', 'cad_block_lib', 'cad_tool_config', 'cad_symbol_lib',
              'cad_tool_history', 'skill_library', 'mcp_service_config', 'design_session']
missing = [t for t in new_tables if t not in tables]
print(f"\nMissing new tables: {missing if missing else 'None - all present'}")

# Check row counts
for t in new_tables:
    if t in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {t}")
        count = cursor.fetchone()[0]
        print(f"  {t}: {count} rows")
