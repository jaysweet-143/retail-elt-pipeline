import duckdb
from pathlib import Path

def transform_carts() -> None:
    """
    Stage 2 of the medallion pipeline.

    Reads the raw bronze JSON file, unnests the nested ``products`` array
    into a flat line‑item table, filters out invalid rows, adds an
    ingestion timestamp (taken from the source cart), and writes the
    result as a Parquet file to the silver layer.
    """
    # Ensure the output directory exists
    Path("data/silver").mkdir(parents=True, exist_ok=True)

    # Connect to an in‑memory DuckDB instance
    con = duckdb.connect()

    # Build the COPY‑SQL that performs the transformation and writes the
    # Parquet file in one step.
    copy_sql = f"""
        COPY (
            SELECT
                carts.id AS cart_id,
                carts.userId AS user_id,
                carts.ingested_at AS ingested_at,
                p.id AS product_id,
                p.title,
                p.price,
                p.quantity,
                p.discountPercentage AS discount_percentage,
                p.discountedTotal AS discounted_total
            FROM read_json('data/bronze/carts_raw.json') AS carts
            CROSS JOIN UNNEST(carts.products) AS p(id, title, price, quantity, discountPercentage, discountedTotal)
            WHERE p.quantity > 0 AND p.price > 0
        )
        TO 'data/silver/cart_items.parquet' (FORMAT PARQUET);
    """

    # Execute the transformation and write the file
    con.execute(copy_sql)

    # Simple ASCII confirmation
    print("[OK]")


if __name__ == "__main__":
    transform_carts()
