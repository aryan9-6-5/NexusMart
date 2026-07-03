"""
Data Ingestion API – manage data sources and trigger ingestion.
"""

import os
from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.ingestion.registry import SourceRegistry
from backend.ingestion.loader import ingest_source
from backend.config import get_settings

router = APIRouter(prefix="/api", tags=["Data Ingestion"])


class AddSourceRequest(BaseModel):
    type: str = "csv"
    path: str
    description: str = ""
    schema: dict[str, str] = {}
    partition_by: list[str] = []
    compression: str = "zstd"


class IngestDirectoryRequest(BaseModel):
    directory_path: str


@router.get("/sources")
def list_sources():
    """List all registered data sources."""
    registry = SourceRegistry()
    return [s.to_dict() for s in registry.list_all()]


@router.get("/sources/{name}")
def get_source(name: str):
    """Get details of a specific data source."""
    registry = SourceRegistry()
    source = registry.get(name)
    if not source:
        raise HTTPException(status_code=404, detail=f"Source '{name}' not found")
    return source.to_dict()


@router.post("/sources/{name}")
def add_source(name: str, req: AddSourceRequest):
    """Add a new data source to sources.yaml."""
    registry = SourceRegistry()
    if registry.get(name):
        raise HTTPException(status_code=409, detail=f"Source '{name}' already exists")

    config = {
        "type": req.type,
        "path": req.path,
        "description": req.description,
    }
    if req.schema:
        config["schema"] = req.schema
    if req.partition_by:
        config["partition_by"] = req.partition_by
    if req.compression != "zstd":
        config["compression"] = req.compression

    source = registry.add_source(name, config)
    return {"status": "created", "source": source.to_dict()}


@router.post("/ingest/directory")
def ingest_directory(req: IngestDirectoryRequest):
    """
    Scans a directory path on the local filesystem, 
    registers all found CSV, Parquet, and JSON files, 
    and ingests them to the Bronze layer dynamically.
    """
    dir_path = Path(req.directory_path)
    if not dir_path.exists() or not dir_path.is_dir():
        raise HTTPException(
            status_code=400, 
            detail=f"Directory path does not exist or is not a folder: {req.directory_path}"
        )
        
    registry = SourceRegistry()
    supported_extensions = {".csv", ".parquet", ".json"}
    ingested_results = []
    
    for root, _, files in os.walk(dir_path):
        for file in files:
            file_path = Path(root) / file
            if file_path.suffix.lower() in supported_extensions:
                source_name = file_path.stem.lower().replace("-", "_").replace(" ", "_")
                
                # Check if already exists, if not register it
                source = registry.get(source_name)
                if not source:
                    try:
                        relative_path = file_path.relative_to(get_settings().BASE_DIR)
                        path_str = relative_path.as_posix()
                    except ValueError:
                        path_str = file_path.as_posix()
                        
                    config = {
                        "type": file_path.suffix[1:].lower(),
                        "path": path_str,
                        "description": f"Auto-ingested from {file_path.name}",
                    }
                    source = registry.add_source(source_name, config)
                
                if source.exists:
                    result = ingest_source(source)
                    ingested_results.append({
                        "source_name": source_name,
                        "success": result.success,
                        "rows": result.rows,
                        "error": result.error
                    })
                    
    return {
        "status": "success",
        "ingested": ingested_results
    }


@router.post("/ingest/{source_name}")
def trigger_ingest(source_name: str):
    """Trigger ingestion for a specific data source."""
    registry = SourceRegistry()
    source = registry.get(source_name)

    if not source:
        raise HTTPException(status_code=404, detail=f"Source '{source_name}' not found")
    if not source.exists:
        raise HTTPException(status_code=404, detail=f"Source file not found: {source.path}")

    result = ingest_source(source)

    if result.success:
        return {
            "status": "success",
            "rows": result.rows,
            "output_path": result.output_path,
            "duration_seconds": result.duration_seconds,
        }
    else:
        raise HTTPException(status_code=500, detail=result.error)
