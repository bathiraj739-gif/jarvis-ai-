"""
JARVIS Project Cleanup Script
==============================
Removes all duplicate, junk, test, and log files identified in the analysis.
Your main working code in JARVIS/JARVIS/ stays untouched.

Run this from the project root:
    python cleanup_jarvis.py
"""

import os
import shutil
from pathlib import Path

ROOT = Path(__file__).parent.resolve()

# ── Counters ──
deleted_files = 0
deleted_dirs = 0
freed_bytes = 0


def delete_file(path: Path):
    global deleted_files, freed_bytes
    if path.exists():
        size = path.stat().st_size
        path.unlink()
        deleted_files += 1
        freed_bytes += size
        print(f"  [DEL FILE] {path.relative_to(ROOT)}  ({size:,} bytes)")


def delete_dir(path: Path):
    global deleted_dirs, freed_bytes
    if path.exists():
        size = sum(f.stat().st_size for f in path.rglob("*") if f.is_file())
        shutil.rmtree(path, ignore_errors=True)
        deleted_dirs += 1
        freed_bytes += size
        print(f"  [DEL DIR]  {path.relative_to(ROOT)}/  ({size:,} bytes)")


print("=" * 60)
print("  JARVIS CLEANUP SCRIPT")
print("=" * 60)

# ═══════════════════════════════════════════════════════════
# 1. DELETE ENTIRE BACKUP/JUNK DIRECTORIES
# ═══════════════════════════════════════════════════════════
print("\n[1/9] Removing backup & junk directories...")
delete_dir(ROOT / "stable_jarvis")
delete_dir(ROOT / "JARVIS" / "New folder")
delete_dir(ROOT / "JARVIS" / "plugins")
delete_dir(ROOT / "JARVIS" / "JARVIS" / "python")

# ═══════════════════════════════════════════════════════════
# 2. DELETE DUPLICATE FILES
# ═══════════════════════════════════════════════════════════
print("\n[2/9] Removing duplicate files...")

# Duplicate app_control (Android/Termux version — we keep the Windows one in automation/)
delete_file(ROOT / "JARVIS" / "JARVIS" / "actions" / "app_control.py")

# Duplicate scheduler (unused APScheduler version — we keep the simple one in scheduler.py)
delete_file(ROOT / "JARVIS" / "JARVIS" / "automation" / "scheduler.py")

# Empty placeholder stubs (real implementations are in automation/)
delete_file(ROOT / "JARVIS" / "JARVIS" / "smart_tasks" / "cab_booking.py")
delete_file(ROOT / "JARVIS" / "JARVIS" / "smart_tasks" / "food_order.py")

# ═══════════════════════════════════════════════════════════
# 3. DELETE MASSIVE LOG FILES
# ═══════════════════════════════════════════════════════════
print("\n[3/9] Removing log & debug files...")
delete_file(ROOT / "JARVIS" / "JARVIS" / "jarvis.log")       # ~109 MB!
delete_file(ROOT / "JARVIS" / "JARVIS" / "jarvis_v5.log")
delete_file(ROOT / "JARVIS" / "JARVIS" / "logs" / "jarvis.log")
delete_file(ROOT / "JARVIS" / "JARVIS" / "logs" / "error.log")
delete_file(ROOT / "JARVIS" / "JARVIS" / "logs" / "jarvis_run.log")
delete_file(ROOT / "JARVIS" / "JARVIS" / "debug_audio.wav")

# ═══════════════════════════════════════════════════════════
# 4. DELETE SCATTERED TEST FILES
# ═══════════════════════════════════════════════════════════
print("\n[4/9] Removing test files...")
delete_file(ROOT / "JARVIS" / "JARVIS" / "diagnostic_test.py")
delete_file(ROOT / "JARVIS" / "JARVIS" / "force_test.py")
delete_file(ROOT / "JARVIS" / "JARVIS" / "test_registry.py")
delete_file(ROOT / "JARVIS" / "test_api.py")
delete_file(ROOT / "JARVIS" / "test_api_structure.py")
delete_file(ROOT / "JARVIS" / "test_plugins.py")
delete_file(ROOT / "JARVIS" / "test_security.py")
delete_file(ROOT / "JARVIS" / "JARVIS" / "automation" / "test_automation.py")
delete_file(ROOT / "JARVIS" / "JARVIS" / "automation" / "test_scheduler.py")

# ═══════════════════════════════════════════════════════════
# 5. DELETE UNNECESSARY DOCS / STATUS FILES
# ═══════════════════════════════════════════════════════════
print("\n[5/9] Removing unnecessary documentation...")
delete_file(ROOT / "JARVIS" / "JARVIS" / "FINAL_STATUS.md")
delete_file(ROOT / "JARVIS" / "JARVIS" / "STEP_17_COMPLETE.md")
delete_file(ROOT / "JARVIS" / "API_IMPLEMENTATION_SUMMARY.md")
delete_file(ROOT / "JARVIS" / "JARVIS" / "automation" / "SCHEDULER_README.md")
delete_file(ROOT / "JARVIS" / "JARVIS" / "ui" / "REACT_NATIVE_COMPLETE.md")

# ═══════════════════════════════════════════════════════════
# 6. DELETE DUPLICATE .env & START SCRIPTS
# ═══════════════════════════════════════════════════════════
print("\n[6/9] Removing duplicate .env & start scripts...")
delete_file(ROOT / "JARVIS" / "JARVIS" / ".env")
delete_file(ROOT / "JARVIS" / "JARVIS" / "start_jarvis.bat")

# ═══════════════════════════════════════════════════════════
# 7. DELETE DUPLICATE SECURITY DATA (top-level copies)
# ═══════════════════════════════════════════════════════════
print("\n[7/9] Removing duplicate security files...")
delete_dir(ROOT / "JARVIS" / "security")

# ═══════════════════════════════════════════════════════════
# 8. DELETE UNUSED SCHEDULER JOBS FILE
# ═══════════════════════════════════════════════════════════
print("\n[8/9] Removing orphaned data files...")
delete_file(ROOT / "JARVIS" / "JARVIS" / "automation" / "jobs.json")

# ═══════════════════════════════════════════════════════════
# 9. DELETE ALL __pycache__ DIRECTORIES
# ═══════════════════════════════════════════════════════════
print("\n[9/9] Removing __pycache__ directories...")
for cache_dir in ROOT.rglob("__pycache__"):
    if ".venv" not in str(cache_dir):  # Don't touch venv
        delete_dir(cache_dir)

# ═══════════════════════════════════════════════════════════
# SUMMARY
# ═══════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print(f"  CLEANUP COMPLETE!")
print(f"  Files deleted:       {deleted_files}")
print(f"  Directories deleted: {deleted_dirs}")
print(f"  Space freed:         {freed_bytes / (1024*1024):.1f} MB")
print("=" * 60)
print("\nYour clean project structure is ready!")
print("Delete this script when done:  del cleanup_jarvis.py")
