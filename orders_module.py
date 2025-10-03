# orders_module.py
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import sqlite3

class OrdersModule:
    def __init__(self, master_frame, conn, app_instance):
        self.frame = master_frame
        self.conn = conn
        self.cursor = conn.cursor()
        self.app = app_instance
        
        self.setup_gui()

# ====================================================================
# GUI SETUP
# ====================================================================

    def setup_gui(self):
        self.frame.columnconfigure(0, weight=1)
        self.frame.rowconfigure(0, weight=1)

        orders_frame = ttk.Frame(self.frame, padding="10")
        orders_frame.grid(row=0, column=0, sticky="nsew")
        orders_frame.rowconfigure(1, weight=1)
        orders_frame.columnconfigure(0, weight=1)

        ttk.Label(orders_frame, text="Purchase Orders", font=('Arial', 14, 'bold')).grid(row=0, column=0, sticky='w')

        self.order_tree = ttk.Treeview(orders_frame, 
            columns=("ID", "Product", "Supplier", "Qty", "Cost", "Date", "Status"), 
            show='headings')
        
        for col in ("ID", "Product", "Supplier", "Qty", "Cost", "Date", "Status"):
             self.order_tree.heading(col, text=col)
        
        self.order_tree.column("ID", width=50, stretch=tk.NO)
        self.order_tree.column("Qty", width=70, anchor=tk.CENTER)
        self.order_tree.column("Cost", width=90, anchor=tk.E)
        self.order_tree.grid(row=1, column=0, sticky="nsew")

        # Control Buttons
        btn_frame = ttk.Frame(orders_frame)
        btn_frame.grid(row=2, column=0, sticky='ew', pady=10)
        
        # LINKED TO open_order_form
        ttk.Button(btn_frame, text="➕ Create New Order", command=self.open_order_form).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(btn_frame, text="✅ Mark Delivered", command=self.mark_delivered).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="🔄 Refresh Orders", command=self.refresh_orders_tree).pack(side=tk.LEFT, padx=5)
    
# ====================================================================
# DATA HELPERS
# ====================================================================

    def get_products(self):
        """Fetches all product IDs and names for the dropdown."""
        self.cursor.execute("SELECT id, name FROM Products ORDER BY name")
        return self.cursor.fetchall()
        
    def get_suppliers(self):
        """Fetches all supplier IDs and names for the dropdown."""
        self.cursor.execute("SELECT id, name FROM Suppliers ORDER BY name")
        return self.cursor.fetchall()

