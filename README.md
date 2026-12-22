# Automated Invoice Generator

A Python invoice generator with both a **Streamlit web GUI** (`app.py`) and an **interactive CLI** (`invoice generate.py`). It manages customer details and invoice history in CSV files and generates itemized PDF invoices with discount and GST (`18%`) calculations.

## Features

- **Customer Management (`customers.csv`)**: Add, update, view, and download customer records (`Phone`, `Name`, `Address`).
- **Itemized Invoice Creation**: Add multiple line items (`Item`, `Qty`, `Price`), apply percentage discounts, and automatically calculate Subtotal, Discount, GST (`18%`), and Total.
- **PDF Generation**: Generates formatted `INV-YYYYMMDD-HHMMSS.pdf` invoices using ReportLab.
- **Invoice History (`invoices.csv`)**: Records every generated invoice with itemized summaries, tax totals, and PDF filenames.
- **Dual Interface**:
  - **Streamlit GUI (`app.py`)**: Tabbed browser interface (*Create Invoice*, *Customers*, *Invoices*) with live totals and one-click CSV/PDF downloads.
  - **Terminal CLI (`invoice generate.py`)**: Menu-driven command-line workflow.

## Installation

```bash
pip install -r requirements.txt
```

## How to Run

### Streamlit GUI (Recommended)

```bash
streamlit run app.py
```

Or double-click `run_gui.bat` on Windows.

### Terminal CLI

```bash
python "invoice generate.py"
```

Or double-click `run_invoice.bat` on Windows.

## Screenshots

### Create Invoice
![Create Invoice](screenshots/create-invoice.png)

### Manage Customers
![Manage Customers](screenshots/manage-customers.png)

## Project Files

| File | Purpose |
| --- | --- |
| `app.py` | Streamlit GUI application |
| `invoice generate.py` | Core CSV/PDF logic and interactive CLI |
| `requirements.txt` | Python dependencies (`reportlab`, `streamlit`) |
| `run_gui.bat` | Windows launcher for the Streamlit GUI |
| `run_invoice.bat` | Windows launcher for the CLI |
