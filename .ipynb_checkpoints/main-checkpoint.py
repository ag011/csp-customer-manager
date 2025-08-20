#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSP Customer Manager - Offline Windows App
Features:
- Local SQLite storage (customers + visits) saved in ./data/csp_data.db
- Add customers (Name, Phone, Aadhaar, Account No, Address, Notes)
- Log visits and auto-popup last visit info
- Call and WhatsApp buttons (opens dialer / WhatsApp Desktop or Browser)
- Search by name/phone/account and quick actions
- Export CSV and Daily automatic DB backup (./backup/YYYY-MM-DD/)
- Lightweight, runs offline
"""
import os
import sqlite3
import csv
from datetime import datetime, date
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import webbrowser
from pathlib import Path

APP_NAME = "CSP Customer Manager"
DATA_DIR = Path("./data")
BACKUP_DIR = Path("./backup")
DB_PATH = DATA_DIR / "csp_data.db"

def ensure_dirs():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

def connect_db():
    ensure_dirs()
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT UNIQUE NOT NULL,
        aadhaar TEXT,
        account_no TEXT,
        address TEXT,
        notes TEXT,
        created_at TEXT NOT NULL DEFAULT (DATE('now')),
        updated_at TEXT NOT NULL DEFAULT (DATE('now'))
    );
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS visits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        visit_time TEXT NOT NULL DEFAULT (DATETIME('now')),
        purpose TEXT,
        FOREIGN KEY(customer_id) REFERENCES customers(id) ON DELETE CASCADE
    );
    """)
    conn.commit()
    return conn

def normalize_phone(phone: str) -> str:
    p = "".join(ch for ch in phone if ch.isdigit())
    # if it's 10 digits (India), prepend 91 for wa link usage (without plus)
    return p

def last_visit_for(conn, customer_id):
    cur = conn.cursor()
    cur.execute("SELECT visit_time FROM visits WHERE customer_id=? ORDER BY datetime(visit_time) DESC LIMIT 1", (customer_id,))
    row = cur.fetchone()
    return row[0] if row else None

def add_visit(conn, customer_id, purpose=""):
    cur = conn.cursor()
    cur.execute("INSERT INTO visits (customer_id, purpose) VALUES (?,?)", (customer_id, purpose))
    conn.commit()

def find_customer_by_phone(conn, phone):
    cur = conn.cursor()
    cur.execute("SELECT id, name, phone, aadhaar, account_no, address, notes FROM customers WHERE phone=?", (phone,))
    return cur.fetchone()

def export_customers_csv(conn, out_path):
    cur = conn.cursor()
    cur.execute("""
        SELECT c.id, c.name, c.phone, c.aadhaar, c.account_no, c.address, c.notes,
               (SELECT MAX(visit_time) FROM visits v WHERE v.customer_id = c.id) AS last_visit
        FROM customers c ORDER BY c.name COLLATE NOCASE;
    """)
    rows = cur.fetchall()
    headers = ["ID","Name","Phone","Aadhaar","Account No","Address","Notes","Last Visit"]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

