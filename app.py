"""Streamlit GUI for the Automated Invoice Generator."""

import importlib.util
import math
import os
from datetime import datetime
from pathlib import Path

import streamlit as st


def load_invoice_module():
    """Load the core invoice generator module from 'invoice generate.py'."""
    module_path = Path(__file__).resolve().parent / "invoice generate.py"
    spec = importlib.util.spec_from_file_location("invoice_generate", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


inv = load_invoice_module()


def parse_editor_items(rows):
    """Extract valid (item, qty, price) tuples and validation errors from editor rows."""
    valid_items = []
    errors = []
    for idx, row in enumerate(rows, start=1):
        name = str(row.get("Item") or "").strip()
        raw_qty = row.get("Qty")
        raw_price = row.get("Price")
        qty_missing = raw_qty is None or (isinstance(raw_qty, float) and math.isnan(raw_qty))
        price_missing = raw_price is None or (isinstance(raw_price, float) and math.isnan(raw_price))

        if not name:
            if not price_missing and float(raw_price) > 0:
                errors.append(f"Row {idx}: item name cannot be empty.")
            continue
        if qty_missing or int(raw_qty) < 1:
            errors.append(f"Row {idx} ({name}): quantity must be at least 1.")
            continue
        if price_missing or float(raw_price) < 0:
            errors.append(f"Row {idx} ({name}): price cannot be negative.")
            continue

        valid_items.append((name, int(raw_qty), float(raw_price)))
    return valid_items, errors


def render_create_invoice_tab(customers):
    """Render the invoice creation form, live totals, and PDF download."""
    st.subheader("Create Invoice")

    customer_options = ["+ New Customer"] + [
        f"{phone} - {name}" for phone, (name, _) in customers.items()
    ]
    selected = st.selectbox("Select Customer", customer_options)

    if selected == "+ New Customer":
        col1, col2 = st.columns(2)
        phone = col1.text_input("Phone Number", key="inv_phone").strip()
        name = col2.text_input("Customer Name", key="inv_name").strip()
        address = st.text_input("Address", key="inv_address").strip()
    else:
        phone = selected.split(" - ", 1)[0]
        name, address = customers[phone]
        st.info(f"**Bill to:** {name} ({phone}) — {address}")

    st.markdown("**Invoice Items**")
    default_rows = [{"Item": "", "Qty": 1, "Price": 0.0}]
    edited_rows = st.data_editor(
        default_rows,
        num_rows="dynamic",
        column_config={
            "Item": st.column_config.TextColumn("Item Name", required=False),
            "Qty": st.column_config.NumberColumn("Qty", min_value=1, max_value=100000, step=1, default=1),
            "Price": st.column_config.NumberColumn("Price (Rs.)", min_value=0.0, max_value=10000000.0, step=1.0, format="%.2f", default=0.0),
        },
        key="items_editor",
    )

    discount = st.number_input("Discount (%)", min_value=0.0, max_value=100.0, value=0.0, step=1.0)
    valid_items, item_errors = parse_editor_items(edited_rows)

    subtotal, discount_amt, gst_amt, total = inv.calculate(valid_items, discount)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Subtotal", f"Rs. {subtotal:.2f}")
    m2.metric(f"Discount ({discount:g}%)", f"-Rs. {discount_amt:.2f}")
    m3.metric(f"GST ({inv.GST_RATE}%)", f"Rs. {gst_amt:.2f}")
    m4.metric("Total", f"Rs. {total:.2f}")

    if st.button("Generate Invoice PDF", type="primary"):
        if not phone or not name or not address:
            st.error("Please fill in customer phone, name, and address.")
            return
        if item_errors:
            for err in item_errors:
                st.error(err)
            return
        if not valid_items:
            st.error("Please add at least one item.")
            return

        if phone not in customers or customers[phone] != (name, address):
            customers[phone] = (name, address)
            inv.save_customers(customers)

        number = f"INV-{datetime.now():%Y%m%d-%H%M%S}"
        filename, final_total = inv.make_pdf(number, name, phone, address, valid_items, discount)
        inv.save_invoice(number, phone, name, valid_items, discount, filename)
        st.session_state["last_pdf"] = filename
        st.success(f"Saved {filename} and recorded in {inv.INVOICE_FILE}. Total: Rs. {final_total:.2f}")

    last_pdf = st.session_state.get("last_pdf")
    if last_pdf and os.path.exists(last_pdf):
        with open(last_pdf, "rb") as pdf_file:
            st.download_button(
                label=f"Download {last_pdf}",
                data=pdf_file.read(),
                file_name=last_pdf,
                mime="application/pdf",
            )


def render_customers_tab(customers):
    """Render the add/update customer form and saved customers table."""
    st.subheader("Manage Customers")

    with st.form("customer_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        phone = c1.text_input("Phone Number").strip()
        name = c2.text_input("Customer Name").strip()
        address = st.text_input("Address").strip()
        submitted = st.form_submit_button("Save / Update Customer")

    if submitted:
        if not phone or not name or not address:
            st.error("Phone, Name, and Address cannot be empty.")
        else:
            customers[phone] = (name, address)
            inv.save_customers(customers)
            st.success(f"Saved customer {name} ({phone}) to {inv.CUSTOMER_FILE}.")

    if not customers:
        st.info("No customers saved yet.")
        return

    rows = [
        {"Phone": p, "Name": n, "Address": a}
        for p, (n, a) in customers.items()
    ]
    st.dataframe(rows, hide_index=True)

    if os.path.exists(inv.CUSTOMER_FILE):
        with open(inv.CUSTOMER_FILE, "rb") as f:
            st.download_button(
                "Download customers.csv",
                data=f.read(),
                file_name=inv.CUSTOMER_FILE,
                mime="text/csv",
            )


def render_invoices_tab():
    """Render saved invoice history from invoices.csv and PDF downloads."""
    st.subheader("Saved Invoices")
    rows = inv.load_invoices()
    if not rows:
        st.info("No invoices saved yet.")
        return

    table = [dict(zip(inv.INVOICE_HEADERS, row)) for row in rows if len(row) == len(inv.INVOICE_HEADERS)]
    st.dataframe(table, hide_index=True)

    c1, c2 = st.columns(2)
    if os.path.exists(inv.INVOICE_FILE):
        with open(inv.INVOICE_FILE, "rb") as f:
            c1.download_button(
                "Download invoices.csv",
                data=f.read(),
                file_name=inv.INVOICE_FILE,
                mime="text/csv",
            )

    available_pdfs = [r[-1] for r in rows if r and os.path.exists(r[-1])]
    if available_pdfs:
        chosen_pdf = c2.selectbox("Download Invoice PDF", reversed(available_pdfs))
        with open(chosen_pdf, "rb") as pdf_file:
            c2.download_button(
                f"Download {chosen_pdf}",
                data=pdf_file.read(),
                file_name=chosen_pdf,
                mime="application/pdf",
            )


def main():
    """Run the Streamlit Invoice Generator app."""
    st.set_page_config(page_title="Invoice Generator", page_icon="🧾", layout="wide")
    st.title("Automated Invoice Generator")

    customers = inv.load_customers()
    tab_create, tab_customers, tab_invoices = st.tabs(
        ["Create Invoice", "Customers", "Invoices"]
    )

    with tab_create:
        render_create_invoice_tab(customers)
    with tab_customers:
        render_customers_tab(customers)
    with tab_invoices:
        render_invoices_tab()


if __name__ == "__main__":
    main()
