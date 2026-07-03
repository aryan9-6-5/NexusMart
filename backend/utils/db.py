"""
DuckDB connection management.
Provides a reusable connection factory to eliminate scattered duckdb.connect() calls.
"""

import duckdb
from contextlib import contextmanager
from typing import Generator


import duckdb
from contextlib import contextmanager
from typing import Generator
from backend.config import get_settings
from backend.utils.logger import get_logger

log = get_logger("utils.db")


def discover_and_register_views(con: duckdb.DuckDBPyConnection) -> None:
    """
    Scans data/bronze, data/silver, and data/gold to auto-register
    all Parquet files/folders as DuckDB views.
    Creates both fully-qualified views (e.g. silver_hm_sales_fact)
    and short aliases (e.g. sales_fact) for convenience.
    """
    settings = get_settings()
    registered_aliases = set()

    for layer in ["bronze", "silver", "gold"]:
        layer_dir = settings.DATA_DIR / layer
        if not layer_dir.exists():
            continue

        for group_dir in layer_dir.iterdir():
            if not group_dir.is_dir():
                continue

            for item in group_dir.iterdir():
                is_parquet_file = item.is_file() and item.suffix == ".parquet"
                is_partitioned_dir = item.is_dir() and (item.suffix == ".parquet" or len(list(item.glob("**/*.parquet"))) > 0)

                if is_parquet_file or is_partitioned_dir:
                    base_name = item.name.replace(".parquet", "").replace("-", "_")
                    
                    # FQDN: e.g. silver_hm_sales_fact
                    fq_name = f"{layer}_{group_dir.name}_{base_name}"
                    
                    path_str = item.as_posix()
                    if is_partitioned_dir:
                        path_str = f"{path_str}/**/*.parquet"

                    try:
                        # Register fully qualified view
                        con.execute(f"CREATE OR REPLACE VIEW {fq_name} AS SELECT * FROM read_parquet('{path_str}')")
                        
                        # Register short alias if not already taken (prioritize gold -> silver -> bronze)
                        alias_name = base_name
                        if alias_name not in registered_aliases:
                            con.execute(f"CREATE OR REPLACE VIEW {alias_name} AS SELECT * FROM {fq_name}")
                            registered_aliases.add(alias_name)
                    except Exception as e:
                        log.debug(f"Failed to register view {fq_name}: {e}")


@contextmanager
def get_connection() -> Generator[duckdb.DuckDBPyConnection, None, None]:
    """Context manager for DuckDB connections. Auto-discovers views on connect."""
    con = duckdb.connect()
    try:
        discover_and_register_views(con)
        yield con
    finally:
        con.close()


def execute_query(query: str, params: list | None = None) -> list[dict]:
    """Execute a query and return results as list of dicts."""
    with get_connection() as con:
        if params:
            result = con.execute(query, params)
        else:
            result = con.execute(query)
        
        if result.description is None:
            return []
            
        columns = [desc[0] for desc in result.description]
        return [dict(zip(columns, row)) for row in result.fetchall()]