def daily_backup():
    today = date.today().isoformat()
    dest_dir = BACKUP_DIR / today
    dest_dir.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        # copy db
        import shutil
        shutil.copy2(DB_PATH, dest_dir / "csp_data.db")
        # simple success; ignore errors

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("980x640")
        self.conn = connect_db()
        daily_backup()

        self._build_ui()

    def _build_ui(self):
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=10, pady=10)

        # Tabs
        self.tab_register = ttk.Frame(nb)
        self.tab_visit = ttk.Frame(nb)
        self.tab_search = ttk.Frame(nb)
        self.tab_reports = ttk.Frame(nb)

        nb.add(self.tab_register, text="Register Customer")
        nb.add(self.tab_visit, text="Log Visit / Quick Call")
        nb.add(self.tab_search, text="Search & Actions")
        nb.add(self.tab_reports, text="Reports & Backup")

        self._build_register_tab()
        self._build_visit_tab()
        self._build_search_tab()
        self._build_reports_tab()

    # ---------- Register Tab ----------
    def _build_register_tab(self):
        frm = self.tab_register
        pad = {"padx":6, "pady":6}

        labels = ["Name*", "Phone* (10 digits)", "Aadhaar", "Account No", "Address", "Notes"]
        self.entry = {}
        for i, lbl in enumerate(labels):
            ttk.Label(frm, text=lbl).grid(row=i, column=0, sticky="e", **pad)
            if lbl in ["Address", "Notes"]:
                txt = tk.Text(frm, height=3, width=50)
                txt.grid(row=i, column=1, sticky="w", **pad)
                self.entry[lbl] = txt
            else:
                ent = ttk.Entry(frm, width=50)
                ent.grid(row=i, column=1, sticky="w", **pad)
                self.entry[lbl] = ent

        btns = ttk.Frame(frm)
        btns.grid(row=len(labels), column=0, columnspan=2, sticky="w", **pad)
        ttk.Button(btns, text="Save / Update", command=self.save_customer).pack(side="left", padx=4)
        ttk.Button(btns, text="Clear", command=self.clear_register_form).pack(side="left", padx=4)

        note = ("Tip: Phone should be unique. If same phone exists, Save/Update will update that record.")
        ttk.Label(frm, text=note, foreground="gray").grid(row=len(labels)+1, column=0, columnspan=2, sticky="w", **pad)

    def clear_register_form(self):
        for k, widget in self.entry.items():
            if isinstance(widget, tk.Text):
                widget.delete("1.0", tk.END)
            else:
                widget.delete(0, tk.END)

    def save_customer(self):
        name = self.entry["Name*"].get().strip()
        phone = normalize_phone(self.entry["Phone* (10 digits)"].get().strip())
        aadhaar = self.entry["Aadhaar"].get().strip()
        account_no = self.entry["Account No"].get().strip()
        address = self.entry["Address"].get("1.0", tk.END).strip()
        notes = self.entry["Notes"].get("1.0", tk.END).strip()

        if not name or not phone:
            messagebox.showwarning("Missing", "Name and Phone are required.")
            return
        if len(phone) < 10:
            messagebox.showwarning("Phone", "Please enter at least 10 digits.")
            return

        cur = self.conn.cursor()
        # upsert-like behavior
        cur.execute("SELECT id FROM customers WHERE phone=?", (phone,))
        row = cur.fetchone()
        if row:
            cur.execute("""
                UPDATE customers
                SET name=?, aadhaar=?, account_no=?, address=?, notes=?, updated_at=DATETIME('now')
                WHERE phone=?
            """, (name, aadhaar, account_no, address, notes, phone))
            self.conn.commit()
            messagebox.showinfo("Updated", f"Customer updated: {name}")
        else:
            cur.execute("""
                INSERT INTO customers (name, phone, aadhaar, account_no, address, notes)
                VALUES (?,?,?,?,?,?)
            """, (name, phone, aadhaar, account_no, address, notes))
            self.conn.commit()
            messagebox.showinfo("Saved", f"Customer added: {name}")

    # ---------- Visit Tab ----------
    def _build_visit_tab(self):
        frm = self.tab_visit
        pad = {"padx":6, "pady":6}

        ttk.Label(frm, text="Phone / Account / Aadhaar").grid(row=0, column=0, sticky="e", **pad)
        self.visit_query = ttk.Entry(frm, width=50)
        self.visit_query.grid(row=0, column=1, sticky="w", **pad)

        ttk.Label(frm, text="Purpose / Notes (optional)").grid(row=1, column=0, sticky="e", **pad)
        self.visit_purpose = ttk.Entry(frm, width=50)
        self.visit_purpose.grid(row=1, column=1, sticky="w", **pad)

        act = ttk.Frame(frm)
        act.grid(row=2, column=0, columnspan=2, sticky="w", **pad)
        ttk.Button(act, text="Find & Log Visit", command=self.log_visit_flow).pack(side="left", padx=4)
        ttk.Button(act, text="Call", command=self.call_from_visit).pack(side="left", padx=4)
        ttk.Button(act, text="WhatsApp", command=self.wa_from_visit).pack(side="left", padx=4)

        self.visit_info = ttk.Label(frm, text="", foreground="blue")
        self.visit_info.grid(row=3, column=0, columnspan=2, sticky="w", **pad)

    def _search_customer_any(self, q):
        q = q.strip()
        qdigits = "".join(ch for ch in q if ch.isdigit())
        cur = self.conn.cursor()
        # try phone full
        cur.execute("SELECT id,name,phone,account_no,aadhaar FROM customers WHERE phone=?",(qdigits,))
        row = cur.fetchone()
        if row: return row
        # try account
        cur.execute("SELECT id,name,phone,account_no,aadhaar FROM customers WHERE account_no=?",(q,))
        row = cur.fetchone()
        if row: return row
        # try aadhaar
        cur.execute("SELECT id,name,phone,account_no,aadhaar FROM customers WHERE aadhaar=?",(qdigits,))
        row = cur.fetchone()
        return row

    def log_visit_flow(self):
        q = self.visit_query.get().strip()
        if not q:
            messagebox.showwarning("Input", "Enter Phone/Account/Aadhaar to find customer.")
            return
        row = self._search_customer_any(q)
        if not row:
            self.visit_info.config(text="Customer not found. Please register first.")
            return
        cid, name, phone, account_no, aadhaar = row
        # popup last visit
        last = last_visit_for(self.conn, cid)
        if last:
            messagebox.showinfo("Last Visit", f"{name} last visited on: {last}")
        else:
            messagebox.showinfo("First Visit", f"This seems to be {name}'s first recorded visit.")
        # add new visit
        purpose = self.visit_purpose.get().strip()
        add_visit(self.conn, cid, purpose)
        self.visit_info.config(text=f"Visit logged for {name} at {datetime.now().strftime('%Y-%m-%d %H:%M')}")

    def call_from_visit(self):
        q = self.visit_query.get().strip()
        row = self._search_customer_any(q) if q else None
        if not row:
            messagebox.showwarning("Call", "Find a customer first (Phone/Account/Aadhaar).")
            return
        _, name, phone, *_ = row
        if not phone:
            messagebox.showwarning("Call", "No phone on file.")
            return
        webbrowser.open(f"tel:{phone}")

    def wa_from_visit(self):
        q = self.visit_query.get().strip()
        row = self._search_customer_any(q) if q else None
        if not row:
            messagebox.showwarning("WhatsApp", "Find a customer first (Phone/Account/Aadhaar).")
            return
        _, name, phone, *_ = row
        digits = "".join(ch for ch in phone if ch.isdigit())
        if len(digits) < 10:
            messagebox.showwarning("WhatsApp", "Phone number looks incomplete.")
            return
        # For wa.me, use country code without '+'; default to 91 if 10 digits
        if len(digits) == 10:
            wa_num = "91" + digits
        else:
            wa_num = digits
        default_msg = f"Hello {name}, this is a reminder from {APP_NAME}."
        url = f"https://wa.me/{wa_num}?text={default_msg}"
        webbrowser.open(url)

    # ---------- Search Tab ----------
    def _build_search_tab(self):
        frm = self.tab_search
        pad = {"padx":6, "pady":6}

        ttk.Label(frm, text="Search (Name / Phone / Account / Aadhaar)").grid(row=0, column=0, sticky="e", **pad)
        self.search_q = ttk.Entry(frm, width=50)
        self.search_q.grid(row=0, column=1, sticky="w", **pad)
        ttk.Button(frm, text="Search", command=self.run_search).grid(row=0, column=2, sticky="w", **pad)

        cols = ("id","name","phone","account_no","aadhaar","last_visit")
        self.tree = ttk.Treeview(frm, columns=cols, show="headings", height=16)
        for c in cols:
            self.tree.heading(c, text=c.title())
            self.tree.column(c, width=140 if c!="name" else 180, anchor="w")
        self.tree.grid(row=1, column=0, columnspan=3, sticky="nsew", **pad)

        # Scrollbars
        vsb = ttk.Scrollbar(frm, orient="vertical", command=self.tree.yview)
        vsb.grid(row=1, column=3, sticky="ns")
        self.tree.configure(yscrollcommand=vsb.set)

        # Quick actions
        qa = ttk.Frame(frm)
        qa.grid(row=2, column=0, columnspan=3, sticky="w", **pad)
        ttk.Button(qa, text="Log Visit", command=self.quick_log_visit).pack(side="left", padx=4)
        ttk.Button(qa, text="Call", command=self.quick_call).pack(side="left", padx=4)
        ttk.Button(qa, text="WhatsApp", command=self.quick_wa).pack(side="left", padx=4)
        ttk.Button(qa, text="Edit Selected", command=self.quick_edit).pack(side="left", padx=4)

        frm.rowconfigure(1, weight=1)
        frm.columnconfigure(1, weight=1)

    def run_search(self):
        q = self.search_q.get().strip()
        cur = self.conn.cursor()
        if not q:
            cur.execute("""
                SELECT c.id, c.name, c.phone, c.account_no, c.aadhaar,
                       (SELECT MAX(visit_time) FROM visits v WHERE v.customer_id = c.id) as last_visit
                FROM customers c ORDER BY c.name COLLATE NOCASE
                LIMIT 300;
            """)
        else:
            like = f"%{q}%"
            qdigits = "".join(ch for ch in q if ch.isdigit())
            cur.execute("""
                SELECT c.id, c.name, c.phone, c.account_no, c.aadhaar,
                       (SELECT MAX(visit_time) FROM visits v WHERE v.customer_id = c.id) as last_visit
                FROM customers c
                WHERE c.name LIKE ? OR c.account_no LIKE ? OR c.phone LIKE ? OR c.aadhaar LIKE ?
                ORDER BY c.name COLLATE NOCASE
                LIMIT 300;
            """, (like, like, f"%{qdigits}%", f"%{qdigits}%"))
        rows = cur.fetchall()
        for i in self.tree.get_children():
            self.tree.delete(i)
        for r in rows:
            self.tree.insert("", "end", values=r)

    def _get_selected(self):
        sel = self.tree.selection()
        if not sel:
            return None
        vals = self.tree.item(sel[0])["values"]
        return vals  # (id, name, phone, account_no, aadhaar, last_visit)

    def quick_log_visit(self):
        item = self._get_selected()
        if not item:
            messagebox.showwarning("Select", "Select a customer in the table.")
            return
        cid, name, phone, *_ = item
        last = last_visit_for(self.conn, cid)
        if last:
            messagebox.showinfo("Last Visit", f"{name} last visited on: {last}")
        else:
            messagebox.showinfo("First Visit", f"This seems to be {name}'s first recorded visit.")
        add_visit(self.conn, cid, "Quick log")
        self.run_search()

    def quick_call(self):
        item = self._get_selected()
        if not item:
            messagebox.showwarning("Select", "Select a customer in the table.")
            return
        _, name, phone, *_ = item
        if not phone:
            messagebox.showwarning("Call", "No phone on file.")
            return
        webbrowser.open(f"tel:{phone}")

    def quick_wa(self):
        item = self._get_selected()
        if not item:
            messagebox.showwarning("Select", "Select a customer in the table.")
            return
        _, name, phone, *_ = item
        digits = "".join(ch for ch in phone if ch.isdigit())
        if len(digits) == 10:
            wa_num = "91" + digits
        else:
            wa_num = digits
        default_msg = f"Hello {name}, this is a reminder from {APP_NAME}."
        url = f"https://wa.me/{wa_num}?text={default_msg}"
        webbrowser.open(url)

    def quick_edit(self):
        item = self._get_selected()
        if not item:
            messagebox.showwarning("Select", "Select a customer in the table.")
            return
        cid, name, phone, account_no, aadhaar, last_visit = item
        # open simple edit dialog
        dlg = tk.Toplevel(self)
        dlg.title(f"Edit: {name}")
        pad = {"padx":6,"pady":6}
        ttk.Label(dlg, text="Name").grid(row=0, column=0, sticky="e", **pad)
        e_name = ttk.Entry(dlg, width=40)
        e_name.insert(0, name)
        e_name.grid(row=0, column=1, **pad)

        ttk.Label(dlg, text="Phone").grid(row=1, column=0, sticky="e", **pad)
        e_phone = ttk.Entry(dlg, width=40)
        e_phone.insert(0, phone)
        e_phone.grid(row=1, column=1, **pad)

        ttk.Label(dlg, text="Account No").grid(row=2, column=0, sticky="e", **pad)
        e_acc = ttk.Entry(dlg, width=40)
        e_acc.insert(0, account_no if account_no else "")
        e_acc.grid(row=2, column=1, **pad)

        ttk.Label(dlg, text="Aadhaar").grid(row=3, column=0, sticky="e", **pad)
        e_aad = ttk.Entry(dlg, width=40)
        e_aad.insert(0, aadhaar if aadhaar else "")
        e_aad.grid(row=3, column=1, **pad)

        def save_edit():
            new_name = e_name.get().strip()
            new_phone = normalize_phone(e_phone.get().strip())
            new_acc = e_acc.get().strip()
            new_aad = e_aad.get().strip()
            if not new_name or not new_phone:
                messagebox.showwarning("Missing", "Name and Phone required.")
                return
            cur = self.conn.cursor()
            # check phone unique except current
            cur.execute("SELECT id FROM customers WHERE phone=? AND id<>?", (new_phone, cid))
            if cur.fetchone():
                messagebox.showerror("Phone Exists", "Another customer already has this phone.")
                return
            cur.execute("""
                UPDATE customers SET name=?, phone=?, account_no=?, aadhaar=?, updated_at=DATETIME('now')
                WHERE id=?
            """, (new_name, new_phone, new_acc, new_aad, cid))
            self.conn.commit()
            messagebox.showinfo("Saved", "Customer updated.")
            dlg.destroy()
            self.run_search()

        ttk.Button(dlg, text="Save", command=save_edit).grid(row=4, column=0, columnspan=2, **pad)

    # ---------- Reports Tab ----------
    def _build_reports_tab(self):
        frm = self.tab_reports
        pad = {"padx":6, "pady":6}

        ttk.Button(frm, text="Export Customers CSV...", command=self.export_csv).grid(row=0, column=0, sticky="w", **pad)
        ttk.Button(frm, text="Backup Now", command=self.manual_backup).grid(row=0, column=1, sticky="w", **pad)

        info = ("Backups are stored in ./backup/YYYY-MM-DD/.\n"
                "CSV export lets you open data in Excel.\n"
                "Note: For calls, Windows must be paired to your phone (Phone Link). "
                "For WhatsApp, install WhatsApp Desktop or it opens in browser.")
        ttk.Label(frm, text=info, foreground="gray").grid(row=1, column=0, columnspan=2, sticky="w", **pad)

    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV","*.csv")], title="Export Customers CSV")
        if not path:
            return
        try:
            export_customers_csv(self.conn, path)
            messagebox.showinfo("Exported", f"CSV exported to:\n{path}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export: {e}")

    def manual_backup(self):
        try:
            daily_backup()
            messagebox.showinfo("Backup", "Backup created in ./backup/<today>/")
        except Exception as e:
            messagebox.showerror("Backup", f"Failed: {e}")

if __name__ == "__main__":
    app = App()
    app.mainloop()
