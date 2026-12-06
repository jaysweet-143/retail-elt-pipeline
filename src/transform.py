import duckdb
from pathlib import Path

def transform_carts() -> None:
    """
    Stage 2 of the medallion pipeline.

    Reads the raw bronze JSON file (which contains a top‑level ``carts`` array),
    unnests the nested ``products`` array into a flat line‑item table, filters out
    invalid rows, adds the original ingestion timestamp, and writes the result as
    a Parquet file to the silver layer.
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
                cart.id AS cart_id,
                cart.userId AS user_id,
                cart.ingested_at AS ingested_at,
                product.id AS product_id,
                product.title,
                product.price,
                product.quantity,
                product.discountPercentage AS discount_percentage,
                product.discountedTotal AS discounted_total
            FROM read_json('data/bronze/carts_raw.json') AS raw
            CROSS JOIN UNNEST(raw.carts) AS cart
            CROSS JOIN UNNEST(cart.products) AS product
            WHERE product.quantity > 0 AND product.price > 0
        )
        TO 'data/silver/cart_items.parquet' (FORMAT PARQUET);
    """

    # Execute the transformation and write the file
    con.execute(copy_sql)

    # Simple ASCII confirmation
    print("[OK]")


if __name__ == "__main__":
    transform_carts()
