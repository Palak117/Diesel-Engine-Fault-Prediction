import os
import shutil
import zipfile
import json
from pathlib import Path

PROJECT_ROOT = Path(r"C:\Users\PALAK\Desktop\AutoGuard_AI")
BACKUP_DIR = Path(r"C:\Users\PALAK\.gemini\antigravity\brain\de7c49ae-676a-429e-a86b-60b4ae711e3a\cleanup_backup")
ZIP_BACKUP = PROJECT_ROOT / "artifacts" / "cleanup_backup_20261116.zip"

# Candidates scheduled for deletion:
TARGET_FILES = [
    # Orphaned / Temporary SQLite databases
    PROJECT_ROOT / "backend.db",
    PROJECT_ROOT / "backend" / "autoguard.db",
    PROJECT_ROOT / "temp_test.db",
    PROJECT_ROOT / "data" / "test_tmp.db",
    PROJECT_ROOT / "tmp_test" / "test.db",
    PROJECT_ROOT / "scratch" / "test.db",
]

TARGET_DIRS = [
    # Erroneous root vite cache
    PROJECT_ROOT / ".vite",
    # Temporary catboost logs
    PROJECT_ROOT / "catboost_info",
    # Temporary test db directory
    PROJECT_ROOT / "tmp_test",
    # Runtime pytest cache
    PROJECT_ROOT / ".pytest_cache",
]

def find_pycache_dirs():
    pycaches = []
    for root, dirs, files in os.walk(PROJECT_ROOT):
        # Don't delete node_modules contents
        if "node_modules" in Path(root).parts:
            continue
        if Path(root).name == "__pycache__":
            pycaches.append(Path(root))
    return pycaches

def main():
    print("=== AutoGuard AI V2: File Cleanup & Backup Execution ===")
    
    # 1. Collect all candidates
    all_files_to_delete = []
    all_dirs_to_delete = []

    for f in TARGET_FILES:
        if f.exists() and f.is_file():
            all_files_to_delete.append(f)

    for d in TARGET_DIRS:
        if d.exists() and d.is_dir():
            all_dirs_to_delete.append(d)
            for root, _, files in os.walk(d):
                for f in files:
                    all_files_to_delete.append(Path(root) / f)

    pycaches = find_pycache_dirs()
    for pc in pycaches:
        if pc.exists() and pc.is_dir():
            all_dirs_to_delete.append(pc)
            for root, _, files in os.walk(pc):
                for f in files:
                    all_files_to_delete.append(Path(root) / f)

    # De-duplicate
    all_files_to_delete = sorted(list(set(all_files_to_delete)))
    all_dirs_to_delete = sorted(list(set(all_dirs_to_delete)), key=lambda p: len(p.parts), reverse=True)

    print(f"Total individual files identified for deletion: {len(all_files_to_delete)}")
    print(f"Total directories to be cleaned: {len(all_dirs_to_delete)}")
    total_size = sum(f.stat().st_size for f in all_files_to_delete)
    print(f"Total storage to be freed: {total_size:,} bytes ({total_size / (1024*1024):.3f} MB)")

    # 2. Perform Backup
    os.makedirs(BACKUP_DIR, exist_ok=True)
    os.makedirs(ZIP_BACKUP.parent, exist_ok=True)

    backup_manifest = []
    with zipfile.ZipFile(ZIP_BACKUP, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in all_files_to_delete:
            rel = f.relative_to(PROJECT_ROOT)
            dest_backup = BACKUP_DIR / rel
            os.makedirs(dest_backup.parent, exist_ok=True)
            shutil.copy2(f, dest_backup)
            zf.write(f, arcname=str(rel))
            
            # Verify backup readable
            assert dest_backup.exists() and dest_backup.stat().st_size == f.stat().st_size
            backup_manifest.append({
                "rel_path": str(rel),
                "original_size": f.stat().st_size,
                "backup_path": str(dest_backup),
                "verified": True
            })

    print(f"\n[BACKUP VERIFIED] Backed up {len(backup_manifest)} files to:")
    print(f"  1. Directory: {BACKUP_DIR}")
    print(f"  2. Archive:   {ZIP_BACKUP} ({ZIP_BACKUP.stat().st_size:,} bytes)")

    # 3. Perform Deletion
    deleted_files = []
    for f in all_files_to_delete:
        try:
            rel = str(f.relative_to(PROJECT_ROOT))
            f.unlink()
            deleted_files.append(rel)
        except Exception as e:
            print(f"Failed to delete {f}: {e}")

    deleted_dirs = []
    for d in all_dirs_to_delete:
        try:
            if d.exists():
                shutil.rmtree(d, ignore_errors=True)
                deleted_dirs.append(str(d.relative_to(PROJECT_ROOT)))
        except Exception as e:
            print(f"Failed to remove dir {d}: {e}")

    print(f"\n[DELETION COMPLETE]")
    print(f"  Deleted files count: {len(deleted_files)}")
    print(f"  Deleted dirs count:  {len(deleted_dirs)}")
    print(f"  Freed storage:       {total_size:,} bytes")

    # Save log
    log_data = {
        "backup_dir": str(BACKUP_DIR),
        "zip_backup": str(ZIP_BACKUP),
        "total_files_deleted": len(deleted_files),
        "total_dirs_deleted": len(deleted_dirs),
        "total_bytes_freed": total_size,
        "deleted_files": deleted_files,
        "deleted_dirs": deleted_dirs,
        "manifest": backup_manifest
    }
    log_path = PROJECT_ROOT / "artifacts" / "cleanup_execution_log.json"
    log_path.write_text(json.dumps(log_data, indent=2), encoding="utf-8")
    print(f"Execution log saved to {log_path}")

if __name__ == "__main__":
    main()
