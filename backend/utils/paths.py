"""
Path resolution helpers.
"""

from pathlib import Path
from backend.config import get_settings


def resolve_data_path(*parts: str) -> Path:
    """Resolve a path relative to the data directory."""
    return get_settings().DATA_DIR.joinpath(*parts)


def ensure_parent(path: Path) -> Path:
    """Ensure the parent directory of a path exists."""
    path.parent.mkdir(parents=True, exist_ok=True)
    return path
