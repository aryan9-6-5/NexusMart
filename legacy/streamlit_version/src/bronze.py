"""
Phase 1 - Bronze layer
Convert raw CSVs → partitioned Parquet files
Compatible with Polars 0.20.31
"""

from pathlib import Path
import polars as pl

BASE = Path(__file__).parent.parent
RAW = BASE / "data" / "raw"
BRONZE = BASE / "data" / "bronze"

def convert_hm():
    hm_raw = RAW / "hm"
    hm_bronze = BRONZE / "hm"
    hm_bronze.mkdir(parents=True, exist_ok=True)

    trans_path = hm_raw / "transactions_train.csv"
    if not trans_path.exists():
        print("H&M transactions_train.csv not found → skipping H&M conversion")
        return

    print("Reading H&M transactions (may take 2–10 minutes)...")
    print("Memory usage will peak around 6–9 GB — close other programs if needed.")

    df = pl.read_csv(
        trans_path,
        try_parse_dates=True,
        schema_overrides={
            "article_id": pl.UInt32,
            "sales_channel_id": pl.UInt8,
            "t_dat": pl.Date
        },
        low_memory=False
    )

    print(f"Loaded {len(df):,} rows. Now writing partitioned Parquet...")

    # ── This is the correct method for Polars 0.20.31 ─────────────────────────
    output_folder = hm_bronze / "transactions"

    df.write_parquet(
        output_folder,
        compression="zstd",
        row_group_size=1_000_000,
        partition_by=["t_dat"]
    )



    # ─────────────────────────────────────────────────────────────────────────

    print(f"H&M transactions successfully partitioned into: {output_folder}")
    print("You should now see many folders like: t_dat=2018-09-20/")

    # Smaller dimension tables
    for file in ["articles.csv", "customers.csv"]:
        path = hm_raw / file
        if path.exists():
            print(f"Converting {file}...")
            pl.read_csv(
                path,
                infer_schema_length=100_000,
                try_parse_dates=True
            ).write_parquet(
                hm_bronze / f"{file.replace('.csv', '')}.parquet",
                compression="zstd"
            )


def convert_olist():
    olist_raw = RAW / "olist"
    olist_bronze = BRONZE / "olist"
    olist_bronze.mkdir(parents=True, exist_ok=True)

    # Explicit list - avoids glob issues on Windows
    olist_files = [
        "olist_orders_dataset.csv",
        "olist_order_items_dataset.csv",
        "olist_customers_dataset.csv",
        "olist_geolocation_dataset.csv",
        "olist_order_payments_dataset.csv",
        "olist_order_reviews_dataset.csv",
        "olist_products_dataset.csv",
        "olist_sellers_dataset.csv",
        "product_category_name_translation.csv"
    ]

    print("\nConverting Olist files (explicit list)...")
    for fname in olist_files:
        input_path = olist_raw / fname
        if not input_path.exists():
            print(f"  ✗ Missing: {fname}")
            continue

        out_name = fname.replace(".csv", ".parquet")
        print(f"  ✓ Converting: {fname} → {out_name}")
        try:
            df = pl.read_csv(
                input_path,
                infer_schema_length=100_000,
                try_parse_dates=True
            )
            df.write_parquet(
                olist_bronze / out_name,
                compression="zstd"
            )
            print(f"     Success - {len(df):,} rows")
        except Exception as e:
            print(f"     Failed: {e}")


if __name__ == "__main__":
    print("="*90)
    print("BRONZE LAYER CONVERSION – NexusMart Retail Analytics")
    print(f"Polars version: {pl.__version__}")
    print("="*90)
    
    convert_hm()
    convert_olist()
    
    print("\n" + "="*60)
    print("DONE! Next steps:")
    print("1. Check data/bronze/hm/transactions/ → should have many date folders")
    print("2. If successful → we can start building the silver layer")
    print("="*60)