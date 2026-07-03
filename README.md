# 🛒 NexusMart – Dynamic Mouldable Retail Analytics Lakehouse

**NexusMart v2** is an end-to-end, fully configurable Data Engineering and Machine Learning Lakehouse template. It allows you to register **any dataset**, write declarative SQL transformations, dynamically explore data, and build custom pinned visualizations inside a premium React dashboard.

---

## 🏛️ Lakehouse Architecture

NexusMart implements a modern medallion Lakehouse pattern powered by **Polars** (ingestion), **DuckDB** (vectorized SQL engine), **FastAPI** (backend service), and **React** (frontend workspace).

```
┌────────────────────────────────────────────────────────┐
│                   MEDALLION DATA FLOW                  │
├────────────────────────────────────────────────────────┤
│                                                        │
│  RAW DATA (CSV / JSON / Parquet)                       │
│  └── Defined in sources.yaml -> Ingested dynamically   │
│                          ↓                             │
│  BRONZE (Raw Parquet Tables)                           │
│  └── Strongly-typed, ZSTD compressed, partitioned      │
│                          ↓                             │
│  SILVER (Cleaned & Joined)                             │
│  └── Built via transformations/silver/*.sql            │
│                          ↓                             │
│  GOLD (Analytical aggregates)                          │
│  └── Built via transformations/gold/*.sql              │
│                          ↓                             │
│  AUTO-DISCOVERY QUERY ENGINE (DuckDB)                  │
│  └── Automatically registers Parquet files as views    │
│                          ↓                             │
│  FASTAPI BACKEND -> REACT DYNAMIC WORKSPACE EXPLORER   │
│                                                        │
└────────────────────────────────────────────────────────┘
```

### 1. Ingestion Layer (`sources.yaml`)
Register any custom dataset by defining its properties in `sources.yaml`:
```yaml
sources:
  my_sales_data:
    type: csv
    path: data/raw/custom/sales.csv
    description: "Company sales transactions"
    schema:
      order_id: uint32
      order_date: date
    partition_by:
      - order_date
```

### 2. Auto-Discovery Database (`backend/utils/db.py`)
No database schema definition is required! When you connect to DuckDB:
* It scans `data/bronze`, `data/silver`, and `data/gold` directories.
* Automatically creates view layers: `[medallion_layer]_[dataset_group]_[table_name]` (e.g., `silver_hm_sales_fact`).
* Creates short aliases (e.g., `sales_fact`) if there are no naming conflicts.

### 3. Declarative Transformations (`transformations/`)
Perform ETL using pure SQL. Place SQL files in:
* `transformations/silver/` for schema cleaning, deduplication, and joins.
* `transformations/gold/` for analytical rollups and aggregates.
The Python pipeline substitutes paths automatically using braces (e.g., `{silver_hm}`, `{bronze_olist}`).

---

## 🚀 Quick Start

### Prerequisites
* Python 3.10+
* Node.js & npm (v18+)
* `pnpm` package manager (installed globally via `npm install -g pnpm`)

### Backend Setup
1. **Initialize virtual environment & install dependencies**:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. **Run the ETL & ML Pipeline**:
   ```bash
   # Run Gold aggregations and ML models (Default)
   python pipeline.py
   
   # Run full ingestion from raw datasets (Bronze -> Silver -> Gold)
   python pipeline.py --full
   ```
3. **Start FastAPI Backend**:
   ```bash
   python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
   ```
   Interactive Swagger docs are served at `http://localhost:8000/docs`.

### Frontend Setup
1. **Navigate to the frontend directory**:
   ```bash
   cd frontend
   ```
2. **Install workspace dependencies**:
   ```bash
   pnpm install
   ```
3. **Run the development server**:
   ```bash
   cd artifacts/nexusmart
   pnpm run dev
   ```
   Open `http://localhost:5173` in your browser.

---

## 📊 Workspace Features

### 🔍 Lakehouse Explorer
* Browse all auto-discovered tables in your medallion layers.
* Inspect columns, types, and row counts.
* Write custom SQL queries in the interactive editor and preview data grids.
* Build custom visualizations (Bar, Line, Area, Pie) and pin them directly to your main Dashboard.

### 🤖 Model Registry & Drift Monitor
* Tracks machine learning run history.
* Saves accuracy, precision, recall, f1-score, and training row volumes for every version.
* Computes baseline comparisons and triggers alerts if model performance drifts beyond thresholds.

---

## 📂 Project Structure

```
nexusmart-retail/
├── backend/
│   ├── api/                     # FastAPI route routers (analytics, db, ingestion, ml, pipeline)
│   ├── ingestion/               # Dynamic CSV/Parquet loader and validators
│   ├── pipeline/                # SQL transformation execution orchestrator
│   ├── ml/                      # ML training registry and performance drift monitors
│   ├── utils/                   # Reusable connection pool & auto-discovery views
│   └── main.py                  # API entry point
│
├── transformations/             # Declarative SQL transformations folder
│   ├── silver/                  # SQL files for Silver layer
│   └── gold/                    # SQL files for Gold layer
│
├── frontend/                    # React workspace
│   ├── artifacts/nexusmart      # Vite project containing views & dashboards
│   └── lib/api-client-react     # Shared API client library
│
├── data/                        # Lakehouse data directory (gitignored)
├── sources.yaml                 # Central YAML data source configuration
├── pipeline.py                  # Thin pipeline orchestration CLI wrapper
└── requirements.txt             # Python dependencies
```