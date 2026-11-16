import sqlite3

conn = sqlite3.connect('data/autoguard_v2.db')
c = conn.cursor()

tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
print('Tables:', tables)

for t in tables:
    count = c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"Table {t}: {count} records")

print('\nEngines columns:')
for col in c.execute("PRAGMA table_info(engines)").fetchall():
    print(' ', col)

print('\nRegistered Engines (all cols):')
for r in c.execute("SELECT * FROM engines LIMIT 10").fetchall():
    print(' ', r)

print('\nRecent Work Orders:')
for r in c.execute("SELECT id, engine_id, fault_category, priority, status FROM maintenance_records ORDER BY id DESC LIMIT 5").fetchall():
    print(' ', r)

print('\nChecking work orders #43, #44, #45, #14:')
for wid in [14, 43, 44, 45]:
    row = c.execute("SELECT id, engine_id, fault_category, priority, status, explanation FROM maintenance_records WHERE id = ?", (wid,)).fetchone()
    print(f"  Work order #{wid}:", row)
