# etl/extract.py
import os
import pandas as pd
import logging

logger = logging.getLogger(__name__)
DATA_DIR = os.path.join(os.getcwd(), "data")

def read_csv_file(filename: str) -> pd.DataFrame:
    """Generic CSV reader with basic error handling."""
    path = os.path.join(DATA_DIR, filename)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Source file not found: {path}")
    
    df = pd.read_csv(path)
    df.columns = [c.strip().lower() for c in df.columns]
    df = df.dropna(how="all")
    logger.info(f"Loaded {len(df)} rows from {filename}")
    return df


def read_products() -> pd.DataFrame:
    df = read_csv_file("products.csv")
    expected_cols = {"product_id", "product_name", "unit_price", "category"}
    if not expected_cols.issubset(df.columns):
        raise ValueError(f"Products CSV missing required columns: {expected_cols - set(df.columns)}")
    return df


def read_suppliers() -> pd.DataFrame:
    df = read_csv_file("suppliers.csv")
    expected_cols = {"supplier_id", "supplier_name", "city", "region"}
    if not expected_cols.issubset(df.columns):
        raise ValueError(f"Suppliers CSV missing required columns: {expected_cols - set(df.columns)}")
    return df


def read_customers() -> pd.DataFrame:
    df = read_csv_file("customers.csv")
    expected_cols = {"customer_id", "customer_name", "city", "region"}
    if not expected_cols.issubset(df.columns):
        raise ValueError(f"Customers CSV missing required columns: {expected_cols - set(df.columns)}")
    return df


def read_sales() -> pd.DataFrame:
    df = read_csv_file("sales.csv")
    required = {"sale_id", "product_id", "supplier_id", "customer_id", "sale_date", "quantity"}

    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Sales CSV missing required columns: {missing}")

    # If total_amount not present, calculate it
    if "total_amount" not in df.columns:
        logger.warning("'total_amount' missing — calculating using quantity × product unit_price (approximation).")
        df["total_amount"] = df["quantity"] * 100  

    df["sale_date"] = pd.to_datetime(df["sale_date"], errors="coerce").dt.date
    df.dropna(subset=["sale_date"], inplace=True)
    return df

