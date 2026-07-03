"""
NexusMart CLI Pipeline Runner
Thin wrapper that invokes the backend pipeline orchestrator.

Usage:
    python pipeline.py            # Run gold + ML stages only (default)
    python pipeline.py --full     # Run full pipeline including bronze/silver
"""

import sys


def main():
    from backend.pipeline.orchestrator import get_orchestrator
    from backend.pipeline.bronze import run_bronze
    from backend.pipeline.silver import run_silver
    from backend.pipeline.gold import run_gold
    from backend.ml.churn import train_churn_model
    from backend.ml.recommendations import create_recommendations

    full = "--full" in sys.argv

    print("\n" + "=" * 70)
    print("  NexusMart Pipeline v2.0")
    print("=" * 70 + "\n")

    orchestrator = get_orchestrator()

    if full:
        stages = [
            ("Bronze Layer (Ingest Raw Data)", run_bronze),
            ("Silver Layer (Clean & Enrich)", run_silver),
            ("Gold Layer (Analytics Aggregations)", run_gold),
            ("ML: Train Churn Model", train_churn_model),
            ("ML: Build Recommendations", create_recommendations),
        ]
    else:
        stages = [
            ("Gold Layer (Analytics Aggregations)", run_gold),
            ("ML: Train Churn Model", train_churn_model),
            ("ML: Build Recommendations", create_recommendations),
        ]

    result = orchestrator.run(stages)

    print("\n" + "=" * 70)
    if result.status == "success":
        print(f"  Pipeline completed in {result.elapsed_seconds}s")
        print("  Next: uvicorn backend.main:app --reload")
    else:
        print(f"  Pipeline failed: {result.error}")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()