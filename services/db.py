import sqlite3
from pathlib import Path
import pandas as pd

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "helfin.db"

def conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DB_PATH)

def init_db():
    c = conn()
    cur = c.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            merchant TEXT NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            payment_method TEXT,
            note TEXT,
            source TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)
    c.commit()
    c.close()

def add_transaction(date, merchant, amount, category, payment_method="Other", note="", source="manual"):
    c = conn()
    c.execute("""INSERT INTO transactions
        (date, merchant, amount, category, payment_method, note, source)
        VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (date, merchant, float(amount), category, payment_method, note, source))
    c.commit()
    c.close()

def get_transactions():
    c = conn()
    df = pd.read_sql_query("SELECT * FROM transactions ORDER BY date DESC, id DESC", c)
    c.close()
    return df

def delete_transaction(transaction_id):
    c = conn()
    c.execute("DELETE FROM transactions WHERE id=?", (transaction_id,))
    c.commit()
    c.close()

def set_budget(amount):
    c = conn()
    c.execute("INSERT INTO settings(key,value) VALUES('monthly_budget',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (str(amount),))
    c.commit()
    c.close()

def get_budget():
    c = conn()
    row = c.execute("SELECT value FROM settings WHERE key='monthly_budget'").fetchone()
    c.close()
    return float(row[0]) if row else 0.0
