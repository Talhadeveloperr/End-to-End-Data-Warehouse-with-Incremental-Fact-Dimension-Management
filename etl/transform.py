# etl/transform.py
from sqlalchemy import select, insert
from db import SessionLocal
from models import (
    Dim_Category, Dim_Product, Dim_SupplierRegion, Dim_SupplierCity, Dim_Supplier,
    Dim_CustomerRegion, Dim_CustomerCity, Dim_Customer, Dim_Date
)
import logging

logger = logging.getLogger(__name__)

def upsert_categories(products_df, session):
    # unique categories from products_df
    categories = products_df['category'].dropna().unique().tolist()
    existing = {r.category_name: r.category_key for r in session.execute(select(Dim_Category)).scalars().all()}
    to_insert = [c for c in categories if c not in existing]
    if to_insert:
        session.execute(insert(Dim_Category), [{"category_name": c} for c in to_insert])
        session.flush()
    # refresh map
    return {r.category_name: r.category_key for r in session.execute(select(Dim_Category)).scalars().all()}

def upsert_products(products_df, session, category_map):
    # insert products not present
    existing = {r.product_id: r.product_key for r in session.execute(select(Dim_Product)).scalars().all()}
    to_insert = []
    for _, row in products_df.iterrows():
        pid = row['product_id']
        if pid not in existing:
            to_insert.append({
                "product_id": pid,
                "product_name": row['product_name'],
                "unit_price": float(row['unit_price']),
                "category_key": category_map[row['category']]
            })
    if to_insert:
        session.execute(insert(Dim_Product), to_insert)
        session.flush()
    # refresh map
    return {r.product_id: r.product_key for r in session.execute(select(Dim_Product)).scalars().all()}

def upsert_supplier_hierarchy(suppliers_df, session):
    # Regions
    regions = suppliers_df['region'].dropna().unique().tolist()
    existing_regions = {r.supplier_region_name: r.supplier_region_key for r in session.execute(select(Dim_SupplierRegion)).scalars().all()}
    new_regions = [r for r in regions if r not in existing_regions]
    if new_regions:
        session.execute(insert(Dim_SupplierRegion), [{"supplier_region_name": r} for r in new_regions])
        session.flush()

    region_map = {r.supplier_region_name: r.supplier_region_key for r in session.execute(select(Dim_SupplierRegion)).scalars().all()}

    # Cities
    cities = suppliers_df[['city', 'region']].drop_duplicates().to_dict(orient='records')
    existing_cities = {(r.supplier_city_name, r.supplier_region_key): r.supplier_city_key for r in session.execute(select(Dim_SupplierCity)).scalars().all()}
    to_insert_cities = []
    for rec in cities:
        key = (rec['city'], region_map[rec['region']])
        if key not in existing_cities:
            to_insert_cities.append({"supplier_city_name": rec['city'], "supplier_region_key": region_map[rec['region']]})
    if to_insert_cities:
        session.execute(insert(Dim_SupplierCity), to_insert_cities)
        session.flush()

    city_map = {}
    for r in session.execute(select(Dim_SupplierCity)).scalars().all():
        city_map[(r.supplier_city_name, r.supplier_region_key)] = r.supplier_city_key

    # Suppliers
    existing_suppliers = {r.supplier_id: r.supplier_key for r in session.execute(select(Dim_Supplier)).scalars().all()}
    to_insert_suppliers = []
    for _, row in suppliers_df.iterrows():
        sid = row['supplier_id']
        if sid not in existing_suppliers:
            city_key = city_map[(row['city'], region_map[row['region']])]
            to_insert_suppliers.append({
                "supplier_id": sid,
                "supplier_name": row['supplier_name'],
                "supplier_city_key": city_key
            })
    if to_insert_suppliers:
        session.execute(insert(Dim_Supplier), to_insert_suppliers)
        session.flush()

    supplier_map = {r.supplier_id: r.supplier_key for r in session.execute(select(Dim_Supplier)).scalars().all()}
    return supplier_map, city_map, region_map

def upsert_customer_hierarchy(customers_df, session):
    regions = customers_df['region'].dropna().unique().tolist()
    existing_regions = {r.customer_region_name: r.customer_region_key for r in session.execute(select(Dim_CustomerRegion)).scalars().all()}
    new_regions = [r for r in regions if r not in existing_regions]
    if new_regions:
        session.execute(insert(Dim_CustomerRegion), [{"customer_region_name": r} for r in new_regions])
        session.flush()
    region_map = {r.customer_region_name: r.customer_region_key for r in session.execute(select(Dim_CustomerRegion)).scalars().all()}

    cities = customers_df[['city', 'region']].drop_duplicates().to_dict(orient='records')
    existing_cities = {(r.customer_city_name, r.customer_region_key): r.customer_city_key for r in session.execute(select(Dim_CustomerCity)).scalars().all()}
    to_insert_cities = []
    for rec in cities:
        key = (rec['city'], region_map[rec['region']])
        if key not in existing_cities:
            to_insert_cities.append({"customer_city_name": rec['city'], "customer_region_key": region_map[rec['region']]})
    if to_insert_cities:
        session.execute(insert(Dim_CustomerCity), to_insert_cities)
        session.flush()

    city_map = {}
    for r in session.execute(select(Dim_CustomerCity)).scalars().all():
        city_map[(r.customer_city_name, r.customer_region_key)] = r.customer_city_key

    existing_customers = {r.customer_id: r.customer_key for r in session.execute(select(Dim_Customer)).scalars().all()}
    to_insert_customers = []
    for _, row in customers_df.iterrows():
        cid = row['customer_id']
        if cid not in existing_customers:
            city_key = city_map[(row['city'], region_map[row['region']])]
            to_insert_customers.append({
                "customer_id": cid,
                "customer_name": row['customer_name'],
                "customer_city_key": city_key
            })
    if to_insert_customers:
        session.execute(insert(Dim_Customer), to_insert_customers)
        session.flush()

    customer_map = {r.customer_id: r.customer_key for r in session.execute(select(Dim_Customer)).scalars().all()}
    return customer_map, city_map, region_map

def upsert_dates(dates, session):
    # dates: iterable of date objects
    existing_dates = {r.sale_date: r.date_key for r in session.execute(select(Dim_Date)).scalars().all()}
    to_insert = [{"sale_date": d} for d in sorted(set(dates)) if d not in existing_dates]
    if to_insert:
        session.execute(insert(Dim_Date), to_insert)
        session.flush()
    return {r.sale_date: r.date_key for r in session.execute(select(Dim_Date)).scalars().all()}
def build_fact_records(sales_df, products_df, product_map, supplier_map, customer_map, date_map):
    """
    Build the fact table rows using transformed dimension key mappings.
    """

    fact_rows = []

    for _, row in sales_df.iterrows():
        product_id = row["product_id"]
        supplier_id = row["supplier_id"]
        customer_id = row["customer_id"]
        sale_date = row["sale_date"]
        quantity = int(row["quantity"])

        # Fetch correct price from products_df
        price = float(
            products_df.loc[
                products_df["product_id"] == product_id,
                "unit_price"
            ].values[0]
        )

        fact_rows.append({
            "product_key": product_map.get(product_id),
            "supplier_key": supplier_map.get(supplier_id),
            "customer_key": customer_map.get(customer_id),
            "date_key": date_map.get(sale_date),
            "quantity": quantity,
            "total_amount": quantity * price,
        })

    return fact_rows