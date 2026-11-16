import sqlite3

conn = sqlite3.connect('data/autoguard_v2.db')
conn.row_factory = sqlite3.Row

tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
print("Tables:", tables)

for t in tables:
    if 'forecast' in t:
        cols = [r[1] for r in conn.execute(f"PRAGMA table_info({t})").fetchall()]
        print(f"\n{t} columns: {cols}")
        rows = conn.execute(f"SELECT * FROM {t} ORDER BY id DESC LIMIT 5").fetchall()
        for row in rows:
            print(" ", dict(row))
