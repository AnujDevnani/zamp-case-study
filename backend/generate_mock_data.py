import os
import sqlite3
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from PIL import Image, ImageDraw, ImageFont

def init_po_db(db_path="pos.db"):
    if os.path.exists(db_path):
        os.remove(db_path)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE purchase_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            po_number TEXT UNIQUE,
            vendor_name TEXT,
            total_amount REAL,
            status TEXT
        )
    """)
    
    # Insert mock POs covering our edge cases
    pos = [
        ("PO-1001", "Acme Corp", 5000.0, "OPEN"), # Happy path
        ("PO-1002", "Globex Inc", 10000.0, "OPEN"), # For Split PO (we'll invoice 6k and 4k)
        ("PO-1003", "Stark Industries", 4900.0, "OPEN"), # Tolerance mismatch (we'll invoice 5000)
    ]
    cursor.executemany("INSERT INTO purchase_orders (po_number, vendor_name, total_amount, status) VALUES (?, ?, ?, ?)", pos)
    conn.commit()
    conn.close()
    print(f"Created PO Database at {db_path}")

def generate_pdf(filename, text_lines):
    c = canvas.Canvas(filename, pagesize=letter)
    y = 750
    for line in text_lines:
        c.drawString(50, y, line)
        y -= 20
    c.save()
    print(f"Created PDF: {filename}")

def generate_scanned_image(filename, text_lines):
    img = Image.new('RGB', (800, 1000), color=(255, 255, 255))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 20)
    except IOError:
        font = ImageFont.load_default()
    y = 50
    for line in text_lines:
        d.text((50, y), line, fill=(0, 0, 0), font=font)
        y += 30
    
    # add noise to simulate scan
    import random
    for _ in range(5000):
        x = random.randint(0, 799)
        y = random.randint(0, 999)
        d.point((x, y), fill=(100, 100, 100))
        
    img.save(filename)
    print(f"Created Scanned Image: {filename}")

def main():
    data_dir = "mock_data"
    os.makedirs(data_dir, exist_ok=True)
    
    init_po_db(os.path.join(data_dir, "pos.db"))
    
    # Happy Path
    generate_pdf(os.path.join(data_dir, "inv_1_happy.pdf"), [
        "INVOICE",
        "Vendor: Acme Corp",
        "Date: 2026-07-16",
        "Invoice No: INV-9901",
        "PO Ref: PO-1001",
        "",
        "Items:",
        "1. Server Hardware - $5000.00",
        "",
        "Total: $5000.00"
    ])
    
    # Split PO
    generate_pdf(os.path.join(data_dir, "inv_2_split.pdf"), [
        "INVOICE",
        "Vendor: Globex Inc",
        "Date: 2026-07-16",
        "Invoice No: INV-9902",
        "PO Ref: PO-1002",
        "",
        "Items:",
        "1. Consulting Phase 1 - $6000.00",
        "",
        "Total: $6000.00"
    ])

    # Tolerance
    generate_pdf(os.path.join(data_dir, "inv_3_tolerance.pdf"), [
        "INVOICE",
        "Vendor: Stark Industries",
        "Date: 2026-07-17",
        "Invoice No: INV-9903",
        "PO Ref: PO-1003",
        "",
        "Items:",
        "1. Arc Reactor Parts - $5000.00", 
        "Note: $100 shipping added.",
        "",
        "Total: $5000.00"
    ])

    # Scanned Image
    generate_scanned_image(os.path.join(data_dir, "inv_4_scanned.png"), [
        "INVOICE",
        "Vendor: Acme Corp",
        "Date: 2026-07-18",
        "Invoice No: INV-9904",
        "PO Ref: PO-1001",
        "",
        "Items:",
        "1. Support contract - $1500.00",
        "",
        "Total: $1500.00"
    ])

if __name__ == "__main__":
    main()
