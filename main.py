import time
import sys
from pathlib import Path

# Ensure the project root is in PYTHONPATH when executed from the root
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

from src.ingest import ingest_carts
from src.transform import transform_carts
from src.load import load_cart_items


def run_pipeline() -> None:
    """
    Executes the three medallion stages in order:
    1. Ingest (Bronze)
    2. Transform (Silver)
    3. Load (Gold)
    Logs each step with clear ASCII markers and reports total runtime.
    """
    start_time = time.time()

    print("[STEP] 1️⃣  Ingesting raw carts → data/bronze/carts_raw.json")
    ingest_carts()
    print("[STEP] ✅ Ingest completed\n")

    print("[STEP] 2️⃣  Transforming to line‑item parquet → data/silver/cart_items.parquet")
    transform_carts()
    print("[STEP] ✅ Transform completed\n")

    print("[STEP] 3️⃣  Loading into PostgreSQL and building Gold view")
    load_cart_items()
    print("[STEP] ✅ Load completed\n")

    elapsed = time.time() - start_time
    print(f"[DONE] Pipeline finished in {elapsed:.2f} seconds")


if __name__ == "__main__":
    run_pipeline()
