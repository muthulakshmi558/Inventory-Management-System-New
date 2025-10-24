# main.py
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import pandas as pd
from datetime import datetime
import os

# ----------------- Colors -----------------
BG_COLOR = "#FFE4E1"          # soft bright pink background
BUTTON_COLOR = "#FFD700"       # bright yellow
BUTTON_HOVER = "#FFA500"       # bright orange hover
ALERT_COLOR = "#FF4500"        # red for low stock
ALERT_PULSE = "#FF6347"        # pulsing red
TEXT_COLOR = "#000000"
FLASH_SPEED = 500              # milliseconds
TABLE_HEADERS = {
    "stock": "#FF69B4",        # hot pink
    "suppliers": "#FFA500",    # orange
    "orders": "#FF7F50"        # light coral
}

# ----------------- Reports Folder -----------------
if not os.path.exists("reports"):
    os.makedirs("reports")

# ----------------- Database Setup -----------------
conn = sqlite3.connect('inventory.db')
c = conn.cursor()

c.execute('''
CREATE TABLE IF NOT EXISTS stock (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_name TEXT,
    quantity INTEGER,
    supplier TEXT,
    purchase_date TEXT,
    price REAL
)
''')

c.execute('''
CREATE TABLE IF NOT EXISTS suppliers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    supplier_name TEXT,
    contact TEXT,
    email TEXT
)
''')

c.execute('''
CREATE TABLE IF NOT EXISTS purchase_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER,
    supplier_id INTEGER,
    order_date TEXT,
    quantity INTEGER,
    status TEXT
)
''')
conn.commit()

# ----------------- Utilities -----------------
def export_to_excel(table_name):
    df = pd.read_sql_query(f"SELECT * FROM {table_name}", conn)
    filepath = f'reports/{table_name}.xlsx'
    df.to_excel(filepath, index=False)
    messagebox.showinfo("Export", f"{table_name}.xlsx exported successfully to 'reports/' folder!")

def low_stock_items(threshold=5):
    c.execute("SELECT item_name, quantity FROM stock WHERE quantity<=?", (threshold,))
    return c.fetchall()

# ----------------- Hover & Press Effects -----------------
def on_enter(e):
    e.widget['background'] = BUTTON_HOVER

def on_leave(e):
    e.widget['background'] = BUTTON_COLOR

def on_press(e):
    e.widget['relief'] = 'sunken'

def on_release(e):
    e.widget['relief'] = 'raised'

# ----------------- Flashing & Pulsating Low Stock Label -----------------
flash_state = True
def flash_label():
    global flash_state, scale
    low_items = low_stock_items()
    if low_items:
        flash_state = not flash_state
        scale = 1.2 if flash_state else 1.0
        low_stock_label.config(bg=ALERT_COLOR if flash_state else ALERT_PULSE,
                               font=("Arial", int(14*scale), "bold"),
                               text="⚠ Low Stock Alert ⚠")
        root.after(FLASH_SPEED, flash_label)
    else:
        low_stock_label.config(bg=BG_COLOR, text="")

def check_low_stock_popup():
    items = low_stock_items()
    if items:
        alert_text = "⚠ Low Stock Items ⚠\n\n" + "\n".join([f"{i[0]}: {i[1]}" for i in items])
        messagebox.showwarning("Low Stock Alert", alert_text)

# ----------------- Main App -----------------
root = tk.Tk()
root.title("Inventory Management System")
root.geometry("1250x750")
root.config(bg=BG_COLOR)

notebook = ttk.Notebook(root)
notebook.pack(fill='both', expand=True, pady=10)

# ----------------- Stock Tab -----------------
stock_tab = tk.Frame(notebook, bg=BG_COLOR)
notebook.add(stock_tab, text="Stock")

low_stock_label = tk.Label(stock_tab, text="", font=("Arial", 14, "bold"), fg="white", bg=BG_COLOR)
low_stock_label.pack(pady=5)
flash_label()

