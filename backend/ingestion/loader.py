"""
Data Loader – ingests CSV/Parquet/JSON files into the Bronze layer.
Replaces the hardcoded bronze.py logic with a configurable system.
"""

from __future__ import annotations
import time
from pathlib import Path
from dataclasses import dataclass
import polars as pl
from backend.ingestion.registry import DataSource
from backend.utils.logger import get_logger

log = get_logger("ingestion.loader")

# Map YAML type strings to Polars types
POLARS_TYPE_MAP = {
    "uint8": pl.UInt8,
    "uint16": pl.UInt16,
    "uint32": pl.UInt32,
    "uint64": pl.UInt64,
    "int8": pl.Int8,
    "int16": pl.Int16,
    "int32": pl.Int32,
    "int64": pl.Int64,
    "float32": pl.Float32,
    "float64": pl.Float64,
    "string": pl.Utf8,
    "str": pl.Utf8,
    "date": pl.Date,
    "datetime": pl.Datetime,
    "bool": pl.Boolean,
}


@dataclass
class IngestResult:
    """Result of a single ingestion operation."""
    source_name: str
    success: bool
    rows: int = 0
    output_path: str = ""
    duration_seconds: float = 0.0
    error: str | None = None


def _build_schema_overrides(schema: dict[str, str]) -> dict[str, pl.DataType]:
    """Convert YAML schema strings to Polars types."""
    overrides = {}
    for col, type_str in schema.items():
        pl_type = POLARS_TYPE_MAP.get(type_str.lower())
        if pl_type:
            overrides[col] = pl_type
        else:
            log.warning(f"Unknown type '{type_str}' for column '{col}' – skipping override")
    return overrides


def ingest_source(source: DataSource) -> IngestResult:
    """
    Ingest a single data source into the Bronze layer.
    Supports CSV, Parquet, and JSON formats.
    """
    start = time.time()
    log.info(f"Ingesting: {source.name} ({source.type}) from {source.path}")

    if not source.exists:
        return IngestResult(
            source_name=source.name,
            success=False,
            error=f"Source file not found: {source.path}",
        )

    try:
        # Read the source file
        df = _read_source(source)
        row_count = len(df)
        log.info(f"  Read {row_count:,} rows from {source.name}")

        # Write to Bronze
        output_path = source.bronze_path
        _write_bronze(df, output_path, source)

        duration = time.time() - start
        log.info(f"  [OK] {source.name} -> {output_path} ({duration:.1f}s)")

        return IngestResult(
            source_name=source.name,
            success=True,
            rows=row_count,
            output_path=str(output_path),
            duration_seconds=round(duration, 2),
        )

    except Exception as e:
        duration = time.time() - start
        log.error(f"  [FAIL] Failed to ingest {source.name}: {e}")
        return IngestResult(
            source_name=source.name,
            success=False,
            duration_seconds=round(duration, 2),
            error=str(e),
        )


def _read_source(source: DataSource) -> pl.DataFrame:
    """Read data from a source file based on its type."""
    schema_overrides = _build_schema_overrides(source.schema) if source.schema else None

    if source.type == "csv":
        kwargs = {
            "infer_schema_length": 100_000,
            "try_parse_dates": True,
        }
        if schema_overrides:
            kwargs["schema_overrides"] = schema_overrides
        return pl.read_csv(source.path, **kwargs)

    elif source.type == "parquet":
        return pl.read_parquet(source.path)

    elif source.type == "json":
        return pl.read_json(source.path)

    else:
        raise ValueError(f"Unsupported source type: {source.type}")


def _write_bronze(df: pl.DataFrame, output_path: Path, source: DataSource) -> None:
    """Write a DataFrame to the Bronze layer as Parquet."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    write_kwargs = {"compression": source.compression}

    if source.partition_by:
        write_kwargs["partition_by"] = source.partition_by
        write_kwargs["row_group_size"] = 1_000_000
        df.write_parquet(output_path, **write_kwargs)
    else:
        df.write_parquet(output_path, **write_kwargs)


def ingest_all(sources: list[DataSource]) -> list[IngestResult]:
    """Ingest all available data sources."""
    results = []
    available = [s for s in sources if s.exists]

    if not available:
        log.warning("No available sources to ingest.")
        return results

    log.info(f"Starting bulk ingestion: {len(available)} sources")

    for source in available:
        result = ingest_source(source)
        results.append(result)

    succeeded = sum(1 for r in results if r.success)
    log.info(f"Ingestion complete: {succeeded}/{len(results)} succeeded")

    return results
