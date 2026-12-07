import streamlit as st
import pandas as pd
import numpy as np
import csv
import io
import re
from sklearn.linear_model import LinearRegression

st.set_page_config(
    page_title="StockPulse AI | Adaptive Operations Suite",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
    .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
    div[data-testid="stMetric"] {
        background: linear-gradient(135deg, #1E2530 0%, #161B22 100%);
        border: 1px solid #30363D;
        padding: 16px 20px;
        border-radius: 12px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
    }
    </style>
""", unsafe_allow_html=True)

def get_sample_data():
    return pd.DataFrame({
        "SKU": list(("PRT-101", "TNR-204", "DRM-305", "PPR-401", "FUS-502", "BLT-609", "OLD-710", "SLW-812")),
        "Item_Name": list((
            "Black Toner Cartridge (High Yield)",
            "Cyan Toner Cartridge",
            "Imaging Drum Unit",
            "A4 Copy Paper (Box of 5 Reams)",
            "Fuser Maintenance Kit",
            "Transfer Belt Assembly",
            "Legacy Fax Ribbon (Discontinued Model)",
            "Specialty Gloss Label Roll"
        )),
        "Current_Stock": list((14, 4, 18, 45, 2, 12, 24, 60)),
        "Month_1_Sales": list((25, 32, 30, 90, 4, 15, 0, 3)),
        "Month_2_Sales": list((35, 30, 25, 95, 7, 14, 0, 2)),
        "Month_3_Sales": list((45, 30, 18, 98, 11, 15, 0, 2)),
        "Supplier_Lead_Time_Days": list((10, 7, 14, 3, 14, 10, 14, 7)),
        "Unit_Cost_ZAR": list((1450, 1650, 2800, 420, 4500, 3200, 850, 620))
    })

def parse_messy_csv(uploaded_file):
    raw_bytes = uploaded_file.getvalue()
    text = raw_bytes.decode("utf-8-sig", errors="replace")
    lines = text.splitlines()
    # Find where the real table header starts (skip "Applied filters:" banners)
    start_idx = 0
    for i, line in enumerate(lines[:25]):
        semi_count = line.count(";")
        comma_count = line.count(",")
        non_empty = [c.strip() for c in re.split(r"[;,]", line) if c.strip()]
        if (semi_count >= 3 or comma_count >= 3) and len(non_empty) >= 4:
            start_idx = i
            break
    clean_text = "\n".join(lines[start_idx:])
    sample_line = lines[start_idx] if start_idx < len(lines) else ""
    sep = ";" if sample_line.count(";") >= sample_line.count(",") else ","
    df_out = pd.read_csv(io.StringIO(clean_text), sep=sep, on_bad_lines="skip")
    df_out = df_out.loc[:, ~df_out.columns.str.contains("^Unnamed")]
    return df_out

def clean_zar_currency(series):
    s = series.astype(str).str.replace("R", "", regex=False).str.strip()
    # Handle SA/European formats like "8.284" (thousands dot) or "1519,74" (decimal comma)
    def to_num(val):
        val = val.replace(" ", "")
        if val in ("", "nan", "None", "-"):
            return 0.0
        if "," in val and "." in val:
            val = val.replace(".", "").replace(",", ".")
        elif "," in val:
            val = val.replace(",", ".")
        elif val.count(".") == 1 and len(val.split(".")[1]) == 3:
            val = val.replace(".", "")
        try:
            return float(val)
        except ValueError:
            return 0.0
    return s.apply(to_num)

if "inventory_df" not in st.session_state:
    st.session_state.inventory_df = get_sample_data()
if "scan_log" not in st.session_state:
    st.session_state.scan_log = list()
if "drill_filter" not in st.session_state:
    st.session_state.drill_filter = ""

st.sidebar.title("📦 StockPulse AI")
st.sidebar.caption("Self-Adapting Inventory Intelligence")
st.sidebar.divider()

uploaded_file = st.sidebar.file_uploader("Upload Client CSV (Any Format)", type=list(("csv",)))
st.sidebar.download_button(
    label="⬇️ Download CSV Template",
    data=get_sample_data().to_csv(index=False),
    file_name="stockpulse_template.csv",
    mime="text/csv",
    use_container_width=True
)

if uploaded_file is not None:
    try:
        raw_df = parse_messy_csv(uploaded_file)
        cols = list(raw_df.columns)
        with st.sidebar.expander("🔗 Smart Data Importer", expanded=True):
            file_mode = st.radio(
                "Detected File Structure:",
                list(("Transaction / Usage Log (e.g. Service/ERP Export)", "Summary Stock Sheet (1 Row per SKU)"))
            )
            if "Transaction" in file_mode:
                c_sku = st.selectbox("Part ID / SKU Column", cols, index=min(1, len(cols)-1))
                c_name = st.selectbox("Description Column", cols, index=min(2, len(cols)-1))
                c_qty1 = st.selectbox("Primary Qty Column", cols, index=min(3, len(cols)-1))
                c_qty2 = st.selectbox("Secondary Qty Column (Optional)", list(("None",)) + cols, index=min(5, len(cols)))
                c_cost1 = st.selectbox("Primary Cost Column", cols, index=min(5, len(cols)-1))
                c_cost2 = st.selectbox("Secondary Cost Column (Optional)", list(("None",)) + cols, index=min(7, len(cols)))
                c_date = st.selectbox("Date Column", cols, index=min(10, len(cols)-1))
                sim_cover = st.slider("Simulated On-Hand Stock (Days Cover)", 3, 45, 12)

                if st.button("⚡ Aggregate & Analyze Log", use_container_width=True):
                    work = raw_df.copy()
                    q1 = pd.to_numeric(work[c_qty1], errors="coerce").fillna(0)
                    q2 = pd.to_numeric(work[c_qty2], errors="coerce").fillna(0) if c_qty2 != "None" else 0
                    work["_Total_Qty"] = q1 + q2
                    cost1 = clean_zar_currency(work[c_cost1])
                    cost2 = clean_zar_currency(work[c_cost2]) if c_cost2 != "None" else 0
                    work["_Total_Cost"] = cost1 + cost2
                    work["_Parsed_Date"] = pd.to_datetime(work[c_date], errors="coerce")
                    work["_Month_Period"] = work["_Parsed_Date"].dt.to_period("M")

                    months = sorted(work["_Month_Period"].dropna().unique())
                    m1_p = months[-3] if len(months) >= 3 else None
                    m2_p = months[-2] if len(months) >= 2 else None
                    m3_p = months[-1] if len(months) >= 1 else None

                    grouped_rows = list()
                    for (sku_val, desc_val), grp in work.groupby([c_sku, c_name], dropna=True):
                        tot_q = grp["_Total_Qty"].sum()
                        if tot_q <= 0:
                            continue
                        unit_c = round(grp["_Total_Cost"].sum() / tot_q, 2)
                        m3_q = grp[grp["_Month_Period"] == m3_p]["_Total_Qty"].sum() if m3_p else tot_q
                        m2_q = grp[grp["_Month_Period"] == m2_p]["_Total_Qty"].sum() if m2_p else round(m3_q * 0.9, 1)
                        m1_q = grp[grp["_Month_Period"] == m1_p]["_Total_Qty"].sum() if m1_p else round(m3_q * 0.85, 1)
                        est_stock = max(0, int(round((m3_q / 30.0) * sim_cover)))
                        grouped_rows.append({
                            "SKU": str(sku_val).strip(),
                            "Item_Name": str(desc_val).strip(),
                            "Current_Stock": est_stock,
                            "Month_1_Sales": float(m1_q),
                            "Month_2_Sales": float(m2_q),
                            "Month_3_Sales": float(m3_q),
                            "Supplier_Lead_Time_Days": 10,
                            "Unit_Cost_ZAR": unit_c
                        })
                    st.session_state.inventory_df = pd.DataFrame(grouped_rows)
                    st.session_state.scan_log = list()
                    st.sidebar.success(f"Aggregated {len(grouped_rows)} unique parts!")
            else:
                c_sku = st.selectbox("SKU", cols, index=0)
                c_name = st.selectbox("Item Name", cols, index=min(1, len(cols)-1))
                c_stk = st.selectbox("Current Stock", cols, index=min(2, len(cols)-1))
                c_m1 = st.selectbox("Month 1 Sales", cols, index=min(3, len(cols)-1))
                c_m2 = st.selectbox("Month 2 Sales", cols, index=min(4, len(cols)-1))
                c_m3 = st.selectbox("Month 3 Sales", cols, index=min(5, len(cols)-1))
                c_lead = st.selectbox("Lead Time (Days)", cols, index=min(6, len(cols)-1))
                c_cost = st.selectbox("Unit Cost (ZAR)", cols, index=min(7, len(cols)-1))
                if st.button("✅ Apply Summary Sheet", use_container_width=True):
                    st.session_state.inventory_df = pd.DataFrame({
                        "SKU": raw_df[c_sku].astype(str),
                        "Item_Name": raw_df[c_name].astype(str),
                        "Current_Stock": pd.to_numeric(raw_df[c_stk], errors="coerce").fillna(0).astype(int),
                        "Month_1_Sales": pd.to_numeric(raw_df[c_m1], errors="coerce").fillna(0),
                        "Month_2_Sales": pd.to_numeric(raw_df[c_m2], errors="coerce").fillna(0),
                        "Month_3_Sales": pd.to_numeric(raw_df[c_m3], errors="coerce").fillna(0),
                        "Supplier_Lead_Time_Days": pd.to_numeric(raw_df[c_lead], errors="coerce").fillna(7).astype(int),
                        "Unit_Cost_ZAR": clean_zar_currency(raw_df[c_cost])
                    })
                    st.session_state.scan_log = list()
                    st.sidebar.success("Loaded!")
    except Exception as e:
        st.sidebar.error(f"Could not parse file: {e}")

if st.sidebar.button("🔄 Reset Demo Data", use_container_width=True):
    st.session_state.inventory_df = get_sample_data()
    st.session_state.scan_log = list()
    st.rerun()

st.sidebar.divider()
st.sidebar.subheader("🤖 Adaptive AI Settings")
adaptive_mode = st.sidebar.toggle("Auto-Adapt Buffers to Volatility", value=True)
stagnant_days_limit = st.sidebar.slider("Stagnant Stock Threshold (Days)", 60, 180, 90)
cov_days = st.sidebar.slider("Target Reorder Coverage (Days)", 15, 60, 30)

# --- ADAPTIVE ML & DEAD-STOCK ENGINE ---
df = st.session_state.inventory_df.copy()

scan_adjustments = {}
for entry in st.session_state.scan_log:
    if "Out" in entry["Action"]:
        s = entry["SKU"]
        scan_adjustments[s] = scan_adjustments.get(s, 0) + int(entry["Qty"])

df["Live_Scan_Out_Qty"] = df["SKU"].map(scan_adjustments).fillna(0)
df["Effective_Month_3"] = df["Month_3_Sales"] + df["Live_Scan_Out_Qty"]

def analyze_sku(row):
    sales_arr = np.array([row["Month_1_Sales"], row["Month_2_Sales"], row["Effective_Month_3"]], dtype=float)
    X = np.array([[1], [2], [3]])
    model = LinearRegression()
    model.fit(X, sales_arr)
    pred = max(0.0, round(model.predict(np.array([[4]]))[0], 1))
    slope = round(model.coef_[0], 1)
    mean_sales = np.mean(sales_arr)
    std_sales = np.std(sales_arr)
    volatility = round(std_sales / mean_sales, 2) if mean_sales > 0 else 0.0
    return pd.Series([pred, slope, volatility, float(np.sum(sales_arr))])

df[["Predicted_Next_30d_Sales", "Monthly_Trend_Slope", "Demand_Volatility", "Total_90d_Sales"]] = df.apply(analyze_sku, axis=1)

if adaptive_mode:
    df["Learned_Buffer_Pct"] = np.clip(0.30 + (df["Demand_Volatility"] * 1.2), 0.25, 1.00).round(2)
else:
    df["Learned_Buffer_Pct"] = 0.50

df["Forecast_Daily_Rate"] = (df["Predicted_Next_30d_Sales"] / 30).round(2)
df["Days_of_Stock_Left"] = np.where(df["Forecast_Daily_Rate"] > 0, (df["Current_Stock"] / df["Forecast_Daily_Rate"]).round(1), 999)
df["Safety_Stock"] = np.ceil(df["Forecast_Daily_Rate"] * df["Supplier_Lead_Time_Days"] * df["Learned_Buffer_Pct"])
df["Reorder_Point"] = np.ceil((df["Forecast_Daily_Rate"] * df["Supplier_Lead_Time_Days"]) + df["Safety_Stock"]).astype(int)

def classify_inventory_health(row):
    if row["Total_90d_Sales"] == 0 and row["Current_Stock"] > 0:
        return "⚫ DEAD STOCK (0 Sold)"
    elif row["Days_of_Stock_Left"] > stagnant_days_limit and row["Current_Stock"] > 0:
        return "🟠 STAGNANT (Slow Mover)"
    elif row["Days_of_Stock_Left"] <= row["Supplier_Lead_Time_Days"]:
        return "🔴 CRITICAL"
    elif row["Current_Stock"] <= row["Reorder_Point"]:
        return "🟡 REORDER SOON"
    return "🟢 HEALTHY"

df["Status"] = df.apply(classify_inventory_health, axis=1)

def classify_trend(row):
    if row["Total_90d_Sales"] == 0:
        return "🛑 NO MOVEMENT"
    elif row["Monthly_Trend_Slope"] >= 3:
        return f"📈 SURGING (+{row['Monthly_Trend_Slope']}/mo)"
    elif row["Monthly_Trend_Slope"] <= -3:
        return f"📉 SLOWING ({row['Monthly_Trend_Slope']}/mo)"
    elif row["Days_of_Stock_Left"] > stagnant_days_limit:
        return "🐢 SLOW MOVER"
    return "➡️ STABLE"

df["Demand_Trend"] = df.apply(classify_trend, axis=1)

target_stk = np.ceil((df["Forecast_Daily_Rate"] * cov_days) + df["Safety_Stock"])
df["Suggested_Order_Qty"] = np.where(
    df["Status"].isin(list(("🔴 CRITICAL", "🟡 REORDER SOON"))),
    np.maximum(0, target_stk - df["Current_Stock"]),
    0
).astype(int)

df["Est_Order_Cost_ZAR"] = df["Suggested_Order_Qty"] * df["Unit_Cost_ZAR"]
df["Stock_Value_ZAR"] = df["Current_Stock"] * df["Unit_Cost_ZAR"]
df["Trapped_Capital_ZAR"] = np.where(
    df["Status"].isin(list(("⚫ DEAD STOCK (0 Sold)", "🟠 STAGNANT (Slow Mover)"))),
    df["Stock_Value_ZAR"],
    0.0
)

st.session_state.processed_df = df.sort_values(by="Days_of_Stock_Left").reset_index(drop=True)

p_home = st.Page("pages/1_Insights.py", title="Insights & Predictive AI", icon="🧠", default=True)
p_dash = st.Page("pages/2_Dashboard.py", title="Visual Dashboard & Graphs", icon="📊")
p_data = st.Page("pages/3_Raw_Data.py", title="Raw Data, Scanner & PO", icon="🗂️")
pg = st.navigation(list((p_home, p_dash, p_data)))
pg.run()