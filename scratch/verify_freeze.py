import sqlite3, hashlib, json
from pathlib import Path

# Verify DB integrity
conn = sqlite3.connect('data/autoguard_v2.db')
integrity = conn.execute('PRAGMA integrity_check').fetchall()
fk_checks = conn.execute('PRAGMA foreign_key_check').fetchall()
print('DB integrity:', integrity)
print('Foreign key violations:', len(fk_checks))

# Verify models
manifest_path = 'models/artifacts_manifest.json'
with open(manifest_path, 'r') as f:
    manifest = json.load(f)

print('\nFrozen Artifact Hash Verification:')
all_match = True
for name, meta in manifest.items():
    p = Path(meta['path'])
    if p.exists():
        with open(p, 'rb') as f:
            actual = hashlib.sha256(f.read()).hexdigest()
        expected = meta['sha256']
        match = (actual == expected)
        if not match:
            all_match = False
        print(f"  {name}: {'MATCH' if match else 'MISMATCH'}")
    else:
        print(f"  {name}: MISSING")
        all_match = False

print(f'\nAll frozen artifacts intact: {all_match}')