stock_table = ttk.Treeview(stock_tab, columns=("ID","Name","Qty","Supplier","Date","Price"), show="headings")
for col in stock_table['columns']:
    stock_table.heading(col, text=col)
    stock_table.column(col, width=120)
stock_table.pack(pady=10, fill='x')

# ----------------- Row Hover Effect -----------------
def on_row_enter(event, table):
    row_id = table.identify_row(event.y)
    if row_id:
        table.item(row_id, tags=("hover",))
        table.tag_configure("hover", background="#FFFFE0")  # light yellow hover

def on_row_leave(event, table):
    for row in table.get_children():
        table.item(row, tags=())
        table.tag_configure("hover", background="#FFF8DC")  # reset color

stock_table.bind("<Motion>", lambda e: on_row_enter(e, stock_table))
stock_table.bind("<Leave>", lambda e: on_row_leave(e, stock_table))

# ----------------- Buttons Animation -----------------
def animate_button(btn, colors=["#FFD700","#FFA500","#FF8C00","#FFD700"], idx=0):
    btn.config(bg=colors[idx])
    next_idx = (idx+1) % len(colors)
    root.after(500, lambda: animate_button(btn, colors, next_idx))

# ----------------- Stock Functions -----------------
def refresh_stock():
    for i in stock_table.get_children():
        stock_table.delete(i)
    c.execute("SELECT * FROM stock")
    for row in c.fetchall():
        stock_table.insert("", tk.END, values=row)
    flash_label()

def add_stock():
    def save_stock():
        name = name_entry.get()
        qty = qty_entry.get()
        supplier = supplier_entry.get()
        price = price_entry.get()
        date = datetime.now().strftime("%Y-%m-%d")
        if name and qty and supplier and price:
            c.execute("INSERT INTO stock (item_name, quantity, supplier, purchase_date, price) VALUES (?,?,?,?,?)",
                      (name, int(qty), supplier, date, float(price)))
            conn.commit()
            messagebox.showinfo("Success", "Stock added!")
            add_win.destroy()
            refresh_stock()
            check_low_stock_popup()
        else:
            messagebox.showerror("Error", "All fields required")
    add_win = tk.Toplevel(root)
    add_win.title("Add Stock")
    add_win.geometry("400x300")
    tk.Label(add_win, text="Item Name").pack()
    name_entry = tk.Entry(add_win); name_entry.pack()
    tk.Label(add_win, text="Quantity").pack()
    qty_entry = tk.Entry(add_win); qty_entry.pack()
    tk.Label(add_win, text="Supplier").pack()
    supplier_entry = tk.Entry(add_win); supplier_entry.pack()
    tk.Label(add_win, text="Price").pack()
    price_entry = tk.Entry(add_win); price_entry.pack()
    btn = tk.Button(add_win, text="Save", bg=BUTTON_COLOR, command=save_stock)
    btn.pack(pady=10)
    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    btn.bind("<ButtonPress-1>", on_press)
    btn.bind("<ButtonRelease-1>", on_release)
    animate_button(btn)

btn_frame = tk.Frame(stock_tab, bg=BG_COLOR)
btn_frame.pack(pady=5)
add_btn = tk.Button(btn_frame, text="Add Stock", bg=BUTTON_COLOR, command=add_stock)
add_btn.pack(side='left', padx=10)
add_btn.bind("<Enter>", on_enter)
add_btn.bind("<Leave>", on_leave)
add_btn.bind("<ButtonPress-1>", on_press)
add_btn.bind("<ButtonRelease-1>", on_release)
animate_button(add_btn)

export_btn = tk.Button(btn_frame, text="Export Stock", bg=BUTTON_COLOR, command=lambda: export_to_excel("stock"))
export_btn.pack(side='left', padx=10)
export_btn.bind("<Enter>", on_enter)
export_btn.bind("<Leave>", on_leave)
export_btn.bind("<ButtonPress-1>", on_press)
export_btn.bind("<ButtonRelease-1>", on_release)
animate_button(export_btn)

