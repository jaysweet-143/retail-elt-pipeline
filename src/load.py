import os
from pathlib import Path

import duckdb
import pandas as pd
from dotenv import load_dotenv
import psycopg


def load_cart_items() -> None:
    """
    Stage 3 of the medallion pipeline.

    * Loads DATABASE_URL from a .env file.
    * Connects to PostgreSQL via psycopg.
    * Ensures the silver_cart_items table exists with a composite primary key.
    * Reads the Parquet file produced by the transform stage using DuckDB.
    * Deduplicates rows on (cart_id, product_id).
    * Performs an idempotent UPSERT (ON CONFLICT DO UPDATE) for each row.
    * Creates or replaces a Gold view summarising spend per user.
    * Prints a plain‑ASCII confirmation with the number of rows loaded.
    """
    # Load environment variables from .env
    load_dotenv()
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL not set in environment")

    # --------------------------------------------------------------------- #
    # 1️⃣  Ensure the target table exists in PostgreSQL
    # --------------------------------------------------------------------- #
    create_table_sql = """
        CREATE TABLE IF NOT EXISTS silver_cart_items (
            cart_id               INT,
            user_id               INT,
            product_id            INT,
            title                 TEXT,
            price                 NUMERIC(10,2),
            quantity              INT,
            discount_percentage   NUMERIC(5,2),
            discounted_total      NUMERIC(12,2),
            ingested_at           TIMESTAMPTZ,
            PRIMARY KEY (cart_id, product_id)
        );
    """

    # --------------------------------------------------------------------- #
    # 2️⃣  Read the silver Parquet file with DuckDB
    # --------------------------------------------------------------------- #
    parquet_path = Path("data/silver/cart_items.parquet")
    if not parquet_path.is_file():
        raise FileNotFoundError(f"Parquet file not found: {parquet_path}")

    duck_con = duckdb.connect()
    df: pd.DataFrame = duck_con.execute(
        f"SELECT * FROM '{parquet_path}'"
    ).df()

    # --------------------------------------------------------------------- #
    # 3️⃣  Deduplicate on the composite key
    # --------------------------------------------------------------------- #
    df = df.drop_duplicates(subset=["cart_id", "product_id"])

    # --------------------------------------------------------------------- #
    # 4️⃣  Prepare rows for UPSERT
    # --------------------------------------------------------------------- #
    rows = [
        (
            int(row.cart_id),
            int(row.user_id) if not pd.isna(row.user_id) else None,
            int(row.product_id),
            row.title,
            float(row.price) if not pd.isna(row.price) else None,
            int(row.quantity) if not pd.isna(row.quantity) else None,
            float(row.discount_percentage) if not pd.isna(row.discount_percentage) else None,
            float(row.discounted_total) if not pd.isna(row.discounted_total) else None,
            row.ingested_at,
        )
        for row in df.itertuples(index=False)
    ]

    upsert_sql = """
        INSERT INTO silver_cart_items (
            cart_id,
            user_id,
            product_id,
            title,
            price,
            quantity,
            discount_percentage,
            discounted_total,
            ingested_at
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (cart_id, product_id) DO UPDATE SET
            user_id = EXCLUDED.user_id,
            title = EXCLUDED.title,
            price = EXCLUDED.price,
            quantity = EXCLUDED.quantity,
            discount_percentage = EXCLUDED.discount_percentage,
            discounted_total = EXCLUDED.discounted_total,
            ingested_at = EXCLUDED.ingested_at;
    """

    # --------------------------------------------------------------------- #
    # 5️⃣  Execute UPSERTs and create Gold view in PostgreSQL
    # --------------------------------------------------------------------- #
    view_sql = """
        CREATE OR REPLACE VIEW gold_user_spend_summary AS
        SELECT
            user_id,
            COUNT(DISTINCT cart_id)          AS total_carts,
            COUNT(*)                         AS total_line_items,
            SUM(price * quantity)            AS gross_spend,
            SUM(discounted_total)            AS net_discounted_spend
        FROM silver_cart_items
        GROUP BY user_id;
    """

    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            # Ensure table exists
            cur.execute(create_table_sql)
            conn.commit()

            # Perform the UPSERT for all rows
            cur.executemany(upsert_sql, rows)
            conn.commit()

            # Create or replace the Gold view
            cur.execute(view_sql)
            conn.commit()

    # --------------------------------------------------------------------- #
    # 6️⃣  Confirmation output
    # --------------------------------------------------------------------- #
    print(f"[OK] {len(rows)} rows loaded")


if __name__ == "__main__":
    load_cart_items()
