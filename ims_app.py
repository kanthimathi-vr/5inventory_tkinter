# ims_app.py
import tkinter as tk
from tkinter import ttk
from inventory_db import initialize_database, get_db_connection
from inventory_module import InventoryModule
from suppliers_module import SuppliersModule
from orders_module import OrdersModule
from inventory_db import LOW_STOCK_THRESHOLD
import sqlite3

class InventoryApp:
    def __init__(self, master, db_conn):
        self.master = master
        master.title("Advanced Clinic Inventory Manager (Modular)")
        master.geometry("1200x700")
        
        # --- Database Connection ---
        self.conn = db_conn 
        self.cursor = self.conn.cursor() 

        # --- Styling ---
        self.style = ttk.Style()
        self.style.theme_use('clam') 
        self.style.configure('TNotebook.Tab', font=('Arial', 10, 'bold'), padding=[10, 5])
        self.style.configure('Accent.TButton', foreground='white', background='#007bff')


        # --- Main Tabbed Interface ---
        self.notebook = ttk.Notebook(master)
        self.notebook.pack(pady=10, padx=10, expand=True, fill="both")
        
        self.dashboard_frame = ttk.Frame(self.notebook, padding="10")
        self.inventory_frame = ttk.Frame(self.notebook, padding="10")
        self.suppliers_frame = ttk.Frame(self.notebook, padding="10")
        self.orders_frame = ttk.Frame(self.notebook, padding="10")

        self.notebook.add(self.dashboard_frame, text="📊 Dashboard")
        self.notebook.add(self.inventory_frame, text="📦 Inventory")
        self.notebook.add(self.suppliers_frame, text="👥 Suppliers")
        self.notebook.add(self.orders_frame, text="🛒 Orders")
        
        # Initialize Modules
        self.setup_dashboard()
        self.inventory_module = InventoryModule(self.inventory_frame, self.conn, self)
        self.suppliers_module = SuppliersModule(self.suppliers_frame, self.conn, self)
        self.orders_module = OrdersModule(self.orders_frame, self.conn, self)
        
        self.refresh_all_data()

    # ====================================================================
    # DASHBOARD SETUP & METRICS
    # ====================================================================

    def setup_dashboard(self):
        self.dashboard_frame.columnconfigure(0, weight=1)
        self.dashboard_frame.columnconfigure(1, weight=3)
        self.dashboard_frame.rowconfigure(0, weight=1)

        # Metrics Panel (Left)
        metrics_frame = ttk.LabelFrame(self.dashboard_frame, text="Financial Summary & Alerts", padding="10")
        metrics_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        ttk.Label(metrics_frame, text="Total Stock Value:", font=('Arial', 12)).grid(row=0, column=0, sticky="w", pady=5)
        self.total_value_label = ttk.Label(metrics_frame, text="$0.00", font=('Arial', 14, 'bold'), foreground="#007bff")
        self.total_value_label.grid(row=0, column=1, sticky="w", pady=5)
        
        ttk.Label(metrics_frame, text="Total Products:", font=('Arial', 12)).grid(row=1, column=0, sticky="w", pady=5)
        self.total_products_label = ttk.Label(metrics_frame, text="0", font=('Arial', 14, 'bold'))
        self.total_products_label.grid(row=1, column=1, sticky="w", pady=5)
        
        ttk.Label(metrics_frame, text="Low Stock Items:", font=('Arial', 12)).grid(row=2, column=0, sticky="w", pady=5)
        self.low_stock_count_label = ttk.Label(metrics_frame, text="0", font=('Arial', 14, 'bold'), foreground="#dc3545")
        self.low_stock_count_label.grid(row=2, column=1, sticky="w", pady=5)
        

        # Alert Treeview (Right)
        alert_frame = ttk.LabelFrame(self.dashboard_frame, text=f"⚠️ Low Stock Alert (Below {LOW_STOCK_THRESHOLD})", padding="10")
        alert_frame.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        alert_frame.rowconfigure(0, weight=1)
        alert_frame.columnconfigure(0, weight=1)

        self.low_stock_tree = ttk.Treeview(alert_frame, columns=("ID", "Name", "Quantity"), show='headings')
        self.low_stock_tree.heading("ID", text="ID"); self.low_stock_tree.heading("Name", text="Product Name")
        self.low_stock_tree.heading("Quantity", text="Qty", anchor=tk.CENTER)
        self.low_stock_tree.grid(row=0, column=0, sticky="nsew")
        self.low_stock_tree.tag_configure('low_stock', background='#ffdddd', foreground='#dc3545', font=('Arial', 10, 'bold'))

    def update_dashboard_metrics(self):
        """Calculates and updates all metrics based on current inventory data."""
        
        self.cursor.execute("SELECT COUNT(*) FROM Products")
        total_products = self.cursor.fetchone()[0]
        self.total_products_label.config(text=str(total_products))

        # Calculate Total Stock Value
        self.cursor.execute("SELECT quantity, unit_price FROM Products")
        stock_data = self.cursor.fetchall()
        total_value = sum(qty * price for qty, price in stock_data)
        self.total_value_label.config(text=f"${total_value:,.2f}")

        # Low Stock Items
        self.cursor.execute(f"SELECT id, name, quantity FROM Products WHERE quantity < {LOW_STOCK_THRESHOLD}")
        low_stock_items = self.cursor.fetchall()
        
        self.low_stock_count_label.config(text=str(len(low_stock_items)))
        
        # Update Low Stock Treeview
        for item in self.low_stock_tree.get_children():
            self.low_stock_tree.delete(item)
            
        for item in low_stock_items:
            self.low_stock_tree.insert('', tk.END, values=item, tags=('low_stock',))
    
    # ====================================================================
    # GLOBAL REFRESH
    # ====================================================================

    def refresh_all_data(self):
        """Initial data load for all modules."""
        self.inventory_module.refresh_tree()
        self.suppliers_module.refresh_suppliers_tree()
        self.orders_module.refresh_orders_tree()
        self.update_dashboard_metrics()
        
# --- Main Application Start ---
if __name__ == "__main__":
    from inventory_db import insert_dummy_data
    
    # 1. INITIALIZE DATABASE: Creates the file and ensures ALL tables are created.
    db_conn = initialize_database()
    
    # 2. INSERT DUMMY DATA: Tables now exist, so we can safely insert data.
    insert_dummy_data(db_conn)
    
    # 3. START TKINTER APP: Pass the established, ready connection object to the app.
    root = tk.Tk()
    app = InventoryApp(root, db_conn)
    root.mainloop()
    
    # Clean up
    if db_conn:
        db_conn.close()