# ----------------- Suppliers Tab -----------------
supplier_tab = tk.Frame(notebook, bg=BG_COLOR)
notebook.add(supplier_tab, text="Suppliers")

supplier_table = ttk.Treeview(supplier_tab, columns=("ID","Name","Contact","Email"), show="headings")
for col in supplier_table['columns']:
    supplier_table.heading(col, text=col)
    supplier_table.column(col, width=150)
supplier_table.pack(pady=20, fill='x')

supplier_table.bind("<Motion>", lambda e: on_row_enter(e, supplier_table))
supplier_table.bind("<Leave>", lambda e: on_row_leave(e, supplier_table))

def refresh_supplier():
    for i in supplier_table.get_children():
        supplier_table.delete(i)
    c.execute("SELECT * FROM suppliers")
    for row in c.fetchall():
        supplier_table.insert("", tk.END, values=row)

def add_supplier():
    def save_supplier():
        name = name_entry.get()
        contact = contact_entry.get()
        email = email_entry.get()
        if name and contact and email:
            c.execute("INSERT INTO suppliers (supplier_name, contact, email) VALUES (?,?,?)",
                      (name, contact, email))
            conn.commit()
            messagebox.showinfo("Success", "Supplier added!")
            add_win.destroy()
            refresh_supplier()
        else:
            messagebox.showerror("Error", "All fields required")
    add_win = tk.Toplevel(root)
    add_win.title("Add Supplier")
    add_win.geometry("400x250")
    tk.Label(add_win, text="Supplier Name").pack()
    name_entry = tk.Entry(add_win); name_entry.pack()
    tk.Label(add_win, text="Contact").pack()
    contact_entry = tk.Entry(add_win); contact_entry.pack()
    tk.Label(add_win, text="Email").pack()
    email_entry = tk.Entry(add_win); email_entry.pack()
    btn = tk.Button(add_win, text="Save", bg=BUTTON_COLOR, command=save_supplier)
    btn.pack(pady=10)
    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    btn.bind("<ButtonPress-1>", on_press)
    btn.bind("<ButtonRelease-1>", on_release)
    animate_button(btn)

btn_frame2 = tk.Frame(supplier_tab, bg=BG_COLOR)
btn_frame2.pack(pady=5)
add_sup_btn = tk.Button(btn_frame2, text="Add Supplier", bg=BUTTON_COLOR, command=add_supplier)
add_sup_btn.pack(side='left', padx=10)
add_sup_btn.bind("<Enter>", on_enter)
add_sup_btn.bind("<Leave>", on_leave)
add_sup_btn.bind("<ButtonPress-1>", on_press)
add_sup_btn.bind("<ButtonRelease-1>", on_release)
animate_button(add_sup_btn)

export_sup_btn = tk.Button(btn_frame2, text="Export Suppliers", bg=BUTTON_COLOR, command=lambda: export_to_excel("suppliers"))
export_sup_btn.pack(side='left', padx=10)
export_sup_btn.bind("<Enter>", on_enter)
export_sup_btn.bind("<Leave>", on_leave)
export_sup_btn.bind("<ButtonPress-1>", on_press)
export_sup_btn.bind("<ButtonRelease-1>", on_release)
animate_button(export_sup_btn)

# ----------------- Purchase Orders Tab -----------------
orders_tab = tk.Frame(notebook, bg=BG_COLOR)
notebook.add(orders_tab, text="Purchase Orders")

orders_table = ttk.Treeview(orders_tab, columns=("ID","Item","Supplier","Date","Qty","Status"), show="headings")
for col in orders_table['columns']:
    orders_table.heading(col, text=col)
    orders_table.column(col, width=120)
orders_table.pack(pady=20, fill='x')

orders_table.bind("<Motion>", lambda e: on_row_enter(e, orders_table))
orders_table.bind("<Leave>", lambda e: on_row_leave(e, orders_table))

