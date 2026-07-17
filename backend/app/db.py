import sqlite3
import os
from typing import List, Dict

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "mock_data", "pos.db")
HISTORY_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "mock_data", "history.db")

def get_all_pos() -> List[Dict]:
    if not os.path.exists(DB_PATH):
        return []
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM purchase_orders")
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]

def init_history_db():
    conn = sqlite3.connect(HISTORY_DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS runs (
            run_id TEXT PRIMARY KEY,
            file_name TEXT,
            vendor_name TEXT,
            total_amount REAL,
            decision TEXT,
            matched_po TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    # Add matched_po column to existing table if it doesn't exist
    try:
        cursor.execute("ALTER TABLE runs ADD COLUMN matched_po TEXT")
    except sqlite3.OperationalError:
        pass # Column already exists
    conn.commit()
    conn.close()

def save_run(run_id: str, file_name: str, vendor_name: str, total_amount: float, decision: str, matched_po: str = None):
    conn = sqlite3.connect(HISTORY_DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO runs (run_id, file_name, vendor_name, total_amount, decision, matched_po)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (run_id, file_name, vendor_name, total_amount, decision, matched_po))
    conn.commit()
    conn.close()

def get_invoiced_amount_for_po(po_number: str) -> float:
    if not po_number or not os.path.exists(HISTORY_DB_PATH):
        return 0.0
    conn = sqlite3.connect(HISTORY_DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT SUM(total_amount) FROM runs WHERE matched_po = ? AND decision = 'APPROVE'", (po_number,))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result and result[0] is not None else 0.0

def get_run_history():
    if not os.path.exists(HISTORY_DB_PATH):
        return []
    conn = sqlite3.connect(HISTORY_DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM runs ORDER BY timestamp DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]
