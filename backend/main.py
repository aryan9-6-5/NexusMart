"""
NexusMart FastAPI Backend – Enterprise Retail Analytics API
Run with: uvicorn backend.main:app --reload
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.config import get_settings
from backend.api import analytics, ml, pipeline, ingestion, db

settings = get_settings()

app = FastAPI(
    title="NexusMart API",
    description="Enterprise Retail Analytics Lakehouse – "
                "31M+ transactions, ML churn prediction, configurable data ingestion",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS – allow the React frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register all route modules
app.include_router(analytics.router)
app.include_router(ml.router)
app.include_router(pipeline.router)
app.include_router(ingestion.router)
app.include_router(db.router)


@app.get("/")
def root():
    return {
        "name": "NexusMart API",
        "version": "2.0.0",
        "docs": "/docs",
        "status": "/api/status",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.API_RELOAD,
    )
