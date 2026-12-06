"""
Stage 1 – Bronze layer of a medallion ELT pipeline.

This script fetches cart data from the DummyJSON public API,
validates each cart, enriches it with an ingestion timestamp,
and writes the raw payload to the bronze data store.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests


API_URL = "https://dummyjson.com/carts"
OUTPUT_PATH = Path("data/bronze/carts_raw.json")


def fetch_carts() -> list[dict]:
    """Retrieve the list of carts from the DummyJSON API."""
    try:
        response = requests.get(API_URL, timeout=10)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise RuntimeError(f"Failed to fetch carts from {API_URL}") from exc

    payload = response.json()
    # The API returns a top‑level "carts" key containing the list.
    carts = payload.get("carts", [])
    if not isinstance(carts, list):
        raise ValueError("Unexpected API response format: 'carts' is not a list")
    return carts


def validate_cart(cart: dict) -> bool:
    """
    Ensure the cart has an `id` field and a non‑empty `products` list.

    Returns True if the cart is valid, False otherwise.
    """
    if not isinstance(cart, dict):
        return False
    if "id" not in cart:
        return False
    products = cart.get("products")
    if not isinstance(products, list) or len(products) == 0:
        return False
    return True


def enrich_cart(cart: dict) -> dict:
    """
    Add an `ingested_at` UTC timestamp (ISO‑8601) to the cart.
    The function returns the same dict for convenience.
    """
    cart["ingested_at"] = datetime.now(timezone.utc).isoformat()
    return cart


def ingest_carts() -> None:
    """Fetch, validate, enrich, and persist cart data."""
    raw_carts = fetch_carts()

    # Filter and enrich
    processed_carts = [
        enrich_cart(cart) for cart in raw_carts if validate_cart(cart)
    ]

    # Ensure the output directory exists
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Write the processed payload as pretty‑printed JSON
    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        json.dump({"carts": processed_carts}, f, indent=2, ensure_ascii=False)

    # Use plain ASCII text instead of an emoji for Windows compatibility
    print(f"[OK] Ingested {len(processed_carts)} carts to {OUTPUT_PATH}")


if __name__ == "__main__":
    # Allow optional command‑line argument to override the API URL (useful for testing)
    if len(sys.argv) > 1:
        API_URL = sys.argv[1]  # Direct assignment; no need for a global statement at module level
    ingest_carts()
