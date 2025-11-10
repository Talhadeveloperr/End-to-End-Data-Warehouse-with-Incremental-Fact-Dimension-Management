# main.py
import os
import logging
import pandas as pd
from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError
from db import SessionLocal
from etl.extract import read_products, read_suppliers, read_customers, read_sales
from etl.transform import (
    upsert_categories,
    upsert_products,
    upsert_supplier_hierarchy,
    upsert_customer_hierarchy,
    upsert_dates,
    build_fact_records
)
from etl.load import load_fact_sales
import sys
# Fix Unicode console logging issue on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

LOG_FILE = "etl_pipeline.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("etl_pipeline")

SYNC_LOG_PATH = "last_sync_log.csv"
TABLES = ["categories", "products", "suppliers", "customers", "dates", "fact_sales"]


def init_sync_log():
    """Initialize sync log if not exists."""
    if not os.path.exists(SYNC_LOG_PATH):
        df = pd.DataFrame({
            "table_name": TABLES,
            "last_sync": [datetime(1970, 1, 1).isoformat()] * len(TABLES)
        })
        df.to_csv(SYNC_LOG_PATH, index=False)
        logger.info("Created new sync log file.")
    else:
        logger.info("Existing sync log found.")


def read_last_sync(table_name):
    # If file doesn’t exist or is empty, create a new one
    if not os.path.exists(SYNC_LOG_PATH) or os.stat(SYNC_LOG_PATH).st_size == 0:
        logger.warning(f"No valid sync log found, creating new one for table '{table_name}'.")
        df = pd.DataFrame(columns=["table_name", "last_sync"])
        df.to_csv(SYNC_LOG_PATH, index=False)
        return None
    
    try:
        df = pd.read_csv(SYNC_LOG_PATH)
    except pd.errors.EmptyDataError:
        logger.warning("Sync log is empty — initializing new log file.")
        df = pd.DataFrame(columns=["table_name", "last_sync"])
        df.to_csv(SYNC_LOG_PATH, index=False)
        return None
    
    row = df[df["table_name"] == table_name]
    if not row.empty:
        return row.iloc[0]["last_sync"]
    return None


def update_sync_log(table_name):
    """Update or create sync log entry for a given table."""
    now = datetime.now().isoformat()

    # If file doesn't exist or is empty, create it
    if not os.path.exists(SYNC_LOG_PATH) or os.stat(SYNC_LOG_PATH).st_size == 0:
        logger.warning(f"Creating new sync log for '{table_name}'.")
        df = pd.DataFrame(columns=["table_name", "last_sync"])
        df = pd.concat([df, pd.DataFrame([[table_name, now]], columns=["table_name", "last_sync"])], ignore_index=True)
        df.to_csv(SYNC_LOG_PATH, index=False)
        return

    try:
        df = pd.read_csv(SYNC_LOG_PATH)
    except pd.errors.EmptyDataError:
        logger.warning(f"Sync log file empty — reinitializing for '{table_name}'.")
        df = pd.DataFrame(columns=["table_name", "last_sync"])

    # If table exists → update timestamp, else → append
    if table_name in df["table_name"].values:
        df.loc[df["table_name"] == table_name, "last_sync"] = now
    else:
        df = pd.concat([df, pd.DataFrame([[table_name, now]], columns=["table_name", "last_sync"])], ignore_index=True)

    # Save changes
    df.to_csv(SYNC_LOG_PATH, index=False)
    logger.info(f"Sync log updated for '{table_name}' at {now}")


def run_etl():
    logger.info("Starting Incremental ETL Pipeline for Data Warehouse")

  
    init_sync_log()

    session = SessionLocal()
    try:
        #  Extract phase (read CSVs and filter changes since last sync)
        logger.info("Extracting data from CSV files...")
        products_df = read_products()
        suppliers_df = read_suppliers()
        customers_df = read_customers()
        sales_df = read_sales()
        logger.info("Data extraction complete.")

        # Incremental Filtering — Apply delta logic
        last_sales_sync = read_last_sync("fact_sales")
        if "last_modified" in sales_df.columns:
            sales_df = sales_df[sales_df["last_modified"] > last_sales_sync]
            logger.info(f"Filtered {len(sales_df)} new/updated sales records since last sync.")
        else:
            logger.warning(" No 'last_modified' column found in sales.csv — full reload assumed.")

        if sales_df.empty:
            logger.info(" No new or updated sales data — ETL skipped.")
            return

        # Transform — Upsert dimension tables
        logger.info("Transforming and upserting dimension data...")

        category_map = upsert_categories(products_df, session)
        update_sync_log("categories")

        product_map = upsert_products(products_df, session, category_map)
        update_sync_log("products")

        supplier_map, supplier_city_map, supplier_region_map = upsert_supplier_hierarchy(suppliers_df, session)
        update_sync_log("suppliers")

        customer_map, customer_city_map, customer_region_map = upsert_customer_hierarchy(customers_df, session)
        update_sync_log("customers")

        date_list = sales_df["sale_date"].tolist()
        date_map = upsert_dates(date_list, session)
        update_sync_log("dates")

        logger.info("Dimension upserts complete.")

        #  Build and Load Fact Table
        logger.info("Preparing fact table records for load...")
        fact_rows = build_fact_records(sales_df, products_df, product_map, supplier_map, customer_map, date_map)
        logger.info(f"Ready to insert {len(fact_rows)} fact rows.")

        inserted_count = load_fact_sales(fact_rows, session)
        logger.info(f"{inserted_count} fact rows inserted/updated.")

        update_sync_log("fact_sales")

        session.commit()
        logger.info("Incremental ETL pipeline completed successfully.")

    except SQLAlchemyError as db_err:
        session.rollback()
        logger.exception("Database error during ETL execution.")
        raise db_err

    except Exception as gen_err:
        session.rollback()
        logger.exception(" Unexpected ETL error.")
        raise gen_err

    finally:
        session.close()
        logger.info(" Database session closed.")
        logger.info(" ETL job finished.\n")


if __name__ == "__main__":
    run_etl()
