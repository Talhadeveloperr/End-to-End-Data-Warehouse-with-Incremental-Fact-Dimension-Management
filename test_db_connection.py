# test_db_connection.py
import pyodbc

conn_str = "DRIVER={ODBC Driver 17 for SQL Server};SERVER=DESKTOP-RTV4G1L\\SQLEXPRESS;DATABASE=ecommerce;Trusted_Connection=yes;"
try:
    conn = pyodbc.connect(conn_str)
    print("Connection successful!")
    conn.close()
except Exception as e:
    print("Connection failed:")
    print(e)
