# etl/load.py
import logging
from sqlalchemy import select
from models import Fact_Sales

logger = logging.getLogger(__name__)

def load_fact_sales(fact_rows, session):
    """
    Incremental load into Fact_Sales.
    Only inserts new (product_key, supplier_key, customer_key, date_key) combinations not already present.
    """
    if not fact_rows:
        logger.info("No new fact rows to insert.")
        return 0

    # Fetch existing (product_key, supplier_key, customer_key, date_key) tuples
    existing_combinations = {
        (r.product_key, r.supplier_key, r.customer_key, r.date_key)
        for r in session.query(Fact_Sales).all()
    }

    # Filter out rows that already exist
    new_rows = [
        row for row in fact_rows
        if (row["product_key"], row["supplier_key"], row["customer_key"], row["date_key"]) not in existing_combinations
    ]

    if new_rows:
        session.bulk_insert_mappings(Fact_Sales, new_rows)
        session.commit()
        logger.info(f"Inserted {len(new_rows)} new fact records.")
        return len(new_rows)
    else:
        logger.info("No new sales to insert.")
        return 0
