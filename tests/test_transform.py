# tests/test_transform.py
import pandas as pd
from etl.transform import (
    upsert_categories, upsert_products, upsert_supplier_hierarchy,
    upsert_customer_hierarchy, upsert_dates
)

def make_products_df():
    return pd.DataFrame([
        {"product_id": "P1", "product_name": "X", "category": "CatA", "unit_price": 10.0},
        {"product_id": "P2", "product_name": "Y", "category": "CatB", "unit_price": 20.0},
    ])

def make_suppliers_df():
    return pd.DataFrame([
        {"supplier_id": "S1", "supplier_name": "Sup1", "city": "CityA", "region": "Region1"},
        {"supplier_id": "S2", "supplier_name": "Sup2", "city": "CityB", "region": "Region1"},
    ])

def make_customers_df():
    return pd.DataFrame([
        {"customer_id": "C1", "customer_name": "Cust1", "city": "CityA", "region": "Region1"},
    ])

def test_upsert_categories_and_products(db_session):
    products_df = make_products_df()
    category_map = upsert_categories(products_df, db_session)
    assert "CatA" in category_map and "CatB" in category_map

    product_map = upsert_products(products_df, db_session, category_map)
    assert "P1" in product_map and "P2" in product_map

def test_supplier_hierarchy(db_session):
    s_df = make_suppliers_df()
    supplier_map, city_map, region_map = upsert_supplier_hierarchy(s_df, db_session)
    # keys exist
    assert "S1" in supplier_map and "S2" in supplier_map
    # region mapping
    assert "Region1" in region_map

def test_customer_hierarchy_and_dates(db_session):
    c_df = make_customers_df()
    customer_map, city_map, region_map = upsert_customer_hierarchy(c_df, db_session)
    assert "C1" in customer_map

    dates = [pd.to_datetime("2024-11-11").date(), pd.to_datetime("2024-11-12").date()]
    date_map = upsert_dates(dates, db_session)
    assert len(date_map) >= 2
