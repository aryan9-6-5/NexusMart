"""
Gold Layer – Executing declarative SQL transformations.
Scans transformations/gold/ for .sql files and executes them.
"""

from pathlib import Path
from backend.config import get_settings
from backend.utils.db import get_connection
from backend.utils.logger import get_logger

log = get_logger("pipeline.gold")


def run_gold() -> dict:
    """Run all gold SQL transformations. Falls back to templates if empty."""
    settings = get_settings()
    transformations_dir = settings.BASE_DIR / "transformations" / "gold"
    templates_dir = settings.BASE_DIR / "transformations" / "templates" / "gold"

    if not transformations_dir.exists():
        transformations_dir.mkdir(parents=True, exist_ok=True)

    sql_files = sorted(transformations_dir.glob("*.sql"))
    if not sql_files and templates_dir.exists():
        log.info("No custom gold SQL files found. Copying from templates...")
        import shutil
        for f in templates_dir.glob("*.sql"):
            shutil.copy(f, transformations_dir)
        sql_files = sorted(transformations_dir.glob("*.sql"))

    if not sql_files:
        log.warning("No gold SQL files or templates found.")
        return {"rows_processed": 0, "message": "No SQL transformations found"}

    placeholders = {
        "raw_dir": settings.RAW_DIR.as_posix(),
        "bronze_dir": settings.BRONZE_DIR.as_posix(),
        "silver_dir": settings.SILVER_DIR.as_posix(),
        "gold_dir": settings.GOLD_DIR.as_posix(),
        "bronze_hm": settings.BRONZE_HM.as_posix(),
        "bronze_olist": settings.BRONZE_OLIST.as_posix(),
        "silver_hm": settings.SILVER_HM.as_posix(),
        "silver_olist": settings.SILVER_OLIST.as_posix(),
        "gold_hm": settings.GOLD_HM.as_posix(),
        "gold_olist": settings.GOLD_OLIST.as_posix(),
    }

    log.info(f"Running {len(sql_files)} Gold SQL transformations...")
    
    with get_connection() as con:
        for sql_file in sql_files:
            log.info(f"Executing: {sql_file.name}")
            with open(sql_file, "r", encoding="utf-8") as f:
                sql_content = f.read()

            # Substitute paths
            for key, val in placeholders.items():
                sql_content = sql_content.replace(f"{{{key}}}", val)

            # Ensure gold directories exist before running
            settings.GOLD_HM.mkdir(parents=True, exist_ok=True)
            settings.GOLD_OLIST.mkdir(parents=True, exist_ok=True)

            try:
                con.execute(sql_content)
                log.info(f"  [OK] Completed {sql_file.name}")
            except Exception as e:
                log.error(f"  [FAIL] Failed executing {sql_file.name}: {e}")
                raise e

    return {
        "rows_processed": len(sql_files),
        "message": f"Gold: Successfully executed {len(sql_files)} SQL files",
    }
