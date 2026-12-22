"""Automated Invoice Generator
Install once:  pip install reportlab
Run:           python invoice_generator.py
"""
import csv
import os
from datetime import datetime

from reportlab.pdfgen import canvas

CUSTOMER_FILE = "customers.csv"
CUSTOMER_HEADERS = ["Phone", "Name", "Address"]
INVOICE_FILE = "invoices.csv"
INVOICE_HEADERS = [
    "Invoice No",
    "Date",
    "Phone",
    "Name",
    "Items",
    "Subtotal",
    "Discount %",
    "Discount",
    "GST %",
    "GST",
    "Total",
    "PDF File",
]
GST_RATE = 18  # percent


def load_customers():
    """Read customers as {phone: (name, address)}."""
    customers = {}
    if os.path.exists(CUSTOMER_FILE):
        with open(CUSTOMER_FILE, newline="", encoding="utf-8") as f:
            for row in csv.reader(f):
                if len(row) < 3 or row[:3] == CUSTOMER_HEADERS:
                    continue
                phone, name, address = row[0], row[1], row[2]
                customers[phone] = (name, address)
    return customers


def save_customers(customers):
    """Write all customer records with headers to customers.csv."""
    with open(CUSTOMER_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(CUSTOMER_HEADERS)
        for phone, (name, address) in customers.items():
            writer.writerow([phone, name, address])


def ask_text(prompt):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("This cannot be empty.")


def ask_number(prompt, low, high, kind=float):
    while True:
        try:
            value = kind(input(prompt))
            if low <= value <= high:
                return value
        except ValueError:
            pass
        print(f"Enter a number from {low} to {high}.")


def add_customer(customers, phone=None):
    phone = phone or ask_text("Phone number: ")
    name = ask_text("Name: ")
    address = ask_text("Address: ")
    customers[phone] = (name, address)  # same phone updates the record
    save_customers(customers)
    print("Customer saved.")
    return phone


def view_customers(customers):
    if not customers:
        print("No customers yet.")
    for phone, (name, address) in customers.items():
        print(f"{phone} | {name} | {address}")


def calculate(items, discount_percent):
    """Basic maths: amount, subtotal, discount, GST, total."""
    subtotal = sum(qty * price for _, qty, price in items)
    discount = subtotal * discount_percent / 100
    gst = (subtotal - discount) * GST_RATE / 100
    total = subtotal - discount + gst
    return subtotal, discount, gst, total


def make_pdf(number, name, phone, address, items, discount_percent):
    subtotal, discount, gst, total = calculate(items, discount_percent)
    filename = f"{number}.pdf"
    pdf = canvas.Canvas(filename)

    def row(y, a, b, c, d):
        pdf.drawString(50, y, a)
        pdf.drawRightString(330, y, b)
        pdf.drawRightString(430, y, c)
        pdf.drawRightString(545, y, d)

    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(50, 790, "INVOICE")
    pdf.setFont("Helvetica", 11)
    pdf.drawString(50, 765, f"Invoice No: {number}")
    pdf.drawString(50, 750, f"Date: {datetime.now():%d-%m-%Y}")
    pdf.drawString(50, 725, f"Bill to: {name} ({phone})")
    pdf.drawString(50, 710, address[:80])

    y = 675
    row(y, "Item", "Qty", "Price (Rs.)", "Amount (Rs.)")
    pdf.line(50, y - 6, 545, y - 6)
    y -= 25
    for item, qty, price in items:
        if y < 150:  # start a new page when this one is full
            pdf.showPage()
            pdf.setFont("Helvetica", 11)
            y = 790
        row(y, item[:35], str(qty), f"{price:.2f}", f"{qty * price:.2f}")
        y -= 20

    pdf.line(50, y, 545, y)
    for label, value in [
        ("Subtotal", subtotal),
        (f"Discount ({discount_percent:g}%)", -discount),
        (f"GST ({GST_RATE}%)", gst),
        ("TOTAL", total),
    ]:
        y -= 20
        pdf.drawRightString(430, y, label)
        pdf.drawRightString(545, y, f"{value:.2f}")
    pdf.save()
    return filename, total


def save_invoice(number, phone, name, items, discount_percent, filename):
    """Append an invoice summary record to invoices.csv."""
    subtotal, discount, gst, total = calculate(items, discount_percent)
    items_summary = "; ".join(
        f"{item} (x{qty} @ {price:.2f})" for item, qty, price in items
    )
    needs_header = not os.path.exists(INVOICE_FILE) or os.path.getsize(INVOICE_FILE) == 0
    with open(INVOICE_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if needs_header:
            writer.writerow(INVOICE_HEADERS)
        writer.writerow([
            number,
            f"{datetime.now():%d-%m-%Y %H:%M:%S}",
            phone,
            name,
            items_summary,
            f"{subtotal:.2f}",
            f"{discount_percent:g}",
            f"{discount:.2f}",
            f"{GST_RATE}",
            f"{gst:.2f}",
            f"{total:.2f}",
            filename,
        ])


def load_invoices():
    """Read saved invoice rows (excluding header) from invoices.csv."""
    if not os.path.exists(INVOICE_FILE):
        return []
    with open(INVOICE_FILE, newline="", encoding="utf-8") as f:
        return [r for r in csv.reader(f) if r and r != INVOICE_HEADERS]


def view_invoices():
    """Print saved invoice records from invoices.csv."""
    rows = load_invoices()
    if not rows:
        print("No invoices yet.")
        return
    for row in rows:
        print(f"{row[0]} | {row[1]} | {row[3]} ({row[2]}) | Rs. {row[10]} | {row[11]}")


def create_invoice(customers):
    phone = ask_text("Customer phone number: ")
    if phone not in customers:
        print("New customer, please add details.")
        add_customer(customers, phone)
    name, address = customers[phone]

    items = []
    while True:
        item = input("Item name (press Enter to finish): ").strip()
        if not item:
            break
        qty = ask_number("Quantity: ", 1, 100000, int)
        price = ask_number("Price per unit: ", 0, 10000000)
        items.append((item, qty, price))

    if not items:
        print("No items, invoice cancelled.")
        return

    discount = ask_number("Discount % (0 for none): ", 0, 100)
    number = f"INV-{datetime.now():%Y%m%d-%H%M%S}"
    filename, total = make_pdf(number, name, phone, address, items, discount)
    save_invoice(number, phone, name, items, discount, filename)
    print(f"Saved {filename} and recorded in {INVOICE_FILE}. Total: Rs. {total:.2f}")


def main():
    customers = load_customers()
    while True:
        print(
            "\n1. Add/update customer\n2. View customers\n"
            "3. Create invoice\n4. View invoices\n5. Exit"
        )
        choice = input("Choice: ").strip()
        if choice == "1":
            add_customer(customers)
        elif choice == "2":
            view_customers(customers)
        elif choice == "3":
            create_invoice(customers)
        elif choice == "4":
            view_invoices()
        elif choice == "5":
            break
        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main()
