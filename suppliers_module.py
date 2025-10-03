# suppliers_module.py
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

class SuppliersModule:
    def __init__(self, master_frame, conn, app_instance):
        self.frame = master_frame
        self.conn = conn
        self.cursor = conn.cursor()
        self.app = app_instance

        self.setup_gui()

    def setup_gui(self):
        self.frame.columnconfigure(0, weight=1) 
        self.frame.columnconfigure(1, weight=3) 
        self.frame.rowconfigure(0, weight=1)

        # Left Panel: Supplier List & CRUD
        suppliers_panel = ttk.Frame(self.frame, padding="5")
        suppliers_panel.grid(row=0, column=0, sticky="nsew")
        suppliers_panel.rowconfigure(1, weight=1)
        suppliers_panel.columnconfigure(0, weight=1)

        ttk.Label(suppliers_panel, text="Supplier List", font=('Arial', 12, 'bold')).grid(row=0, column=0, sticky='w', pady=5)
        
        self.supplier_tree = ttk.Treeview(suppliers_panel, columns=("ID", "Name", "Contact", "Phone"), show='headings')
        self.supplier_tree.heading("ID", text="ID"); self.supplier_tree.heading("Name", text="Supplier Name")
        self.supplier_tree.heading("Contact", text="Contact"); self.supplier_tree.heading("Phone", text="Phone")
        self.supplier_tree.column("ID", width=30, stretch=tk.NO)
        self.supplier_tree.grid(row=1, column=0, sticky="nsew")

        self.supplier_tree.bind('<<TreeviewSelect>>', self.on_supplier_select)
        
        # Supplier CRUD Buttons
        btn_frame = ttk.Frame(suppliers_panel)
        btn_frame.grid(row=2, column=0, sticky='ew', pady=10)
        ttk.Button(btn_frame, text="Add", command=self.open_supplier_form).pack(side=tk.LEFT, expand=True, padx=2)
        ttk.Button(btn_frame, text="Edit", command=self.edit_supplier).pack(side=tk.LEFT, expand=True, padx=2)
        ttk.Button(btn_frame, text="Delete", command=self.delete_supplier).pack(side=tk.LEFT, expand=True, padx=2)
        ttk.Button(btn_frame, text="Refresh", command=self.refresh_suppliers_tree).pack(side=tk.LEFT, expand=True, padx=2)

        # Right Panel: Associated Inventory (Maximal Updation)
        details_panel = ttk.Frame(self.frame, padding="5")
        details_panel.grid(row=0, column=1, sticky="nsew")
        details_panel.rowconfigure(1, weight=1)
        details_panel.columnconfigure(0, weight=1)

        self.inventory_title = ttk.Label(details_panel, text="Associated Inventory (Select a Supplier)", font=('Arial', 14, 'bold'))
        self.inventory_title.grid(row=0, column=0, sticky='w', pady=5)

        self.inventory_tree = ttk.Treeview(details_panel, columns=("ID", "Name", "SKU", "Qty"), show='headings')
        self.inventory_tree.heading("ID", text="ID"); self.inventory_tree.heading("Name", text="Product Name")
        self.inventory_tree.heading("SKU", text="SKU"); self.inventory_tree.heading("Qty", text="Quantity")
        self.inventory_tree.column("ID", width=30, stretch=tk.NO)
        self.inventory_tree.grid(row=1, column=0, sticky="nsew")

    # --- Data and Refresh ---
    def refresh_suppliers_tree(self):
        for item in self.supplier_tree.get_children():
            self.supplier_tree.delete(item)
        
        self.cursor.execute("SELECT id, name, contact, phone FROM Suppliers")
        for row in self.cursor.fetchall():
            self.supplier_tree.insert('', tk.END, values=row)

    # --- Inventory Link Feature ---
    def on_supplier_select(self, event):
        selected_item = self.supplier_tree.focus()
        if selected_item:
            supplier_id = self.supplier_tree.item(selected_item, 'values')[0]
            supplier_name = self.supplier_tree.item(selected_item, 'values')[1]
            self.inventory_title.config(text=f"Inventory supplied by: {supplier_name}")
            self.load_supplier_inventory(supplier_id)
            self.app.inventory_module.search_entry.delete(0, tk.END) # Clear inventory filter
            self.app.inventory_module.refresh_tree(search_term=supplier_name) # Auto-filter main inventory
        else:
            self.inventory_title.config(text="Associated Inventory (Select a Supplier)")
            
    def load_supplier_inventory(self, supplier_id):
        for item in self.inventory_tree.get_children():
            self.inventory_tree.delete(item)
            
        self.cursor.execute("SELECT id, name, sku, quantity FROM Products WHERE supplier_id=?", (supplier_id,))
        for row in self.cursor.fetchall():
            self.inventory_tree.insert('', tk.END, values=row)

    # --- Supplier CRUD (Stubs for full implementation) ---
    def open_supplier_form(self, supplier_id=None):
        # Full Toplevel form logic for supplier entry/edit goes here
        messagebox.showinfo("Feature", f"Supplier form for {'editing' if supplier_id else 'adding'} is opened.")
        
    def edit_supplier(self):
        selected_id = self.supplier_tree.focus()
        if selected_id:
            self.open_supplier_form(self.supplier_tree.item(selected_id, 'values')[0])
    
    def delete_supplier(self):
        selected_id = self.supplier_tree.focus()
        if selected_id:
            supplier_name = self.supplier_tree.item(selected_id, 'values')[1]
            if messagebox.askyesno("Confirm", f"Delete supplier {supplier_name}? This will remove supplier links from products."):
                # Actual DB deletion logic
                supplier_pk = self.supplier_tree.item(selected_id, 'values')[0]
                self.cursor.execute("DELETE FROM Suppliers WHERE id=?", (supplier_pk,))
                self.conn.commit()
                self.refresh_suppliers_tree()
                self.app.inventory_module.refresh_tree()