# inventory_db.py
import sqlite3
from datetime import datetime

DB_NAME = 'inventory.db'
LOW_STOCK_THRESHOLD = 20

def get_db_connection():
    """Returns a connection object to the SQLite database."""
    return sqlite3.connect(DB_NAME)

def create_tables(conn):
    """Creates the necessary tables for products, suppliers, and orders."""
    cursor = conn.cursor()
    
    # 1. Products Table (Inventory)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Products (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            sku TEXT UNIQUE,
            quantity INTEGER,
            unit_price REAL,
            supplier_id INTEGER,
            last_updated TEXT,
            FOREIGN KEY (supplier_id) REFERENCES Suppliers (id)
        )
    """)
    
    # 2. Suppliers Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Suppliers (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            contact TEXT,
            phone TEXT, 
            email TEXT
        )
    """)
    
    # 3. Orders Table (Purchase Orders)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Orders (
            id INTEGER PRIMARY KEY,
            product_id INTEGER,
            supplier_id INTEGER,
            quantity INTEGER,
            cost REAL,
            order_date TEXT,
            status TEXT, -- e.g., 'Pending', 'Delivered', 'Cancelled'
            FOREIGN KEY (product_id) REFERENCES Products (id),
            FOREIGN KEY (supplier_id) REFERENCES Suppliers (id)
        )
    """)
    
    conn.commit()

def initialize_database():
    """Initializes the database connection AND ensures tables are created."""
    conn = get_db_connection()
    create_tables(conn) # <-- Ensures tables exist!
    return conn

# Dummy Data Insertion (Crucial for testing)
def insert_dummy_data(conn):
    cursor = conn.cursor()
    
    # Check if data already exists to prevent duplicate entries on refresh
    cursor.execute("SELECT COUNT(*) FROM Suppliers")
    if cursor.fetchone()[0] > 0:
        return

    print("Inserting dummy data...")
    
    # Insert Dummy Suppliers (4 columns: name, contact, phone, email)
    suppliers = [
        ('MediCorp Supplies', 'Dr. J. Smith', '555-1001', 'smith@medisup.com'),
        ('Global Pharma', 'K. Lee', '555-2002', 'lee@global.com'),
    ]
    cursor.executemany("INSERT INTO Suppliers (name, contact, phone, email) VALUES (?, ?, ?, ?)", suppliers)
    
    # Get Supplier IDs
    cursor.execute("SELECT id FROM Suppliers WHERE name='MediCorp Supplies'")
    s1_id = cursor.fetchone()[0]
    cursor.execute("SELECT id FROM Suppliers WHERE name='Global Pharma'")
    s2_id = cursor.fetchone()[0]

    # Insert Dummy Products (with low stock items)
    products = [
        ('Latex Gloves', 'LGLV001', 500, 10.50, s1_id, datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
        ('Ibuprofen 200mg', 'IBUP200', 15, 2.75, s2_id, datetime.now().strftime('%Y-%m-%d %H:%M:%S')), # Low Stock
        ('Sterile Wipes', 'SWP005', 80, 5.00, s1_id, datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
        ('Face Masks N95', 'FM95', 5, 4.00, s1_id, datetime.now().strftime('%Y-%m-%d %H:%M:%S')), # Very Low Stock
    ]
    cursor.executemany("""
        INSERT INTO Products (name, sku, quantity, unit_price, supplier_id, last_updated) 
        VALUES (?, ?, ?, ?, ?, ?)
    """, products)
    
    conn.commit()

    # 4. Insert Dummy Orders
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    # Get Product IDs
    cursor.execute("SELECT id FROM Products WHERE name='Ibuprofen 200mg'")
    p1_id = cursor.fetchone()[0]
    cursor.execute("SELECT id FROM Products WHERE name='Latex Gloves'")
    p2_id = cursor.fetchone()[0]
    
    orders = [
        # Order 1: Ibuprofen (Pending)
        (p1_id, s2_id, 100, 250.00, now, 'Pending'),
        # Order 2: Latex Gloves (Delivered - already in stock)
        (p2_id, s1_id, 200, 2000.00, now, 'Delivered'),
    ]
    cursor.executemany("""
        INSERT INTO Orders (product_id, supplier_id, quantity, cost, order_date, status) 
        VALUES (?, ?, ?, ?, ?, ?)
    """, orders)
    
    conn.commit()
    print("Dummy data inserted.")