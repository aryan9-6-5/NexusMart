"""
NexusMart Dashboard - Interactive Retail Analytics Visualization
Run with: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
import duckdb

# Base paths
BASE_DIR = Path(__file__).parent
GOLD_HM = BASE_DIR / "data" / "gold" / "hm"
GOLD_OLIST = BASE_DIR / "data" / "gold" / "olist"
BRONZE_OLIST = BASE_DIR / "data" / "bronze" / "olist"

# Page configuration
st.set_page_config(
    page_title="NexusMart - Retail Analytics Dashboard",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Title and intro
st.title("🛍️ NexusMart Retail Analytics Dashboard")
st.markdown("""
Interactive analytics built from **H&M (31M+ transactions)** and **Olist Brazilian E-commerce** datasets  
Using medallion architecture, DuckDB, Polars, and simple ML churn prediction
""")

# Tabs for different sections
tab1, tab2, tab3, tab4 = st.tabs([
    "H&M Revenue & Trends",
    "Top Products & Channels",
    "Churn Insights",
    "Olist Delivery & Geo"
])

# Common DuckDB connection for queries if needed
con = duckdb.connect()

with tab1:
    st.subheader("Revenue by Product Group")
    
    if (GOLD_HM / "revenue_by_group.parquet").exists():
        rev_df = pd.read_parquet(GOLD_HM / "revenue_by_group.parquet")
        
        # Bar chart - top groups
        fig_rev = px.bar(
            rev_df.head(12),
            x="product_group_name",
            y="total_revenue",
            color="total_revenue",
            title="Top Product Groups by Total Revenue",
            labels={"total_revenue": "Total Revenue (SEK)", "product_group_name": "Product Group"},
            height=500
        )
        fig_rev.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig_rev, use_container_width=True)
        
        # Quick metrics
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Revenue", f"{rev_df['total_revenue'].sum():,.0f} SEK")
        col2.metric("Average Price", f"{rev_df['avg_price'].mean():.2f} SEK")
        col3.metric("Total Transactions", f"{rev_df['total_transactions'].sum():,}")
    else:
        st.warning("Revenue by group data not found. Run pipeline.py first.")

    st.subheader("Monthly Revenue Trend")
    if (GOLD_HM / "monthly_trends.parquet").exists():
        trend_df = pd.read_parquet(GOLD_HM / "monthly_trends.parquet")
        
        fig_trend = px.line(
            trend_df,
            x="sale_month",
            y="monthly_revenue",
            markers=True,
            title="Monthly Revenue Trend (2018)",
            labels={"monthly_revenue": "Revenue (SEK)", "sale_month": "Month"}
        )
        st.plotly_chart(fig_trend, use_container_width=True)
    else:
        st.warning("Monthly trends data not found.")

with tab2:
    st.subheader("Top 20 Articles by Revenue")
    if (GOLD_HM / "top_articles.parquet").exists():
        top_df = pd.read_parquet(GOLD_HM / "top_articles.parquet")
        st.dataframe(
            top_df.style.format({
                "total_revenue": "{:,.0f}",
                "sales_count": "{:,}"
            }),
            use_container_width=True
        )
    else:
        st.warning("Top articles data not found.")

    st.subheader("Sales Distribution by Channel")
    if (GOLD_HM / "sales_by_channel.parquet").exists():
        channel_df = pd.read_parquet(GOLD_HM / "sales_by_channel.parquet")
        
        fig_channel = px.pie(
            channel_df,
            values="revenue",
            names="sales_channel_id",
            title="Revenue Share by Sales Channel",
            hole=0.4
        )
        st.plotly_chart(fig_channel, use_container_width=True)
    else:
        st.warning("Channel data not found.")

with tab3:
    st.subheader("Customer Churn Insights")
    st.markdown("""
    **Simple Logistic Regression Churn Model**  
    - Features: Frequency, Avg Monetary Value, Age, Club Membership, Fashion News Subscription  
    - Latest model accuracy: ~72% (after fixing data leakage)
    """)
    
    st.info("Model trained successfully in the pipeline. Real-world accuracy typically 70-85% for this type of retail data.")
    
    # Could be extended with feature importance plot, confusion matrix, etc.

with tab4:
    st.subheader("Olist Average Delivery Time by State")
    if (GOLD_OLIST / "delivery_by_state.parquet").exists():
        delivery_df = pd.read_parquet(GOLD_OLIST / "delivery_by_state.parquet")
        
        fig_delivery = px.bar(
            delivery_df.sort_values("avg_delivery_days"),
            x="state",
            y="avg_delivery_days",
            color="order_count",
            title="Average Delivery Days by Brazilian State",
            labels={"avg_delivery_days": "Avg Days", "state": "State"}
        )
        st.plotly_chart(fig_delivery, use_container_width=True)
    else:
        st.warning("Delivery stats not found. Run pipeline.py")

    st.subheader("Customer Geolocation Density (Sample)")
    try:
        geo_df = con.execute(f"""
            SELECT geolocation_lat, geolocation_lng 
            FROM read_parquet('{BRONZE_OLIST}/olist_geolocation_dataset.parquet')
            LIMIT 8000
        """).df()
        
        fig_geo = px.density_mapbox(
            geo_df,
            lat='geolocation_lat',
            lon='geolocation_lng',
            radius=8,
            center=dict(lat=-14.2, lon=-51.9),
            zoom=3,
            mapbox_style="open-street-map",
            title="Customer Density Heatmap - Brazil (sample)"
        )
        st.plotly_chart(fig_geo, use_container_width=True)
    except Exception as e:
        st.error(f"Could not load geolocation data: {e}")

# Footer
st.markdown("---")
st.caption("NexusMart • Built with Polars • DuckDB • Streamlit • January 2026 • Hyderabad, India")

# Sidebar info
with st.sidebar:
    st.header("Controls & Links")
    
    # Manual Pipeline Run Button
    if st.button("🔄 Run Full Pipeline Now", type="primary", use_container_width=True):
        with st.spinner("Running the complete data pipeline... (may take 5–15 minutes)"):
            try:
                # Import and run the pipeline functions directly
                from src.silver_olist import create_olist_silver
                from src.gold_queries import create_gold_queries
                from src.gold_churn import train_churn_model
                from src.gold_recs import create_recommendations
                
                create_olist_silver()
                create_gold_queries()
                train_churn_model()
                create_recommendations()
                
                st.success("Pipeline completed successfully! Refresh dashboard to see latest results.")
                st.balloons()  # fun touch :)
                
            except Exception as e:
                st.error(f"Pipeline failed: {str(e)}")
                st.info("Check terminal for details or make sure all src files exist.")
    
    # Status & Links
    st.markdown("**Pipeline Status:** Last manual run — check console")
    st.markdown("**GitHub Repo:** [Add your link after pushing]")
    st.markdown("**Datasets:**")
    st.markdown("• [H&M Fashion](https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations/data)")
    st.markdown("• [Olist E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)")
    
    st.markdown("---")
    st.caption("Hyderabad, January 2026 • Local Version")
    
    if Path("README.md").exists():
        st.markdown("**GitHub Repo** — [Push your project & add link here]")
    else:
        st.markdown("**GitHub Repo** — Create repo & push project")
    
    st.markdown("**Datasets**")
    st.markdown("• [H&M Personalized Fashion](https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations/data)")
    st.markdown("• [Olist Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)")
    
    st.header("Tech Stack")
    st.markdown("• Polars • DuckDB • Streamlit • Plotly • scikit-learn")