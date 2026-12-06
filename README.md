# Retail ELT Medallion Pipeline

[![GitHub Actions Status](https://github.com/jaysweet-143/retail-elt-pipeline/actions/workflows/daily_elt.yml/badge.svg)](https://github.com/jaysweet-143/retail-elt-pipeline)

A small, portfolio‑ready ETL/ELT project that demonstrates a **medallion architecture** (Bronze → Silver → Gold) using:

* **Python** for orchestration
* **DuckDB** for fast in‑process analytics & Parquet handling
* **PostgreSQL** as the analytical data warehouse
* **dotenv** for environment configuration

---

## Architecture Diagram

<!-- Architecture diagram would be placed here -->

## Data Quality & CI/CD

- **Automated testing**: Every push triggers a GitHub Actions workflow that runs the full test suite with `pytest`. The pipeline includes a pytest gate that validates data quality (e.g., `validate_cart`) before further processing.
- **Scheduled execution**: A daily workflow runs at **06:00 UTC** to execute the complete ELT pipeline, ensuring fresh data is ingested, transformed, and loaded on a regular basis.
