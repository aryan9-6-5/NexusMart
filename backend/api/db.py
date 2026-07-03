"""
Dynamic Database Explorer & Query API.
Enables query exploration, schema browsing, and custom widget saving.
"""

import json
from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.utils.db import get_connection, execute_query
from backend.config import get_settings

router = APIRouter(prefix="/api/db", tags=["Database Explorer"])


class QueryRequest(BaseModel):
    sql: str


class WidgetSchema(BaseModel):
    id: str | None = None
    title: str
    query: str
    chart_type: str  # bar, line, pie, area, table
    x_axis: str | None = None
    y_axis: str | None = None


def _get_widgets_file() -> Path:
    settings = get_settings()
    path = settings.DATA_DIR / "dashboard_widgets.json"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump([], f)
    return path


@router.get("/tables")
def list_tables():
    """List all auto-discovered tables/views available in DuckDB."""
    with get_connection() as con:
        # Query duckdb catalog
        res = con.execute("""
            SELECT table_name, table_schema, 
                   CASE WHEN table_name LIKE 'bronze_%' THEN 'bronze'
                        WHEN table_name LIKE 'silver_%' THEN 'silver'
                        WHEN table_name LIKE 'gold_%' THEN 'gold'
                        ELSE 'alias' END as layer
            FROM information_schema.tables
            WHERE table_schema = 'main'
            ORDER BY layer, table_name
        """).fetchall()
        
        tables = []
        for r in res:
            tname = r[0]
            # Get row count estimation
            try:
                count_res = con.execute(f"SELECT COUNT(*) FROM {tname}").fetchone()
                row_count = count_res[0] if count_res else 0
            except Exception:
                row_count = 0
                
            tables.append({
                "table_name": tname,
                "layer": r[2],
                "row_count": row_count
            })
        return tables


@router.get("/schema/{table_name}")
def get_schema(table_name: str):
    """Get columns and types for a table/view."""
    with get_connection() as con:
        try:
            res = con.execute(f"DESCRIBE {table_name}").fetchall()
            return [
                {
                    "column_name": r[0],
                    "column_type": r[1],
                    "null": r[2],
                    "key": r[3],
                    "default": r[4],
                    "extra": r[5]
                }
                for r in res
            ]
        except Exception as e:
            raise HTTPException(status_code=404, detail=f"Table '{table_name}' not found: {str(e)}")


@router.get("/preview/{table_name}")
def get_preview(table_name: str, limit: int = 100):
    """Retrieve sample rows from a table."""
    try:
        data = execute_query(f"SELECT * FROM {table_name} LIMIT {limit}")
        return data
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/query")
def run_query(req: QueryRequest):
    """Execute arbitrary SQL query against the Lakehouse views."""
    # Restrict modifying queries for basic safety
    cleaned_sql = req.sql.strip().lower()
    forbidden = ["drop", "delete", "insert", "update", "alter", "truncate", "create table", "copy"]
    if any(f in cleaned_sql for f in forbidden):
        raise HTTPException(status_code=400, detail="Only SELECT queries are allowed for security reasons.")
        
    try:
        data = execute_query(req.sql)
        return data
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"SQL Error: {str(e)}")


@router.get("/widgets")
def get_widgets():
    """List all saved custom dashboard widgets."""
    path = _get_widgets_file()
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


@router.post("/widgets")
def save_widget(widget: WidgetSchema):
    """Create or update a dashboard widget."""
    path = _get_widgets_file()
    with open(path, "r", encoding="utf-8") as f:
        widgets = json.load(f)
        
    w_dict = widget.model_dump()
    if not w_dict.get("id"):
        w_dict["id"] = f"widget_{len(widgets) + 1}"
        widgets.append(w_dict)
    else:
        # Update existing
        for i, w in enumerate(widgets):
            if w["id"] == w_dict["id"]:
                widgets[i] = w_dict
                break
        else:
            widgets.append(w_dict)
            
    with open(path, "w", encoding="utf-8") as f:
        json.dump(widgets, f, indent=2)
        
    return w_dict


@router.delete("/widgets/{widget_id}")
def delete_widget(widget_id: str):
    """Delete a dashboard widget."""
    path = _get_widgets_file()
    with open(path, "r", encoding="utf-8") as f:
        widgets = json.load(f)
        
    filtered = [w for w in widgets if w["id"] != widget_id]
    
    with open(path, "w", encoding="utf-8") as f:
        json.dump(filtered, f, indent=2)
        
    return {"status": "deleted"}
