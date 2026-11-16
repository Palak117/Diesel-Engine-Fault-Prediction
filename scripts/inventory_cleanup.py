import os
import json
from pathlib import Path

PROJECT_DIR = Path(r"C:\Users\PALAK\Desktop\AutoGuard_AI")

def scan_inventory():
    summary = {}
    detailed_files = []
    
    for root, dirs, files in os.walk(PROJECT_DIR):
        rel_root = Path(root).relative_to(PROJECT_DIR)
        parts = rel_root.parts
        
        # Skip node_modules contents
        if "node_modules" in parts:
            continue
            
        rel_str = str(rel_root)
        summary[rel_str] = []
        
        for f in files:
            full_path = Path(root) / f
            try:
                sz = full_path.stat().st_size
                mtime = full_path.stat().st_mtime
                summary[rel_str].append({"file": f, "size": sz, "mtime": mtime})
                detailed_files.append({"rel_path": str(Path(rel_str) / f), "size": sz, "mtime": mtime})
            except Exception as e:
                pass

    top_level = {}
    for item in detailed_files:
        p = Path(item["rel_path"])
        top = p.parts[0] if len(p.parts) > 1 else "[ROOT_FILES]"
        if top not in top_level:
            top_level[top] = {"count": 0, "size": 0}
        top_level[top]["count"] += 1
        top_level[top]["size"] += item["size"]

    print(f"Total non-node_modules files: {len(detailed_files)}")
    total_sz_mb = sum(x["size"] for x in detailed_files) / (1024 * 1024)
    print(f"Total size: {total_sz_mb:.2f} MB\n")
    print("Breakdown by top-level section:")
    for k in sorted(top_level.keys()):
        mb = top_level[k]["size"] / (1024 * 1024)
        print(f"  {k:25s}: {top_level[k]['count']:4d} files, {mb:8.2f} MB")

    return detailed_files

if __name__ == "__main__":
    scan_inventory()
