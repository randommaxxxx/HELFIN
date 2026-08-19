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

    # Existing transactions table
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

    # Add transaction_type to existing databases.
    columns = [
        row[1]
        for row in cur.execute("PRAGMA table_info(transactions)").fetchall()
    ]

    if "transaction_type" not in columns:
        cur.execute("""
            ALTER TABLE transactions
            ADD COLUMN transaction_type TEXT DEFAULT 'expense'
        """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)

    c.commit()
    c.close()


def add_transaction(
    date,
    merchant,
    amount,
    category,
    payment_method="Other",
    note="",
    source="manual",
    transaction_type="expense"
):
    c = conn()

    c.execute("""
        INSERT INTO transactions
        (
            date,
            merchant,
            amount,
            category,
            payment_method,
            note,
            source,
            transaction_type
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        date,
        merchant,
        float(amount),
        category,
        payment_method,
        note,
        source,
        transaction_type
    ))

    c.commit()
    c.close()


def get_transactions():
    c = conn()

    df = pd.read_sql_query("""
        SELECT *
        FROM transactions
        ORDER BY date DESC, id DESC
    """, c)

    c.close()

    # Safety for older databases
    if "transaction_type" not in df.columns:
        df["transaction_type"] = "expense"

    df["transaction_type"] = (
        df["transaction_type"]
        .fillna("expense")
        .astype(str)
        .str.lower()
    )

    return df


def get_expenses():
    df = get_transactions()

    if df.empty:
        return df

    return df[df["transaction_type"] == "expense"].copy()


def get_income():
    df = get_transactions()

    if df.empty:
        return df

    return df[df["transaction_type"] == "income"].copy()


def get_total_expenses():
    df = get_expenses()

    if df.empty:
        return 0.0

    return float(df["amount"].sum())


def get_total_income():
    df = get_income()

    if df.empty:
        return 0.0

    return float(df["amount"].sum())


def get_balance():
    income = get_total_income()
    expenses = get_total_expenses()

    return income - expenses


def update_transaction(
    transaction_id,
    date,
    merchant,
    amount,
    category,
    payment_method="Other",
    note="",
    transaction_type="expense"
):
    c = conn()

    c.execute("""
        UPDATE transactions
        SET
            date=?,
            merchant=?,
            amount=?,
            category=?,
            payment_method=?,
            note=?,
            transaction_type=?
        WHERE id=?
    """, (
        date,
        merchant,
        float(amount),
        category,
        payment_method,
        note,
        transaction_type,
        int(transaction_id)
    ))

    c.commit()
    c.close()


def delete_transaction(transaction_id):
    c = conn()

    c.execute(
        "DELETE FROM transactions WHERE id=?",
        (int(transaction_id),)
    )

    c.commit()
    c.close()


def set_budget(amount):
    c = conn()

    c.execute("""
        INSERT INTO settings(key, value)
        VALUES('monthly_budget', ?)
        ON CONFLICT(key)
        DO UPDATE SET value=excluded.value
    """, (str(amount),))

    c.commit()
    c.close()


def get_budget():
    c = conn()

    row = c.execute("""
        SELECT value
        FROM settings
        WHERE key='monthly_budget'
    """).fetchone()

    c.close()

    return float(row[0]) if row else 0.0