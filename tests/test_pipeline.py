import json
import os
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pytest

# Import the functions we want to test
from src.ingest import validate_cart, enrich_cart, ingest_carts, fetch_carts
from src.transform import transform_carts


def test_validate_cart_valid():
    cart = {"id": 1, "products": [{"id": 10, "title": "A"}]}
    assert validate_cart(cart) is True


def test_validate_cart_missing_id():
    cart = {"products": [{"id": 10, "title": "A"}]}
    assert validate_cart(cart) is False


def test_validate_cart_empty_products():
    cart = {"id": 2, "products": []}
    assert validate_cart(cart) is False


def test_enrich_cart_adds_timestamp():
    cart = {"id": 3, "products": [{"id": 11}]}
    enriched = enrich_cart(cart)
    assert "ingested_at" in enriched

    # The timestamp should be a valid ISO‑8601 UTC string
    ts = datetime.fromisoformat(enriched["ingested_at"])
    assert ts.tzinfo == timezone.utc


def test_transform_carts_filters_invalid(tmp_path, monkeypatch):
    """
    End‑to‑end test for the DuckDB transformation.

    It creates a temporary bronze JSON file with a mix of valid and
    invalid product rows, runs ``transform_carts`` and then checks that
    the resulting Parquet file contains only the valid rows and has the
    expected schema.
    """
    # ------------------------------------------------------------------
    # Set up temporary data directories relative to the temporary path
    # ------------------------------------------------------------------
    bronze_dir = tmp_path / "data" / "bronze"
    silver_dir = tmp_path / "data" / "silver"
    bronze_dir.mkdir(parents=True)
    silver_dir.mkdir(parents=True)

    # Write a minimal bronze JSON payload
    payload = {
        "carts": [
            {
                "id": 1,
                "userId": 100,
                "ingested_at": "2024-01-01T00:00:00+00:00",
                "products": [
                    {
                        "id": 101,
                        "title": "Valid product",
                        "price": 10.0,
                        "quantity": 2,
                        "discountPercentage": 5.0,
                        "discountedTotal": 19.0,
                    }
                ],
            },
            {
                "id": 2,
                "userId": 200,
                "ingested_at": "2024-01-01T00:00:00+00:00",
                "products": [
                    {
                        "id": 102,
                        "title": "Zero price",
                        "price": 0.0,
                        "quantity": 1,
                        "discountPercentage": 0.0,
                        "discountedTotal": 0.0,
                    },
                    {
                        "id": 103,
                        "title": "Negative quantity",
                        "price": 5.0,
                        "quantity": -1,
                        "discountPercentage": 0.0,
                        "discountedTotal": 0.0,
                    },
                ],
            },
        ]
    }

    bronze_file = bronze_dir / "carts_raw.json"
    bronze_file.write_text(json.dumps(payload), encoding="utf-8")

    # ------------------------------------------------------------------
    # Run the transformation in the context of the temporary directory
    # ------------------------------------------------------------------
    # Change the current working directory so that the code sees the
    # temporary ``data`` folder as its root.
    monkeypatch.chdir(tmp_path)

    # Execute the transformation
    transform_carts()

    # ------------------------------------------------------------------
    # Verify the Parquet output
    # ------------------------------------------------------------------
    parquet_path = silver_dir / "cart_items.parquet"
    assert parquet_path.is_file(), "Parquet file was not created"

    # Load the Parquet file with DuckDB
    con = duckdb.connect()
    df = con.execute(f"SELECT * FROM '{parquet_path}'").fetchdf()

    # Only the valid product should be present
    assert len(df) == 1

    row = df.iloc[0]
    assert row["cart_id"] == 1
    assert row["user_id"] == 100
    assert row["product_id"] == 101
    assert row["title"] == "Valid product"
    assert row["price"] == 10.0
    assert row["quantity"] == 2
    assert row["discount_percentage"] == 5.0
    assert row["discounted_total"] == 19.0

    # Verify that the expected columns exist (schema check)
    expected_columns = {
        "cart_id",
        "user_id",
        "ingested_at",
        "product_id",
        "title",
        "price",
        "quantity",
        "discount_percentage",
        "discounted_total",
    }
    assert set(df.columns) == expected_columns
