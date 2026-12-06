# Retail ELT Medallion Pipeline

[![Daily ELT](https://github.com/jaysweet-143/retail-elt-pipeline/actions/workflows/daily_elt.yml/badge.svg)](https://github.com/jaysweet-143/retail-elt-pipeline/actions/workflows/daily_elt.yml)

A lightweight, cloud-automated **Medallion Architecture** (Bronze -> Silver -> Gold) ELT pipeline built with:

- **Python** for pipeline orchestration and API ingestion
- **DuckDB** for fast in-process SQL transformations and Parquet handling
- **Neon Serverless PostgreSQL** as the cloud analytical data warehouse
- **pytest** for automated unit and schema data-quality gates
- **GitHub Actions** for CI/CD testing and scheduled daily cloud execution

---

## Architecture Diagram

```mermaid
flowchart LR
    A[DummyJSON Carts API] -->|Stage 1: ingest.py| B[(Bronze Layer: carts_raw.json)]
    B -->|Stage 2: transform.py - DuckDB| C[(Silver Layer: cart_items.parquet)]
    C -->|Stage 3: load.py - UPSERT| D[(Neon PostgreSQL: silver_cart_items)]
    D -->|SQL View| E[(Gold Layer: gold_user_spend_summary)]
```

---

## Quickstart Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/jaysweet-143/retail-elt-pipeline.git
   cd retail-elt-pipeline
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure your Neon PostgreSQL URL in `.env`:**
   ```env
   DATABASE_URL=postgresql://user:password@host/neondb?sslmode=require
   ```

4. **Run data quality tests and execute the pipeline:**
   ```bash
   python -m pytest -v
   python main.py
   ```

---

## Gold Analytics View (`gold_user_spend_summary`)

Stage 3 creates or replaces a PostgreSQL analytical view summarizing customer spend metrics:

| Column | Description |
| :--- | :--- |
| `user_id` | Unique customer identifier |
| `total_carts` | Distinct shopping carts per user |
| `total_line_items` | Total product line items purchased |
| `gross_spend` | Total spend before discounts |
| `net_discounted_spend` | Total spend after line-item discounts |

Example analytical query:

```sql
SELECT * FROM gold_user_spend_summary ORDER BY net_discounted_spend DESC LIMIT 10;
```

---

## Data Quality & CI/CD

- **Automated Quality Gate:** Every push and scheduled run executes `python -m pytest -v` to validate ingestion rules and DuckDB transformation filters before touching PostgreSQL.
- **Daily Cloud Schedule:** GitHub Actions runs the full pipeline automatically every day at **06:00 UTC** using encrypted repository secrets.
