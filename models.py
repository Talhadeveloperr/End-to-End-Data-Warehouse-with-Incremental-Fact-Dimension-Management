# models.py
from sqlalchemy import Column, Integer, String, Numeric, Date, ForeignKey
from sqlalchemy.orm import relationship
from db import Base

class Dim_Category(Base):
    __tablename__ = "Dim_Category"
    category_key = Column(Integer, primary_key=True, autoincrement=True)
    category_name = Column(String(50), nullable=False, unique=True)

class Dim_Product(Base):
    __tablename__ = "Dim_Product"
    product_key = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(String(10), nullable=False, unique=True)
    product_name = Column(String(100), nullable=False)
    unit_price = Column(Numeric(10,2), nullable=False)
    category_key = Column(Integer, ForeignKey("Dim_Category.category_key"), nullable=False)

class Dim_SupplierRegion(Base):
    __tablename__ = "Dim_SupplierRegion"
    supplier_region_key = Column(Integer, primary_key=True, autoincrement=True)
    supplier_region_name = Column(String(50), nullable=False, unique=True)

class Dim_SupplierCity(Base):
    __tablename__ = "Dim_SupplierCity"
    supplier_city_key = Column(Integer, primary_key=True, autoincrement=True)
    supplier_city_name = Column(String(50), nullable=False)
    supplier_region_key = Column(Integer, ForeignKey("Dim_SupplierRegion.supplier_region_key"), nullable=False)

class Dim_Supplier(Base):
    __tablename__ = "Dim_Supplier"
    supplier_key = Column(Integer, primary_key=True, autoincrement=True)
    supplier_id = Column(String(10), nullable=False, unique=True)
    supplier_name = Column(String(100), nullable=False)
    supplier_city_key = Column(Integer, ForeignKey("Dim_SupplierCity.supplier_city_key"), nullable=False)

class Dim_CustomerRegion(Base):
    __tablename__ = "Dim_CustomerRegion"
    customer_region_key = Column(Integer, primary_key=True, autoincrement=True)
    customer_region_name = Column(String(50), nullable=False, unique=True)

class Dim_CustomerCity(Base):
    __tablename__ = "Dim_CustomerCity"
    customer_city_key = Column(Integer, primary_key=True, autoincrement=True)
    customer_city_name = Column(String(50), nullable=False)
    customer_region_key = Column(Integer, ForeignKey("Dim_CustomerRegion.customer_region_key"), nullable=False)

class Dim_Customer(Base):
    __tablename__ = "Dim_Customer"
    customer_key = Column(Integer, primary_key=True, autoincrement=True)
    customer_id = Column(String(10), nullable=False, unique=True)
    customer_name = Column(String(100), nullable=False)
    customer_city_key = Column(Integer, ForeignKey("Dim_CustomerCity.customer_city_key"), nullable=False)

class Dim_Date(Base):
    __tablename__ = "Dim_Date"
    date_key = Column(Integer, primary_key=True, autoincrement=True)
    sale_date = Column(Date, nullable=False, unique=True)

class Fact_Sales(Base):
    __tablename__ = "Fact_Sales"
    sales_key = Column(Integer, primary_key=True, autoincrement=True)
    product_key = Column(Integer, ForeignKey("Dim_Product.product_key"), nullable=False)
    supplier_key = Column(Integer, ForeignKey("Dim_Supplier.supplier_key"), nullable=False)
    customer_key = Column(Integer, ForeignKey("Dim_Customer.customer_key"), nullable=False)
    date_key = Column(Integer, ForeignKey("Dim_Date.date_key"), nullable=False)
    quantity = Column(Integer, nullable=False)
    total_amount = Column(Numeric(12,2), nullable=False)
