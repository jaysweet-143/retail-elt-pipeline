import duckdb

def transform_carts() -> None:
    """
    Stage 2 of the medallion pipeline.

    Reads the raw bronze JSON file, unnests the nested ``products`` array
    into a flat line‑item table, filters out invalid rows, adds an
    ingestion timestamp, and writes the result as a Parquet file to the
    silver layer.
    """
    # Connect to an in‑memory DuckDB instance
    con = duckdb.connect()

    # Build the COPY‑SQL that performs the transformation and writes the
    # Parquet file in one step.
    copy_sql = f"""
        COPY (
            SELECT
                carts.cart_id,
                carts.user_id,
                p.product_id,
                p.title,
                p.price,
                p.quantity,
                p.discount_percentage,
                p.discounted_total,
                CURRENT_TIMESTAMP AS ingested_at
            FROM read_json('data/bronze/carts_raw.json') AS carts
            LEFT JOIN UNNEST(carts.products) AS p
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
