"""
Bronze Layer – Raw CSV → Parquet conversion.
Refactored from legacy src/bronze.py to use the ingestion system.
"""

from backend.config import get_settings
from backend.ingestion.registry import SourceRegistry
from backend.ingestion.loader import ingest_all
from backend.utils.logger import get_logger

log = get_logger("pipeline.bronze")


def run_bronze() -> dict:
    """
    Convert all registered raw sources to Bronze Parquet.
    Returns dict with rows_processed and message for the orchestrator.
    """
    registry = SourceRegistry()
    sources = registry.list_available()

    if not sources:
        log.warning("No available sources to ingest.")
        return {"rows_processed": 0, "message": "No sources available"}

    results = ingest_all(sources)

    total_rows = sum(r.rows for r in results if r.success)
    succeeded = sum(1 for r in results if r.success)
    failed = sum(1 for r in results if not r.success)

    message = f"Bronze: {succeeded} sources ingested ({total_rows:,} rows)"
    if failed:
        message += f", {failed} failed"

    log.info(message)
    return {"rows_processed": total_rows, "message": message}
