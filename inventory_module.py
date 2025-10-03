# inventory_module.py
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
import csv
from inventory_db import LOW_STOCK_THRESHOLD

class InventoryModule:
    def __init__(self, master_frame, conn, app_instance):
        self.frame = master_frame
        self.conn = conn
        self.cursor = conn.cursor()
        self.app = app_instance # Reference to the main app for refreshing dashboard

        self.setup_gui()

    # --- GUI Setup ---
    def setup_gui(self):
        self.frame.rowconfigure(0, weight=1)
        self.frame.columnconfigure(0, weight=4)
        self.frame.columnconfigure(1, weight=1)
        
        # Table Frame
        table_frame = ttk.Frame(self.frame)
        table_frame.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        self.tree = self._create_treeview(table_frame)

        # Controls Frame
        controls_frame = ttk.LabelFrame(self.frame, text="Product Controls", padding="10")
        controls_frame.grid(row=0, column=1, sticky="nsew", padx=5, pady=5)
        
        ttk.Button(controls_frame, text="➕ Add New Product", command=lambda: self.open_product_form()).pack(fill='x', pady=5)
        ttk.Button(controls_frame, text="✏️ Edit Selected Product", command=self.edit_product).pack(fill='x', pady=5)
        ttk.Button(controls_frame, text="❌ Delete Selected Product", command=self.delete_product).pack(fill='x', pady=5)
        ttk.Separator(controls_frame).pack(fill='x', pady=10)
        
        self.search_entry = ttk.Entry(controls_frame, width=30)
        self.search_entry.pack(fill='x', pady=5)
        ttk.Button(controls_frame, text="🔍 Search/Filter", command=self.filter_inventory).pack(fill='x', pady=5)
        ttk.Button(controls_frame, text="🔄 Clear Filter/Refresh", command=lambda: self.refresh_tree()).pack(fill='x', pady=5)
        ttk.Separator(controls_frame).pack(fill='x', pady=10)
        
        ttk.Button(controls_frame, text="⬇️ Export Report (CSV)", command=self.export_report, style='Accent.TButton').pack(fill='x', pady=15)

    def _create_treeview(self, parent):
        tree = ttk.Treeview(parent, 
            columns=("ID", "Name", "SKU", "Qty", "Price", "Supplier", "Updated"), 
            show='headings')
        tree.grid(row=0, column=0, sticky="nsew")

        for col in ["ID", "Name", "SKU", "Qty", "Price", "Supplier", "Updated"]:
            tree.heading(col, text=col)
        
        tree.column("ID", width=50, stretch=tk.NO)
        tree.column("Name", width=200)
        tree.column("Qty", width=70, anchor=tk.CENTER)
        tree.column("Price", width=70, anchor=tk.E)

        vsb = ttk.Scrollbar(parent, orient="vertical", command=tree.yview)
        vsb.grid(row=0, column=1, sticky='ns')
        tree.configure(yscrollcommand=vsb.set)
        
        tree.bind('<Double-1>', self.on_select_to_edit)
        tree.tag_configure('low_stock', background='#ffdddd')
        return tree
    
    # --- Data and Refresh ---

    def refresh_tree(self, search_term=None):
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        query = """
            SELECT P.id, P.name, P.sku, P.quantity, P.unit_price, S.name, P.last_updated 
            FROM Products P LEFT JOIN Suppliers S ON P.supplier_id = S.id
        """
        params = []
        if search_term:
            search_like = f'%{search_term}%'
            query += " WHERE P.name LIKE ? OR P.sku LIKE ? OR S.name LIKE ?"
            params = [search_like, search_like, search_like]

        self.cursor.execute(query, params)
        products = self.cursor.fetchall()
            
        for product in products:
            qty = product[3]
            tags = ('low_stock',) if qty < LOW_STOCK_THRESHOLD else ()
            self.tree.insert('', tk.END, values=product, tags=tags)
            
        self.app.update_dashboard_metrics() 

    def filter_inventory(self):
        self.refresh_tree(self.search_entry.get())
        
    def get_selected_id(self):
        selected_item = self.tree.focus()
        if not selected_item:
            messagebox.showerror("Error", "Please select an item from the list.")
            return None
        return self.tree.item(selected_item, 'values')[0]

    def on_select_to_edit(self, event):
        self.edit_product()
        
    def get_suppliers(self):
        self.cursor.execute("SELECT id, name FROM Suppliers ORDER BY name")
        return self.cursor.fetchall()

    # --- CRUD Implementation ---

    def open_product_form(self, product_id=None):
        """Opens a Toplevel window for adding/editing a product with all fields."""
        
        # 1. Setup Window
        form_window = tk.Toplevel(self.frame)
        form_window.title(f"{'Edit' if product_id else 'Add'} Product")
        form_window.geometry("450x350")
        form_window.resizable(False, False)
        form_window.grab_set() 
        
        form_frame = ttk.Frame(form_window, padding="15")
        form_frame.pack(expand=True, fill="both")
        
        # 2. Get Data and Mappings
        suppliers = self.get_suppliers()
        supplier_names = [name for id, name in suppliers]
        supplier_id_map = {name: id for id, name in suppliers}
        
        # Variables to hold form data
        name_var = tk.StringVar()
        sku_var = tk.StringVar()
        qty_var = tk.StringVar()
        price_var = tk.StringVar()
        supplier_var = tk.StringVar()

        # 3. Fetch Existing Data (for Edit mode)
        if product_id:
            self.cursor.execute("SELECT name, sku, quantity, unit_price, supplier_id FROM Products WHERE id=?", (product_id,))
            data = self.cursor.fetchone()
            if data:
                name, sku, qty, price, supplier_id = data
                name_var.set(name)
                sku_var.set(sku)
                qty_var.set(qty)
                price_var.set(price)
                
                current_supplier = next((name for id, name in suppliers if id == supplier_id), "")
                supplier_var.set(current_supplier)
        else:
            # Default for adding a new product
            if supplier_names:
                supplier_var.set(supplier_names[0])


        # 4. Create Form Widgets (Grid Layout)
        fields = [
            ("Product Name:", name_var),
            ("SKU/Code:", sku_var),
            ("Quantity:", qty_var),
            ("Unit Price:", price_var)
        ]
        
        row_num = 0
        for label_text, var in fields:
            ttk.Label(form_frame, text=label_text).grid(row=row_num, column=0, sticky="w", pady=5, padx=5)
            entry = ttk.Entry(form_frame, textvariable=var, width=40)
            entry.grid(row=row_num, column=1, sticky="ew", pady=5, padx=5)
            row_num += 1
            
        # Supplier (Combobox)
        ttk.Label(form_frame, text="Supplier (Company):").grid(row=row_num, column=0, sticky="w", pady=5, padx=5)
        supplier_combo = ttk.Combobox(form_frame, textvariable=supplier_var, values=supplier_names, state="readonly", width=38)
        supplier_combo.grid(row=row_num, column=1, sticky="ew", pady=5, padx=5)
        row_num += 1

        # Configure column weights
        form_frame.columnconfigure(1, weight=1)

        # 5. Save/Cancel Buttons
        save_button = ttk.Button(form_frame, 
                                 text="Save Product", 
                                 command=lambda: self.save_product(
                                     form_window, product_id, name_var.get(), sku_var.get(), 
                                     qty_var.get(), price_var.get(), supplier_var.get(), supplier_id_map
                                 ),
                                 style='Accent.TButton')
        save_button.grid(row=row_num, column=0, columnspan=2, pady=15, sticky="ew")

    def save_product(self, window, product_id, name, sku, qty_str, price_str, supplier_name, supplier_id_map):
        """Validates form data and saves (inserts or updates) the product to the DB."""
        
        # --- 1. Validation ---
        if not name or not sku or not qty_str or not price_str or not supplier_name:
            messagebox.showerror("Validation Error", "All fields are required.")
            return

        try:
            quantity = int(qty_str)
            unit_price = float(price_str)
            if quantity < 0 or unit_price < 0:
                raise ValueError("Quantity and Price must be non-negative.")
        except ValueError:
            messagebox.showerror("Validation Error", "Quantity must be an integer, and Unit Price must be a number.")
            return

        supplier_id = supplier_id_map.get(supplier_name)
        if not supplier_id:
            messagebox.showerror("Validation Error", "Invalid supplier selected.")
            return

        last_updated = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # --- 2. Database Operation ---
        try:
            if product_id:
                # UPDATE existing product
                self.cursor.execute("""
                    UPDATE Products SET name=?, sku=?, quantity=?, unit_price=?, supplier_id=?, last_updated=? WHERE id=?
                """, (name, sku, quantity, unit_price, supplier_id, last_updated, product_id))
            else:
                # INSERT new product
                self.cursor.execute("""
                    INSERT INTO Products (name, sku, quantity, unit_price, supplier_id, last_updated) 
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (name, sku, quantity, unit_price, supplier_id, last_updated))

            self.conn.commit()
            window.destroy()
            messagebox.showinfo("Success", f"Product '{name}' saved successfully.")
            self.refresh_tree()
            
        except sqlite3.IntegrityError as e:
            # Handles UNIQUE constraint errors (duplicate name or SKU)
            messagebox.showerror("Database Error", f"Failed to save product. Name or SKU might already exist.")
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")


    # inventory_module.py (Inside the InventoryModule class)

    def edit_product(self):
        product_id = self.get_selected_id()
        if product_id:
            self.open_product_form(int(product_id))

    def delete_product(self):
        product_id = self.get_selected_id()
        if product_id and messagebox.askyesno("Confirm Deletion", "Are you sure you want to delete this product?"):
            # ... (database logic) ...
            pass
            
    def get_selected_id(self):
        selected_item = self.tree.focus()
        if not selected_item:
            messagebox.showerror("Error", "Please select an item from the list.")
            return None
        return self.tree.item(selected_item, 'values')[0]
    
    def export_report(self):
        """Exports the current product list to a CSV file."""
        try:
            self.cursor.execute("""
                SELECT P.id, P.name, P.sku, P.quantity, P.unit_price, S.name, P.last_updated 
                FROM Products P LEFT JOIN Suppliers S ON P.supplier_id = S.id
            """)
            rows = self.cursor.fetchall()
            headers = ["ID", "Product Name", "SKU", "Quantity", "Unit Price", "Supplier", "Last Updated"]
            
            filepath = filedialog.asksaveasfilename(
                defaultextension=".csv", 
                filetypes=[("CSV files", "*.csv")], 
                initialfile="Inventory_Report"
            )
            
            if filepath:
                with open(filepath, 'w', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow(headers)
                    writer.writerows(rows)
                messagebox.showinfo("Export Successful", "Inventory data exported.")
                
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export data: {e}")

