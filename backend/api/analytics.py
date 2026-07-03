"""
Analytics API – serves dashboard data from the Gold layer.
"""

import pandas as pd
from fastapi import APIRouter, HTTPException
from backend.config import get_settings
from backend.utils.db import get_connection

router = APIRouter(prefix="/api", tags=["Analytics"])


@router.get("/healthz")
@router.get("/status")
def get_status():
    """Backend health check."""
    settings = get_settings()
    datasets_ready = (settings.GOLD_HM / "revenue_by_group.parquet").exists()
    return {
        "status": "online",
        "datasets_ready": datasets_ready,
        "database_type": "DuckDB + Parquet",
    }


@router.get("/metrics")
def get_metrics():
    """Top-level KPI metrics for the dashboard."""
    settings = get_settings()
    rev_path = settings.GOLD_HM / "revenue_by_group.parquet"

    if not rev_path.exists():
        raise HTTPException(status_code=404, detail="Gold datasets not generated. Run the pipeline.")

    rev_df = pd.read_parquet(rev_path)
    total_revenue = int(rev_df["total_revenue"].sum())
    total_transactions = int(rev_df["total_transactions"].sum())
    avg_price = float(rev_df["avg_price"].mean())

    # Olist delivery metrics
    delivery_path = settings.GOLD_OLIST / "delivery_by_state.parquet"
    avg_delivery = 12.5
    if delivery_path.exists():
        del_df = pd.read_parquet(delivery_path)
        avg_delivery = float(del_df["avg_delivery_days"].mean())

    return {
        "hm_total_revenue_sek": total_revenue,
        "hm_total_transactions": total_transactions,
        "hm_avg_price_sek": round(avg_price, 2),
        "olist_avg_delivery_days": round(avg_delivery, 1),
    }


@router.get("/revenue-by-group")
def get_revenue_by_group():
    """Revenue by product group."""
    settings = get_settings()
    path = settings.GOLD_HM / "revenue_by_group.parquet"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Data not found")

    df = pd.read_parquet(path)
    df = df.rename(columns={"product_group_name": "group_name", "total_revenue": "revenue"})
    total = df["revenue"].sum()
    df["percentage"] = round((df["revenue"] / total) * 100, 1)
    return df.head(15).to_dict(orient="records")


@router.get("/monthly-trends")
def get_monthly_trends():
    """Monthly revenue trends."""
    settings = get_settings()
    path = settings.GOLD_HM / "monthly_trends.parquet"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Data not found")

    df = pd.read_parquet(path)
    df = df.sort_values(by=["sale_year", "sale_month"])
    months_map = {1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
                  7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec"}
    df["month"] = df["sale_month"].map(months_map)
    df = df.rename(columns={"monthly_revenue": "revenue", "monthly_transactions": "transactions"})
    return df.to_dict(orient="records")


@router.get("/top-articles")
def get_top_articles():
    """Top 20 best-selling articles."""
    settings = get_settings()
    path = settings.GOLD_HM / "top_articles.parquet"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Data not found")

    df = pd.read_parquet(path)
    df = df.rename(columns={"product_group_name": "product_group", "total_revenue": "revenue"})
    df["article_id"] = df["article_id"].astype(str)
    df["product_group"] = df["product_group"].fillna("Unknown")
    df["index_name"] = df["index_name"].fillna("Unknown")
    return df.to_dict(orient="records")


@router.get("/sales-by-channel")
def get_sales_by_channel():
    """Sales channel breakdown."""
    settings = get_settings()
    path = settings.GOLD_HM / "sales_by_channel.parquet"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Data not found")

    df = pd.read_parquet(path)
    channel_map = {1: "Online Store", 2: "Retail Outlet"}
    df["channel_name"] = df["sales_channel_id"].map(channel_map).fillna("Other")
    total = df["revenue"].sum()
    df["percentage"] = round((df["revenue"] / total) * 100, 1)
    df["transaction_count"] = df["transactions"]
    return df.to_dict(orient="records")


@router.get("/delivery-by-state")
def get_delivery_by_state():
    """Delivery performance by Brazilian state."""
    settings = get_settings()
    path = settings.GOLD_OLIST / "delivery_by_state.parquet"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Data not found")

    # Brazilian state names
    state_names = {
        "AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas",
        "BA": "Bahia", "CE": "Ceará", "DF": "Distrito Federal", "ES": "Espírito Santo",
        "GO": "Goiás", "MA": "Maranhão", "MT": "Mato Grosso", "MS": "Mato Grosso do Sul",
        "MG": "Minas Gerais", "PA": "Pará", "PB": "Paraíba", "PR": "Paraná",
        "PE": "Pernambuco", "PI": "Piauí", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte",
        "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima", "SC": "Santa Catarina",
        "SP": "São Paulo", "SE": "Sergipe", "TO": "Tocantins",
    }

    df = pd.read_parquet(path)
    df = df.sort_values(by="avg_delivery_days")
    df["state_name"] = df["state"].map(state_names).fillna("")
    return df.to_dict(orient="records")


@router.get("/geolocation")
def get_geolocation_sample():
    """Customer lat/lng coordinates for map visualization."""
    settings = get_settings()

    # Try multiple paths for backward compatibility
    geo_paths = [
        settings.BRONZE_OLIST / "olist_geolocation.parquet",
        settings.BRONZE_OLIST / "olist_geolocation_dataset.parquet",
    ]

    geo_parquet = None
    for p in geo_paths:
        if p.exists():
            geo_parquet = p
            break

    if not geo_parquet:
        raise HTTPException(status_code=404, detail="Geolocation data not found")

    with get_connection() as con:
        df = con.execute(f"""
            SELECT geolocation_lat as lat, geolocation_lng as lng
            FROM read_parquet('{geo_parquet}')
            LIMIT 2000
        """).df()

    return df.to_dict(orient="records")
