"""
Data Source Registry – reads sources.yaml and provides typed DataSource objects.
"""

from __future__ import annotations
import yaml
from pathlib import Path
from dataclasses import dataclass, field
from backend.config import get_settings
from backend.utils.logger import get_logger

log = get_logger("ingestion.registry")


@dataclass
class DataSource:
    """Represents a single data source definition from sources.yaml."""
    name: str
    type: str  # csv, parquet, json
    path: Path
    description: str = ""
    schema: dict[str, str] = field(default_factory=dict)
    partition_by: list[str] = field(default_factory=list)
    compression: str = "zstd"

    @property
    def exists(self) -> bool:
        return self.path.exists()

    @property
    def bronze_path(self) -> Path:
        """Target path in the bronze layer."""
        settings = get_settings()
        # Determine dataset group from the source name prefix
        if self.name.startswith("hm_"):
            base = settings.BRONZE_HM
        elif self.name.startswith("olist_"):
            base = settings.BRONZE_OLIST
        else:
            base = settings.BRONZE_DIR / "custom"
            base.mkdir(parents=True, exist_ok=True)

        if self.partition_by:
            return base / self.name
        return base / f"{self.name}.parquet"

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "type": self.type,
            "path": str(self.path),
            "description": self.description,
            "exists": self.exists,
            "schema": self.schema,
            "partition_by": self.partition_by,
            "compression": self.compression,
            "bronze_path": str(self.bronze_path),
        }


class SourceRegistry:
    """Reads and manages data source definitions from sources.yaml."""

    def __init__(self, config_path: Path | None = None):
        self.config_path = config_path or get_settings().SOURCES_FILE
        self._sources: dict[str, DataSource] = {}
        self._load()

    def _load(self) -> None:
        """Parse the YAML file and build DataSource objects."""
        if not self.config_path.exists():
            log.warning(f"Sources file not found: {self.config_path}")
            return

        with open(self.config_path, "r", encoding="utf-8") as f:
            raw = yaml.safe_load(f)

        if not raw or "sources" not in raw:
            log.warning("No sources defined in sources.yaml")
            return

        base_dir = get_settings().BASE_DIR

        for name, cfg in raw["sources"].items():
            source = DataSource(
                name=name,
                type=cfg.get("type", "csv"),
                path=base_dir / cfg["path"],
                description=cfg.get("description", ""),
                schema=cfg.get("schema", {}),
                partition_by=cfg.get("partition_by", []),
                compression=cfg.get("compression", "zstd"),
            )
            self._sources[name] = source

        log.info(f"Loaded {len(self._sources)} data sources from {self.config_path}")

    def reload(self) -> None:
        """Reload from disk."""
        self._sources.clear()
        self._load()

    def get(self, name: str) -> DataSource | None:
        return self._sources.get(name)

    def list_all(self) -> list[DataSource]:
        return list(self._sources.values())

    def list_available(self) -> list[DataSource]:
        """Only sources whose raw files actually exist."""
        return [s for s in self._sources.values() if s.exists]

    def list_missing(self) -> list[DataSource]:
        """Sources whose raw files are missing."""
        return [s for s in self._sources.values() if not s.exists]

    def add_source(self, name: str, config: dict) -> DataSource:
        """Add a new source dynamically and persist to YAML."""
        base_dir = get_settings().BASE_DIR

        source = DataSource(
            name=name,
            type=config.get("type", "csv"),
            path=base_dir / config["path"],
            description=config.get("description", ""),
            schema=config.get("schema", {}),
            partition_by=config.get("partition_by", []),
            compression=config.get("compression", "zstd"),
        )
        self._sources[name] = source

        # Persist to YAML
        with open(self.config_path, "r", encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {"sources": {}}
        raw["sources"][name] = config
        with open(self.config_path, "w", encoding="utf-8") as f:
            yaml.dump(raw, f, default_flow_style=False, sort_keys=False)

        log.info(f"Added new data source: {name}")
        return source
