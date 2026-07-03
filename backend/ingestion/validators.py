"""
Schema validation for incoming data sources.
"""

from __future__ import annotations
from dataclasses import dataclass
import polars as pl
from backend.ingestion.registry import DataSource
from backend.utils.logger import get_logger

log = get_logger("ingestion.validators")


@dataclass
class ValidationResult:
    source_name: str
    valid: bool
    row_count: int = 0
    column_count: int = 0
    warnings: list[str] | None = None
    errors: list[str] | None = None


def validate_source(source: DataSource, df: pl.DataFrame) -> ValidationResult:
    """Validate a loaded DataFrame against its source definition."""
    warnings = []
    errors = []

    # Check null ratios
    for col in df.columns:
        null_ratio = df[col].null_count() / len(df) if len(df) > 0 else 0
        if null_ratio > 0.5:
            warnings.append(f"Column '{col}' has {null_ratio:.0%} null values")
        if null_ratio == 1.0:
            warnings.append(f"Column '{col}' is entirely null")

    # Check required schema columns exist
    if source.schema:
        for col_name in source.schema:
            if col_name not in df.columns:
                errors.append(f"Expected column '{col_name}' not found in data")

    # Check partition columns exist
    for pcol in source.partition_by:
        if pcol not in df.columns:
            errors.append(f"Partition column '{pcol}' not found in data")

    valid = len(errors) == 0

    result = ValidationResult(
        source_name=source.name,
        valid=valid,
        row_count=len(df),
        column_count=len(df.columns),
        warnings=warnings if warnings else None,
        errors=errors if errors else None,
    )

    if not valid:
        log.error(f"Validation failed for {source.name}: {errors}")
    elif warnings:
        log.warning(f"Validation warnings for {source.name}: {warnings}")

    return result
