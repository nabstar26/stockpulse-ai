import streamlit as st
if "processed_df" not in st.session_state:
    st.switch_page("app.py")
import pandas as pd
from datetime import datetime

df = st.session_state.processed_df

st.title("🗂️ Raw Data, Live Scanner & Purchase Orders")
st.caption("Inspect full underlying tables, scan warehouse stock in/out, and export supplier Purchase Orders.")

# --- SECTION 1: AUTO-FILTERED RAW DATA TABLE ---
st.subheader("1. Underlying Inventory & Forecast Data")

f_col1, f_col2 = st.columns([4, 1])
with f_col1:
    default_q = st.session_state.get("drill_filter", "")
    search_query = st.text_input(
        "🔍 Filtered by (click any graph bar/slice on Dashboard to auto-filter, or type here):",
        value=default_q,
        placeholder="e.g., PRT-101, Toner, or CRITICAL..."
    )
    st.session_state.drill_filter = search_query

with f_col2:
    st.write("")
    st.write("")
    if st.button("🔄 Clear Filter", use_container_width=True):
        st.session_state.drill_filter = ""
        st.rerun()

view_df = df.copy()
if search_query.strip() != "":
    q = search_query.strip().lower()
    mask = (
        view_df["SKU"].str.lower().str.contains(q, regex=False) |
        view_df["Item_Name"].str.lower().str.contains(q, regex=False) |
        view_df["Status"].str.lower().str.contains(q, regex=False)
    )
    view_df = view_df[mask]
    st.info(f"Showing **{len(view_df)}** matching record(s) for **`{search_query}`**. Click **Clear Filter** to view all items.")

st.dataframe(view_df, use_container_width=True, hide_index=True)

st.divider()

# --- SECTION 2: BARCODE SCANNER & PURCHASE ORDER SIDE-BY-SIDE ---
c_scan, c_po = st.columns(2)

with c_scan:
    st.subheader("2. Live Barcode / SKU Scanner")
    default_sku = view_df.iloc[0]["SKU"] if len(view_df) == 1 else ""
    with st.form("scanner_form", clear_on_submit=True):
        sku_in = st.text_input("Scan Barcode or Type SKU", value=default_sku, placeholder="e.g., PRT-101")
        move_type = st.radio("Movement", list(("Stock Out (- Sale)", "Stock In (+ Delivery)")), horizontal=True)
        qty_in = st.number_input("Quantity", min_value=1, value=1, step=1)
        if st.form_submit_button("⚡ Update Stock", use_container_width=True) and sku_in.strip() != "":
            clean_sku = sku_in.strip().upper()
            inv = st.session_state.inventory_df
            matches = inv.index[inv["SKU"].str.upper() == clean_sku].tolist()
            if matches:
                idx = matches[0]
                old_val = int(inv.at[idx, "Current_Stock"])
                new_val = max(0, old_val - int(qty_in)) if "Out" in move_type else old_val + int(qty_in)
                st.session_state.inventory_df.at[idx, "Current_Stock"] = new_val
                st.session_state.scan_log.insert(0, {
                    "Time": datetime.now().strftime("%H:%M:%S"),
                    "SKU": clean_sku,
                    "Action": move_type,
                    "Qty": qty_in,
                    "New Stock": new_val
                })
                st.success(f"Updated {clean_sku}: {old_val} ➔ {new_val}")
                st.rerun()
            else:
                st.error(f"SKU '{clean_sku}' not found.")

    if st.session_state.scan_log:
        st.dataframe(pd.DataFrame(st.session_state.scan_log), use_container_width=True, hide_index=True)

with c_po:
    st.subheader("3. Auto-Generated Purchase Order")
    po_cols = list(("Status", "SKU", "Item_Name", "Suggested_Order_Qty", "Unit_Cost_ZAR", "Est_Order_Cost_ZAR"))
    po_df = df[df["Suggested_Order_Qty"] > 0][po_cols]
    if not po_df.empty:
        st.dataframe(po_df, use_container_width=True, hide_index=True)
        st.download_button(
            label=f"📥 Download Purchase Order (R {po_df['Est_Order_Cost_ZAR'].sum():,.2f})",
            data=po_df.to_csv(index=False),
            file_name=f"Purchase_Order_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True
        )
    else:
        st.success("✅ All stock levels are healthy—no orders needed.")
