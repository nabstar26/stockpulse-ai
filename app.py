import streamlit as st
import pandas as pd
import numpy as np
import altair as alt
from sklearn.linear_model import LinearRegression
from datetime import datetime

st.set_page_config(
    page_title="StockPulse AI | Operations Hub",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
    .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
    div[data-testid="stMetric"] {
        background-color: #1E2530;
        border: 1px solid #2E3748;
        padding: 15px 20px;
        border-radius: 10px;
    }
    </style>
""", unsafe_allow_html=True)

def get_sample_data():
    return pd.DataFrame({
        "SKU": list(("PRT-101", "TNR-204", "DRM-305", "PPR-401", "FUS-502", "BLT-609")),
        "Item_Name": list((
            "Black Toner Cartridge (High Yield)",
            "Cyan Toner Cartridge",
            "Imaging Drum Unit",
            "A4 Copy Paper (Box of 5 Reams)",
            "Fuser Maintenance Kit",
            "Transfer Belt Assembly"
        )),
        "Current_Stock": list((14, 4, 18, 45, 2, 12)),
        "Month_1_Sales": list((25, 32, 30, 90, 4, 15)),
        "Month_2_Sales": list((35, 30, 25, 95, 7, 14)),
        "Month_3_Sales": list((45, 30, 18, 98, 11, 15)),
        "Supplier_Lead_Time_Days": list((10, 7, 14, 3, 14, 10)),
        "Unit_Cost_ZAR": list((1450, 1650, 2800, 420, 4500, 3200))
    })

if "inventory_df" not in st.session_state:
    st.session_state.inventory_df = get_sample_data()
if "scan_log" not in st.session_state:
    st.session_state.scan_log = list()
if "status_filter" not in st.session_state:
    st.session_state.status_filter = "ALL"
if "selected_sku" not in st.session_state:
    st.session_state.selected_sku = None

st.sidebar.title("📦 StockPulse AI")
st.sidebar.caption("Interactive Inventory & Procurement Engine")
st.sidebar.divider()
st.sidebar.subheader("1. Client Data Source")
uploaded_file = st.sidebar.file_uploader("Upload Inventory CSV", type=list(("csv",)))

st.sidebar.download_button(
    label="⬇️ Download Sample CSV Template",
    data=get_sample_data().to_csv(index=False),
    file_name="stockpulse_template.csv",
    mime="text/csv",
    use_container_width=True
)

if uploaded_file is not None:
    raw_df = pd.read_csv(uploaded_file)
    cols = list(raw_df.columns)
    with st.sidebar.expander("🔗 Smart Column Mapper", expanded=True):
        col_sku = st.selectbox("SKU / Product Code", cols, index=0)
        col_name = st.selectbox("Item Name", cols, index=min(1, len(cols) - 1))
        col_stock = st.selectbox("Current Stock", cols, index=min(2, len(cols) - 1))
        col_m1 = st.selectbox("Month 1 Sales (Oldest)", cols, index=min(3, len(cols) - 1))
        col_m2 = st.selectbox("Month 2 Sales", cols, index=min(4, len(cols) - 1))
        col_m3 = st.selectbox("Month 3 Sales (Latest)", cols, index=min(5, len(cols) - 1))
        col_lead = st.selectbox("Lead Time (Days)", cols, index=min(6, len(cols) - 1))
        col_cost = st.selectbox("Unit Cost (ZAR)", cols, index=min(7, len(cols) - 1))
        if st.button("✅ Apply Uploaded Data", use_container_width=True):
            mapped_df = pd.DataFrame({
                "SKU": raw_df[col_sku].astype(str),
                "Item_Name": raw_df[col_name].astype(str),
                "Current_Stock": pd.to_numeric(raw_df[col_stock], errors="coerce").fillna(0).astype(int),
                "Month_1_Sales": pd.to_numeric(raw_df[col_m1], errors="coerce").fillna(0),
                "Month_2_Sales": pd.to_numeric(raw_df[col_m2], errors="coerce").fillna(0),
                "Month_3_Sales": pd.to_numeric(raw_df[col_m3], errors="coerce").fillna(0),
                "Supplier_Lead_Time_Days": pd.to_numeric(raw_df[col_lead], errors="coerce").fillna(7).astype(int),
                "Unit_Cost_ZAR": pd.to_numeric(raw_df[col_cost], errors="coerce").fillna(0.0)
            })
            st.session_state.inventory_df = mapped_df
            st.session_state.scan_log = list()
            st.session_state.status_filter = "ALL"
            st.session_state.selected_sku = None
            st.sidebar.success("Client data loaded!")

if st.sidebar.button("🔄 Reset to Demo Data", use_container_width=True):
    st.session_state.inventory_df = get_sample_data()
    st.session_state.scan_log = list()
    st.session_state.status_filter = "ALL"
    st.session_state.selected_sku = None
    st.rerun()

st.sidebar.divider()
st.sidebar.subheader("2. Forecast Parameters")
safety_buffer_pct = st.sidebar.slider("Safety Stock Buffer (%)", 10, 100, 50) / 100
coverage_days = st.sidebar.slider("Target Coverage (Days)", 15, 60, 30)

df = st.session_state.inventory_df.copy()

def forecast_next_month(row):
    X = np.array([[1], [2], [3]])
    y = np.array([row["Month_1_Sales"], row["Month_2_Sales"], row["Month_3_Sales"]])
    model = LinearRegression()
    model.fit(X, y)
    predicted_sales = max(0, round(model.predict(np.array([[4]]))[0], 1))
    slope = round(model.coef_[0], 1)
    return pd.Series([predicted_sales, slope])

df[["Predicted_Next_30d_Sales", "Monthly_Trend_Slope"]] = df.apply(forecast_next_month, axis=1)

def classify_trend(slope):
    if slope >= 3:
        return f"📈 SURGING (+{slope}/mo)"
    elif slope <= -3:
        return f"📉 SLOWING ({slope}/mo)"
    else:
        return "➡️ STABLE"

df["Demand_Trend"] = df["Monthly_Trend_Slope"].apply(classify_trend)
df["Forecast_Daily_Rate"] = (df["Predicted_Next_30d_Sales"] / 30).round(2)
df["Days_of_Stock_Left"] = np.where(df["Forecast_Daily_Rate"] > 0, (df["Current_Stock"] / df["Forecast_Daily_Rate"]).round(1), 999)
df["Safety_Stock"] = np.ceil(df["Forecast_Daily_Rate"] * df["Supplier_Lead_Time_Days"] * safety_buffer_pct)
df["Reorder_Point"] = np.ceil((df["Forecast_Daily_Rate"] * df["Supplier_Lead_Time_Days"]) + df["Safety_Stock"]).astype(int)

def get_stock_status(row):
    if row["Days_of_Stock_Left"] <= row["Supplier_Lead_Time_Days"]:
        return "🔴 CRITICAL"
    elif row["Current_Stock"] <= row["Reorder_Point"]:
        return "🟡 REORDER SOON"
    else:
        return "🟢 HEALTHY"

df["Status"] = df.apply(get_stock_status, axis=1)
target_stock = np.ceil((df["Forecast_Daily_Rate"] * coverage_days) + df["Safety_Stock"])
df["Suggested_Order_Qty"] = np.where(df["Status"] != "🟢 HEALTHY", np.maximum(0, target_stock - df["Current_Stock"]), 0).astype(int)
df["Est_Order_Cost_ZAR"] = df["Suggested_Order_Qty"] * df["Unit_Cost_ZAR"]
df = df.sort_values(by="Days_of_Stock_Left").reset_index(drop=True)

st.title("StockPulse AI — Interactive Operations Hub")
st.caption("💡 Click any KPI button, chart bar, or table row below to drill straight into the product data.")

critical_count = (df["Status"] == "🔴 CRITICAL").sum()
reorder_count = (df["Status"] == "🟡 REORDER SOON").sum()
healthy_count = (df["Status"] == "🟢 HEALTHY").sum()
total_po_cost = df["Est_Order_Cost_ZAR"].sum()

k1, k2, k3, k4 = st.columns(4)
with k1:
    st.metric("🔴 Critical Risks", f"{critical_count} SKUs")
    if st.button("Filter Critical Only", key="btn_crit", use_container_width=True):
        st.session_state.status_filter = "🔴 CRITICAL"
        st.session_state.selected_sku = None
with k2:
    st.metric("🟡 Reorder Soon", f"{reorder_count} SKUs")
    if st.button("Filter Reorder Soon", key="btn_reord", use_container_width=True):
        st.session_state.status_filter = "🟡 REORDER SOON"
        st.session_state.selected_sku = None
with k3:
    st.metric("🟢 Healthy Stock", f"{healthy_count} SKUs")
    if st.button("Filter Healthy Only", key="btn_hlth", use_container_width=True):
        st.session_state.status_filter = "🟢 HEALTHY"
        st.session_state.selected_sku = None
with k4:
    st.metric("💰 Total PO Value", f"R {total_po_cost:,.2f}")
    if st.button("Show All SKUs", key="btn_all", use_container_width=True):
        st.session_state.status_filter = "ALL"
        st.session_state.selected_sku = None

if st.session_state.status_filter != "ALL":
    filtered_df = df[df["Status"] == st.session_state.status_filter].reset_index(drop=True)
    st.info(f"Showing filtered view: **{st.session_state.status_filter}** ({len(filtered_df)} items).")
else:
    filtered_df = df.copy()

st.divider()

tab_names = list(("📊 Interactive Dashboard & Drill-Down", "🔫 Live Barcode Scanner", "🧾 Auto Purchase Order"))
tab1, tab2, tab3 = st.tabs(tab_names)

with tab1:
    st.subheader("1. Click Any Bar on the Chart to Inspect That Product")
    status_colors = {"🔴 CRITICAL": "#EF4444", "🟡 REORDER SOON": "#F59E0B", "🟢 HEALTHY": "#10B981"}
    bar_select = alt.selection_point(fields=list(("SKU",)), name="select_sku")
    color_scale = alt.Scale(domain=list(status_colors.keys()), range=list(status_colors.values()))
    tooltip_cols = list(("SKU", "Item_Name", "Current_Stock", "Reorder_Point", "Days_of_Stock_Left", "Status"))

    x_axis = alt.X("SKU:N", sort=None, title="Product SKU (Click a bar to drill down)")
    y_axis = alt.Y("Current_Stock:Q", title="Current Stock (Units)")
    bar_color = alt.Color("Status:N", scale=color_scale, legend=alt.Legend(title="Stock Status"))
    bar_opacity = alt.condition(bar_select, alt.value(1.0), alt.value(0.55))

    base = alt.Chart(filtered_df).mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6)
    chart = base.encode(x=x_axis, y=y_axis, color=bar_color, opacity=bar_opacity, tooltip=tooltip_cols)
    chart = chart.add_params(bar_select).properties(height=300)
    chart_event = st.altair_chart(chart, use_container_width=True, on_select="rerun")

    if chart_event and "selection" in chart_event and "select_sku" in chart_event["selection"]:
        selected_points = chart_event["selection"]["select_sku"]
        if selected_points:
            st.session_state.selected_sku = selected_points[0]["SKU"]

    st.subheader("2. Click Any Row in the Table to Drill Down")
    display_cols = list((
        "Status", "SKU", "Item_Name", "Demand_Trend", "Current_Stock",
        "Reorder_Point", "Predicted_Next_30d_Sales", "Days_of_Stock_Left",
        "Suggested_Order_Qty", "Est_Order_Cost_ZAR"
    ))
    table_event = st.dataframe(
        filtered_df[display_cols],
        use_container_width=True,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row"
    )
    if table_event and table_event.selection and table_event.selection.rows:
        row_idx = table_event.selection.rows[0]
        st.session_state.selected_sku = filtered_df.at[row_idx, "SKU"]

    if st.session_state.selected_sku and st.session_state.selected_sku in df["SKU"].values:
        item = df[df["SKU"] == st.session_state.selected_sku].iloc[0]
        st.divider()
        st.markdown(f"### 🔍 Product Deep-Dive: **{item['Item_Name']}** (`{item['SKU']}`)")
        d1, d2, d3 = st.columns([2, 1, 1])
        with d1:
            st.markdown("**3-Month Sales History vs. AI Forecast**")
            p_list = list(("1. Month 1", "2. Month 2", "3. Month 3", "4. AI Forecast"))
            u_list = list((item["Month_1_Sales"], item["Month_2_Sales"], item["Month_3_Sales"], item["Predicted_Next_30d_Sales"]))
            history_df = pd.DataFrame({"Period": p_list, "Units": u_list})
            st.bar_chart(history_df.set_index("Period"), height=220)
        with d2:
            st.markdown("**Supply Chain Metrics**")
            st.write(f"**Status:** {item['Status']}")
            st.write(f"**Demand Trend:** {item['Demand_Trend']}")
            st.write(f"**Daily Burn Rate:** {item['Forecast_Daily_Rate']} units/day")
            st.write(f"**Supplier Lead Time:** {item['Supplier_Lead_Time_Days']} days")
            st.write(f"**Days Left:** {item['Days_of_Stock_Left']} days")
        with d3:
            st.markdown("**Quick Stock Action**")
            st.write(f"**Current Stock:** {item['Current_Stock']} units")
            st.write(f"**Reorder Point:** {item['Reorder_Point']} units")
            st.write(f"**Suggested Order:** {item['Suggested_Order_Qty']} units")
            st.write(f"**Est. Order Cost:** R {item['Est_Order_Cost_ZAR']:,.2f}")
            if st.button("✖ Close Inspector", key="close_inspector"):
                st.session_state.selected_sku = None
                st.rerun()

with tab2:
    st.subheader("Warehouse Barcode & SKU Scanner")
    st.markdown("Scan any barcode with a USB/Bluetooth scanner or type a SKU manually to update stock live.")
    scan_col1, scan_col2 = st.columns([2, 1])
    with scan_col1:
        with st.form("barcode_scan_form", clear_on_submit=True):
            scanned_sku = st.text_input("Scan Barcode / Enter SKU", placeholder="Click here and scan barcode...")
            c_action, c_qty = st.columns(2)
            actions = list(("Stock Out (- Sale / Dispatch)", "Stock In (+ Delivery Received)"))
            scan_action = c_action.radio("Movement Type", actions)
            scan_qty = c_qty.number_input("Quantity", min_value=1, value=1, step=1)
            submitted = st.form_submit_button("⚡ Process Scan", use_container_width=True)
            if submitted and scanned_sku.strip() != "":
                clean_sku = scanned_sku.strip().upper()
                inv = st.session_state.inventory_df
                matches = inv.index[inv["SKU"].str.upper() == clean_sku].tolist()
                if matches:
                    idx = matches[0]
                    item_name = inv.at[idx, "Item_Name"]
                    old_stock = int(inv.at[idx, "Current_Stock"])
                    if "Stock Out" in scan_action:
                        new_stock = max(0, old_stock - int(scan_qty))
                        direction = f"-{scan_qty}"
                    else:
                        new_stock = old_stock + int(scan_qty)
                        direction = f"+{scan_qty}"
                    st.session_state.inventory_df.at[idx, "Current_Stock"] = new_stock
                    st.session_state.scan_log.insert(0, {
                        "Time": datetime.now().strftime("%H:%M:%S"),
                        "SKU": clean_sku,
                        "Item": item_name,
                        "Change": direction,
                        "New Stock": new_stock
                    })
                    st.success(f"Updated **{item_name}** ({clean_sku}): {old_stock} ➔ **{new_stock}** units")
                    st.rerun()
                else:
                    st.error(f"SKU '{clean_sku}' not found in inventory.")
    with scan_col2:
        st.markdown("**Quick-Test SKUs in Demo:**")
        st.code("PRT-101\nTNR-204\nDRM-305\nPPR-401\nFUS-502\nBLT-609")
    if st.session_state.scan_log:
        st.subheader("Live Scan Audit Trail")
        st.dataframe(pd.DataFrame(st.session_state.scan_log), use_container_width=True, hide_index=True)

with tab3:
    st.subheader("AI-Generated Supplier Purchase Order")
    st.markdown("Only items flagged as **🔴 CRITICAL** or **🟡 REORDER SOON** are included below.")
    po_cols = list((
        "Status", "SKU", "Item_Name", "Demand_Trend",
        "Current_Stock", "Suggested_Order_Qty", "Unit_Cost_ZAR", "Est_Order_Cost_ZAR"
    ))
    po_df = df[df["Suggested_Order_Qty"] > 0][po_cols]
    if not po_df.empty:
        st.dataframe(po_df, use_container_width=True, hide_index=True)
        st.info(f"**Total Approved Procurement Budget Required:** R {po_df['Est_Order_Cost_ZAR'].sum():,.2f}")
        st.download_button(
            label="📥 Download Ready-to-Send Purchase Order (CSV)",
            data=po_df.to_csv(index=False),
            file_name=f"Purchase_Order_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True
        )
    else:
        st.success("✅ All inventory levels are healthy—no supplier orders needed today!")