# ====================================================================
# REFRESH AND CRUD
# ====================================================================

    def refresh_orders_tree(self):
        for item in self.order_tree.get_children():
            self.order_tree.delete(item)
        
        query = """
            SELECT 
                O.id, P.name, S.name, O.quantity, O.cost, O.order_date, O.status
            FROM Orders O
            LEFT JOIN Products P ON O.product_id = P.id
            LEFT JOIN Suppliers S ON O.supplier_id = S.id
            ORDER BY O.order_date DESC
        """
        self.cursor.execute(query)
        for row in self.cursor.fetchall():
            self.order_tree.insert('', tk.END, values=row)

    def open_order_form(self):
        """Opens a Toplevel window for creating a new purchase order."""
        
        form_window = tk.Toplevel(self.frame)
        form_window.title("Create New Purchase Order")
        form_window.geometry("400x350")
        form_window.resizable(False, False)
        form_window.grab_set() 
        form_frame = ttk.Frame(form_window, padding="15")
        form_frame.pack(expand=True, fill="both")
        
        # Data Mappings
        products = self.get_products()
        suppliers = self.get_suppliers()
        
        product_names = [name for id, name in products]
        supplier_names = [name for id, name in suppliers]
        
        product_id_map = {name: id for id, name in products}
        supplier_id_map = {name: id for id, name in suppliers}
        
        # Variables
        product_var = tk.StringVar(value=product_names[0] if product_names else "")
        supplier_var = tk.StringVar(value=supplier_names[0] if supplier_names else "")
        qty_var = tk.StringVar()
        cost_var = tk.StringVar()
        
        # Form Widgets
        fields = [
            ("Product:", product_var, product_names),
            ("Supplier:", supplier_var, supplier_names),
            ("Quantity:", qty_var, None),
            ("Total Cost:", cost_var, None)
        ]
        
        for i, (label_text, var, options) in enumerate(fields):
            ttk.Label(form_frame, text=label_text).grid(row=i, column=0, sticky="w", pady=5)
            if options:
                # Combobox for Product and Supplier
                widget = ttk.Combobox(form_frame, textvariable=var, values=options, state="readonly", width=35)
            else:
                # Entry for Quantity and Cost
                widget = ttk.Entry(form_frame, textvariable=var, width=37)
            
            widget.grid(row=i, column=1, sticky="ew", padx=10)

        form_frame.columnconfigure(1, weight=1)

        # Save Button
        save_button = ttk.Button(form_frame, 
                                 text="Place Order", 
                                 command=lambda: self.save_order(
                                     form_window, product_var.get(), supplier_var.get(), 
                                     qty_var.get(), cost_var.get(), product_id_map, supplier_id_map
                                 ),
                                 style='Accent.TButton')
        save_button.grid(row=len(fields), column=0, columnspan=2, pady=15, sticky="ew")

    def save_order(self, window, product_name, supplier_name, qty_str, cost_str, product_id_map, supplier_id_map):
        """Validates and saves a new purchase order."""
        
        if not product_name or not supplier_name or not qty_str or not cost_str:
            messagebox.showerror("Validation Error", "All fields are required.")
            return

        try:
            quantity = int(qty_str)
            cost = float(cost_str)
            if quantity <= 0 or cost <= 0:
                raise ValueError("Quantity and Cost must be positive.")
        except ValueError:
            messagebox.showerror("Validation Error", "Quantity must be an integer and Cost must be a number.")
            return

        product_id = product_id_map.get(product_name)
        supplier_id = supplier_id_map.get(supplier_name)
        order_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        status = 'Pending' # Default status for new orders

        try:
            self.cursor.execute("""
                INSERT INTO Orders (product_id, supplier_id, quantity, cost, order_date, status) 
                VALUES (?, ?, ?, ?, ?, ?)
            """, (product_id, supplier_id, quantity, cost, order_date, status))
            
            self.conn.commit()
            window.destroy()
            messagebox.showinfo("Success", f"Order for {product_name} placed successfully (Status: Pending).")
            self.refresh_orders_tree()
        except sqlite3.IntegrityError as e:
            messagebox.showerror("Database Error", f"Failed to place order: {e}")
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def mark_delivered(self):
        """Updates the order status and adds quantity to the inventory."""
        selected_item = self.order_tree.focus()
        if not selected_item:
            messagebox.showerror("Error", "Please select an order.")
            return

        # Get full row data
        row_values = self.order_tree.item(selected_item, 'values')
        order_id, product_name, supplier_name, qty_str, cost, date, status = row_values
        
        if status == 'Delivered':
            messagebox.showinfo("Status", "This order is already delivered.")
            return
        
        # Get product ID and Quantity
        self.cursor.execute("SELECT id FROM Products WHERE name = ?", (product_name,))
        product_id_row = self.cursor.fetchone()
        
        if not product_id_row:
             messagebox.showerror("Error", f"Product '{product_name}' not found in inventory. Cannot update stock.")
             return
             
        product_id = product_id_row[0]
        qty = int(qty_str)

        if messagebox.askyesno("Confirm Delivery", f"Mark Order ID {order_id} as delivered and add {qty} units of {product_name} to inventory?"):
            try:
                # 1. Update Inventory Quantity (Increase stock)
                self.cursor.execute("UPDATE Products SET quantity = quantity + ? WHERE id = ?", (qty, product_id))
                
                # 2. Update Order Status
                self.cursor.execute("UPDATE Orders SET status = 'Delivered' WHERE id = ?", (order_id,))
                
                self.conn.commit()
                messagebox.showinfo("Success", f"Inventory and Order status updated. {qty} units added.")
                
                # Global Refresh
                self.refresh_orders_tree()
                self.app.inventory_module.refresh_tree()
                self.app.update_dashboard_metrics()
                
            except Exception as e:
                messagebox.showerror("DB Error", f"Failed to process delivery: {e}")

                