def refresh_orders():
    for i in orders_table.get_children():
        orders_table.delete(i)
    c.execute('''
        SELECT po.id, s.item_name, sp.supplier_name, po.order_date, po.quantity, po.status
        FROM purchase_orders po
        LEFT JOIN stock s ON po.item_id = s.id
        LEFT JOIN suppliers sp ON po.supplier_id = sp.id
    ''')
    for row in c.fetchall():
        orders_table.insert("", tk.END, values=row)

def add_order():
    def save_order():
        item = item_var.get().split("-")[0]
        supplier = supplier_var.get().split("-")[0]
        qty = qty_entry.get()
        status = status_var.get()
        date = datetime.now().strftime("%Y-%m-%d")
        if item and supplier and qty and status:
            c.execute("INSERT INTO purchase_orders (item_id, supplier_id, order_date, quantity, status) VALUES (?,?,?,?,?)",
                      (item, supplier, date, int(qty), status))
            conn.commit()
            messagebox.showinfo("Success", "Order added!")
            add_win.destroy()
            refresh_orders()
        else:
            messagebox.showerror("Error", "All fields required")
    add_win = tk.Toplevel(root)
    add_win.title("Add Order")
    add_win.geometry("400x300")
    tk.Label(add_win, text="Select Item").pack()
    item_var = tk.StringVar()
    item_menu = ttk.Combobox(add_win, textvariable=item_var)
    c.execute("SELECT id, item_name FROM stock")
    items = c.fetchall()
    item_menu['values'] = [f"{i[0]}-{i[1]}" for i in items]
    item_menu.pack()
    
    tk.Label(add_win, text="Select Supplier").pack()
    supplier_var = tk.StringVar()
    supplier_menu = ttk.Combobox(add_win, textvariable=supplier_var)
    c.execute("SELECT id, supplier_name FROM suppliers")
    suppliers = c.fetchall()
    supplier_menu['values'] = [f"{s[0]}-{s[1]}" for s in suppliers]
    supplier_menu.pack()
    
    tk.Label(add_win, text="Quantity").pack()
    qty_entry = tk.Entry(add_win); qty_entry.pack()
    
    tk.Label(add_win, text="Status").pack()
    status_var = tk.StringVar()
    status_menu = ttk.Combobox(add_win, textvariable=status_var, values=["Pending","Received"])
    status_menu.pack()
    
    btn = tk.Button(add_win, text="Save Order", bg=BUTTON_COLOR, command=save_order)
    btn.pack(pady=10)
    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    btn.bind("<ButtonPress-1>", on_press)
    btn.bind("<ButtonRelease-1>", on_release)
    animate_button(btn)

btn_frame3 = tk.Frame(orders_tab, bg=BG_COLOR)
btn_frame3.pack(pady=5)
add_order_btn = tk.Button(btn_frame3, text="Add Order", bg=BUTTON_COLOR, command=add_order)
add_order_btn.pack(side='left', padx=10)
add_order_btn.bind("<Enter>", on_enter)
add_order_btn.bind("<Leave>", on_leave)
add_order_btn.bind("<ButtonPress-1>", on_press)
add_order_btn.bind("<ButtonRelease-1>", on_release)
animate_button(add_order_btn)

export_order_btn = tk.Button(btn_frame3, text="Export Orders", bg=BUTTON_COLOR, command=lambda: export_to_excel("purchase_orders"))
export_order_btn.pack(side='left', padx=10)
export_order_btn.bind("<Enter>", on_enter)
export_order_btn.bind("<Leave>", on_leave)
export_order_btn.bind("<ButtonPress-1>", on_press)
export_order_btn.bind("<ButtonRelease-1>", on_release)
animate_button(export_order_btn)

# ----------------- Run App -----------------
refresh_stock()
refresh_supplier()
refresh_orders()
check_low_stock_popup()
root.mainloop()
