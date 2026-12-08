import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
from datetime import datetime

st.set_page_config(page_title="StockPulse Retail", page_icon="🏪", layout="centered", initial_sidebar_state="collapsed")
st.markdown("<style>[data-testid='stSidebarNav']{display:none;}.block-container{padding-top:1.2rem;}</style>", unsafe_allow_html=True)

role_enc = st.session_state.get("user_role", "CASHIER")
branch_enc = st.session_state.get("user_branch", "Shop 1 - Soweto")

def optical_scan_widget(unique_key, placeholder_match):
    cdn_url = "https://" + "cdn.jsdelivr.net/npm/html5-qrcode@2.3.8/html5-qrcode.min.js"
    scanner_html = f"""
    <div id="reader_{unique_key}" style="width:100%; max-width:480px; margin:auto; border-radius:12px; overflow:hidden;"></div>
    <div id="res_{unique_key}" style="text-align:center; font-family:sans-serif; font-weight:bold; color:#10B981; margin-top:8px;">
        Starting rear camera...
    </div>
    <script src="{cdn_url}"></script>
    <script>
        let locked = false;
        const html5QrCode = new Html5Qrcode("reader_{unique_key}");
        const config = {{ fps: 15, qrbox: {{ width: 280, height: 150 }}, aspectRatio: 1.5 }};
        html5QrCode.start(
            {{ facingMode: "environment" }},
            config,
            (decodedText) => {{
                if (locked) return;
                locked = true;
                const clean = encodeURIComponent(decodedText.trim().toUpperCase());
                document.getElementById("res_{unique_key}").innerText = "✅ CAPTURED: " + decodedText;
                html5QrCode.stop().catch(() => {{}});
                const targetUrl = window.top.location.pathname + "?scan_target={unique_key}&scan_code=" + clean + "&r_role=" + encodeURIComponent("{role_enc}") + "&r_branch=" + encodeURIComponent("{branch_enc}");
                window.top.location.href = targetUrl;
            }},
            (err) => {{}}
        ).then(() => {{
            document.getElementById("res_{unique_key}").innerText = "Point rear camera at barcode (auto-captures)";
        }}).catch((err) => {{
            document.getElementById("res_{unique_key}").innerText = "Allow camera access in browser settings.";
        }});
    </script>
    """
    components.html(scanner_html, height=290)

def init_data():
    if "retail_df" not in st.session_state:
        st.session_state.retail_df = pd.DataFrame({
            "Branch": list(("Shop 1 - Soweto", "Shop 1 - Soweto", "Shop 1 - Soweto", "Shop 1 - Soweto", "Shop 2 - Eldorado", "Shop 2 - Eldorado")),
            "SKU": list(("6001001", "6001002", "6001003", "6001004", "6001001", "6001005")),
            "Item_Name": list(("Albany Bread (Halves)", "Hubbly Flavour (Halves)", "Stuyvesant (Loose)", "Coke 2L (Whole)", "Albany Bread (Halves)", "White Star 5kg (Whole)")),
            "Unit_Label": list(("Half-Loaf", "Half-Pack", "Loose Smoke", "Bottle", "Half-Loaf", "Bag")),
            "Units_Per_Pack": list((2, 2, 20, 1, 2, 1)),
            "Opening_Packs": list((20.0, 15.0, 10.0, 36.0, 18.0, 25.0)),
            "Inbound_Packs": list((0.0, 0.0, 0.0, 0.0, 0.0, 0.0)),
            "Sold_Sellable_Units": list((22, 14, 85, 16, 18, 9)),
            "Pack_Cost_ZAR": list((14.0, 30.0, 36.0, 19.0, 14.0, 58.0)),
            "Unit_Sell_Price_ZAR": list((10.0, 20.0, 3.0, 25.0, 10.0, 72.0)),
            "Low_Stock_Units": list((12, 8, 40, 12, 12, 8))
        })
    if "credit_df" not in st.session_state:
        st.session_state.credit_df = pd.DataFrame({
            "Credit_ID": list(("CR-101", "CR-102")), "Date_Taken": list(("2026-12-06 09:15", "2026-12-07 11:40")),
            "Branch": list(("Shop 1 - Soweto", "Shop 2 - Eldorado")), "Customer_Name": list(("Thabo Mokoena", "Lerato Khumalo")),
            "Customer_Contact": list(("072-555-0192 (House 14B)", "083-555-0481")), "Item_Name": list(("Stuyvesant (Loose)", "White Star 5kg (Whole)")),
            "Qty_Units": list((5, 1)), "Total_Amount_ZAR": list((15.0, 72.0)), "Amount_Paid_ZAR": list((0.0, 0.0)),
            "Status": list(("UNPAID", "UNPAID")), "Last_Payment_Date": list(("-", "-"))
        })
    if "price_hist_df" not in st.session_state:
        st.session_state.price_hist_df = pd.DataFrame({
            "Date": list(("2026-12-05",)), "Branch": list(("Shop 1 - Soweto",)), "SKU": list(("6001001",)),
            "Item_Name": list(("Albany Bread (Halves)",)), "Old_Pack_Cost_ZAR": list((13.50,)),
            "New_Pack_Cost_ZAR": list((14.00,)), "Change_Pct": list((3.7,)), "Decision": list(("Updated Price",))
        })

init_data()
for k in list(("user_role", "user_branch")):
    if k not in st.session_state:
        st.session_state[k] = None

if "scan_code" in st.query_params:
    target = st.query_params.get("scan_target", "out")
    code_val = str(st.query_params.get("scan_code", "")).strip().upper()
    if target == "in":
        st.session_state["scan_box_in"] = code_val
    else:
        st.session_state["scan_box_out"] = code_val
    st.query_params.clear()

if "scan_code" in st.query_params:
    target = st.query_params.get("scan_target", "out")
    code_val = str(st.query_params.get("scan_code", "")).strip().upper()
    if "r_role" in st.query_params:
        st.session_state.user_role = st.query_params.get("r_role")
        st.session_state.user_branch = st.query_params.get("r_branch")
    if target == "in":
        st.session_state["scan_box_in"] = code_val
    else:
        st.session_state["scan_box_out"] = code_val
    st.query_params.clear()

st.title("🏪 StockPulse Retail")
if st.session_state.user_role is None:
    with st.form("login_form"):
        pin = st.text_input("Access PIN:", type="password", placeholder="Enter 4-digit PIN")
        if st.form_submit_button("🔓 Unlock", type="primary", use_container_width=True):
            pins = st.secrets["pins"] if "pins" in st.secrets else {"owner": "9999", "shop1": "1111", "shop2": "2222"}
            p = pin.strip()
            if p == str(pins.get("owner", "9999")):
                st.session_state.user_role, st.session_state.user_branch = "OWNER", "ALL SHOPS"
                st.rerun()
            elif p == str(pins.get("shop1", "1111")):
                st.session_state.user_role, st.session_state.user_branch = "CASHIER", "Shop 1 - Soweto"
                st.rerun()
            elif p == str(pins.get("shop2", "2222")):
                st.session_state.user_role, st.session_state.user_branch = "CASHIER", "Shop 2 - Eldorado"
                st.rerun()
            else:
                st.error("Invalid PIN.")
    st.stop()

t1, t2 = st.columns(2)
if st.session_state.user_role == "OWNER":
    t1.success("👑 **OWNER MODE**")
else:
    t1.info(f"👤 **CASHIER: {st.session_state.user_branch}**")
if t2.button("🔒 Lock", use_container_width=True):
    st.session_state.user_role = None
    st.rerun()

df = st.session_state.retail_df.copy()
df["Remaining_Sellable_Units"] = (((df["Opening_Packs"] + df["Inbound_Packs"]) * df["Units_Per_Pack"]) - df["Sold_Sellable_Units"]).round(1)
df["Remaining_Packs"] = (df["Remaining_Sellable_Units"] / df["Units_Per_Pack"]).round(2)
df["Unit_Cost_ZAR"] = (df["Pack_Cost_ZAR"] / df["Units_Per_Pack"]).round(2)
df["Revenue_ZAR"] = (df["Sold_Sellable_Units"] * df["Unit_Sell_Price_ZAR"]).round(2)
df["COGS_ZAR"] = (df["Sold_Sellable_Units"] * df["Unit_Cost_ZAR"]).round(2)
df["Net_Profit_ZAR"] = (df["Revenue_ZAR"] - df["COGS_ZAR"]).round(2)
df["Profit_Margin_Pct"] = np.where(df["Revenue_ZAR"] > 0, ((df["Net_Profit_ZAR"] / df["Revenue_ZAR"]) * 100).round(1), 0.0)
df["Stock_Cost_Value_ZAR"] = (df["Remaining_Sellable_Units"] * df["Unit_Cost_ZAR"]).round(2)

cred = st.session_state.credit_df.copy()
cred["Balance_Owed_ZAR"] = (cred["Total_Amount_ZAR"] - cred["Amount_Paid_ZAR"]).round(2)

if st.session_state.user_role == "CASHIER":
    my_shop = st.session_state.user_branch
    shop_df = df[df["Branch"] == my_shop].copy()
    shop_cred = cred[cred["Branch"] == my_shop].copy()
    unpaid_tot = shop_cred["Balance_Owed_ZAR"].sum()
    cash_till = max(0.0, shop_df["Revenue_ZAR"].sum() - unpaid_tot)

    c1, c2 = st.columns(2)
    c1.metric("💵 Expected Cash in Till", f"R {cash_till:,.2f}")
    c2.metric("📒 Unpaid Credit", f"R {unpaid_tot:,.2f}")

    ct_out, ct_in, ct_cred, ct_stk = st.tabs(list(("📤 Outbound Scan", "📥 Inbound Stock", "📒 Credit", "📦 Stock")))

    with ct_out:
        st.subheader("📤 Outbound Checkout")
        if st.toggle("📷 Open Rear Optical Barcode Scanner", value=False, key="tog_out"):
            optical_scan_widget("out", "Tap here & scan")
        scanned_out = st.text_input("Barcode / SKU:", placeholder="Tap here & scan or paste barcode...", key="scan_box_out").strip().upper()
        skus = shop_df["SKU"].tolist()
        idx_out = skus.index(scanned_out) if scanned_out in skus else 0
        pmode = st.radio("Payment Type:", list(("Cash Sale", "Credit (Skoloto)")), horizontal=True, key="out_pmode")

        with st.form("out_form", clear_on_submit=True):
            sel_sku = st.selectbox("Selected Product:", skus, index=idx_out, format_func=lambda x: f"{x} — {shop_df[shop_df['SKU']==x]['Item_Name'].values[0]}")
            ro = shop_df[shop_df["SKU"] == sel_sku].iloc[0]
            st.caption(f"Unit: **{ro['Unit_Label']}** | Price: **R {ro['Unit_Sell_Price_ZAR']:.2f}**")
            qty_out = st.number_input(f"Quantity ({ro['Unit_Label']}s):", min_value=1, value=1, step=1)
            cname = st.text_input("Customer Name (Required):") if pmode == "Credit (Skoloto)" else ""
            cnote = st.text_input("Phone / House Note:") if pmode == "Credit (Skoloto)" else ""
            if st.form_submit_button("⚡ Complete Sale", type="primary", use_container_width=True):
                i = st.session_state.retail_df[(st.session_state.retail_df["Branch"] == my_shop) & (st.session_state.retail_df["SKU"] == sel_sku)].index[0]
                if pmode == "Cash Sale":
                    st.session_state.retail_df.at[i, "Sold_Sellable_Units"] += int(qty_out)
                    st.rerun()
                elif cname.strip():
                    st.session_state.retail_df.at[i, "Sold_Sellable_Units"] += int(qty_out)
                    amt = round(int(qty_out) * float(ro["Unit_Sell_Price_ZAR"]), 2)
                    nc = pd.DataFrame([{"Credit_ID": f"CR-{len(cred)+101}", "Date_Taken": datetime.now().strftime("%Y-%m-%d %H:%M"), "Branch": my_shop, "Customer_Name": cname.strip().title(), "Customer_Contact": cnote.strip(), "Item_Name": ro["Item_Name"], "Qty_Units": int(qty_out), "Total_Amount_ZAR": amt, "Amount_Paid_ZAR": 0.0, "Status": "UNPAID", "Last_Payment_Date": "-"}])
                    st.session_state.credit_df = pd.concat([st.session_state.credit_df, nc], ignore_index=True)
                    st.rerun()
                else:
                    st.error("Enter Customer Name for Credit.")

    with ct_in:
        st.subheader("📥 Inbound Stock (Full Packs)")
        if st.toggle("📷 Open Rear Optical Pack Scanner", value=False, key="tog_in"):
            optical_scan_widget("in", "Tap here & scan or paste pack")
        scanned_in = st.text_input("Pack Barcode / SKU:", placeholder="Tap here & scan or paste pack barcode...", key="scan_box_in").strip().upper()
        in_skus = shop_df["SKU"].tolist()
        idx_in = in_skus.index(scanned_in) if scanned_in in in_skus else 0
        sel_in = st.selectbox("Select Incoming Pack:", in_skus, index=idx_in, format_func=lambda x: f"{x} — {shop_df[shop_df['SKU']==x]['Item_Name'].values[0]}", key="in_pick")
        ri = shop_df[shop_df["SKU"] == sel_in].iloc[0]
        old_cost = float(ri["Pack_Cost_ZAR"])
        st.info(f"Recalled Pack Cost: **R {old_cost:.2f}** ({int(ri['Units_Per_Pack'])} {ri['Unit_Label']}s/pack)")

        with st.form("in_form", clear_on_submit=True):
            p_in = st.number_input("Full Packs Received:", min_value=1, value=1)
            new_c = st.number_input("Receipt Pack Cost (ZAR):", min_value=0.0, value=old_cost, step=0.50)
            p_opt = st.radio("If Price Increased:", list(("Keep Existing Price (Fast)", "Update to New Price")), horizontal=True)
            if st.form_submit_button("📥 Receive Packs", type="primary", use_container_width=True):
                i = st.session_state.retail_df[(st.session_state.retail_df["Branch"] == my_shop) & (st.session_state.retail_df["SKU"] == sel_in)].index[0]
                st.session_state.retail_df.at[i, "Inbound_Packs"] += float(p_in)
                if new_c > 0 and round(new_c, 2) != round(old_cost, 2):
                    pct = round(((new_c - old_cost) / old_cost) * 100, 1) if old_cost > 0 else 0.0
                    dec = "Updated Price" if "Update" in p_opt else "Kept Existing Price"
                    if "Update" in p_opt:
                        st.session_state.retail_df.at[i, "Pack_Cost_ZAR"] = float(new_c)
                    nph = pd.DataFrame([{"Date": datetime.now().strftime("%Y-%m-%d %H:%M"), "Branch": my_shop, "SKU": sel_in, "Item_Name": ri["Item_Name"], "Old_Pack_Cost_ZAR": old_cost, "New_Pack_Cost_ZAR": float(new_c), "Change_Pct": pct, "Decision": dec}])
                    st.session_state.price_hist_df = pd.concat([st.session_state.price_hist_df, nph], ignore_index=True)
                st.rerun()

    with ct_cred:
        unp = shop_cred[shop_cred["Balance_Owed_ZAR"] > 0]
        if not unp.empty:
            pid = st.selectbox("Select Unpaid Credit ID:", unp["Credit_ID"].tolist())
            pr = unp[unp["Credit_ID"] == pid].iloc[0]
            st.write(f"**{pr['Customer_Name']}** — Owed: **R {pr['Balance_Owed_ZAR']:.2f}**")
            pamt = st.number_input("Amount Paid (ZAR):", min_value=1.0, max_value=float(pr["Balance_Owed_ZAR"]), value=float(pr["Balance_Owed_ZAR"]))
            if st.button("💰 Record Payment", type="primary", use_container_width=True):
                ci = st.session_state.credit_df[st.session_state.credit_df["Credit_ID"] == pid].index[0]
                tp = float(st.session_state.credit_df.at[ci, "Amount_Paid_ZAR"]) + float(pamt)
                st.session_state.credit_df.at[ci, "Amount_Paid_ZAR"] = tp
                st.session_state.credit_df.at[ci, "Last_Payment_Date"] = datetime.now().strftime("%Y-%m-%d %H:%M")
                st.session_state.credit_df.at[ci, "Status"] = "PAID" if tp >= float(st.session_state.credit_df.at[ci, "Total_Amount_ZAR"]) else "PARTIAL"
                st.rerun()
        fp = shop_cred.groupby(list(("Customer_Name", "Customer_Contact")), as_index=False).agg(Visits=("Credit_ID", "count"), Taken=("Total_Amount_ZAR", "sum"), Paid=("Amount_Paid_ZAR", "sum"), Owed=("Balance_Owed_ZAR", "sum"), Last_Paid=("Last_Payment_Date", "max"))
        st.dataframe(fp, use_container_width=True, hide_index=True)

    with ct_stk:
        st.dataframe(shop_df[list(("SKU", "Item_Name", "Unit_Label", "Remaining_Sellable_Units", "Remaining_Packs", "Unit_Sell_Price_ZAR"))], use_container_width=True, hide_index=True)
    st.stop()

branches = list(("ALL SHOPS (Combined)",)) + sorted(df["Branch"].unique().tolist())
sel_br = st.selectbox("📍 Filter View by Shop:", branches)
v_df = df if sel_br == "ALL SHOPS (Combined)" else df[df["Branch"] == sel_br]
v_cred = cred if sel_br == "ALL SHOPS (Combined)" else cred[cred["Branch"] == sel_br]

tot_rev = v_df["Revenue_ZAR"].sum()
tot_prof = v_df["Net_Profit_ZAR"].sum()
margin_pct = round((tot_prof / tot_rev) * 100, 1) if tot_rev > 0 else 0.0

k1, k2, k3, k4 = st.columns(4)
k1.metric("💵 Sales", f"R {tot_rev:,.2f}")
k2.metric("🧾 Cost", f"R {v_df['COGS_ZAR'].sum():,.2f}")
k3.metric("📈 Net Profit", f"R {tot_prof:,.2f}", delta=f"{margin_pct}% Margin")
k4.metric("📒 Unpaid Credit", f"R {v_cred['Balance_Owed_ZAR'].sum():,.2f}")

ot1, ot2, ot3, ot4 = st.tabs(list(("🏆 Margins & Shops", "📈 Price Trends", "📒 Credit", "➕ Setup")))
with ot1:
    b_comp = df.groupby("Branch", as_index=False).agg(Sales=("Revenue_ZAR", "sum"), Cost=("COGS_ZAR", "sum"), Profit=("Net_Profit_ZAR", "sum"), Stock_Val=("Stock_Cost_Value_ZAR", "sum"))
    b_comp["Margin_Pct"] = np.where(b_comp["Sales"] > 0, ((b_comp["Profit"] / b_comp["Sales"]) * 100).round(1), 0.0)
    st.dataframe(b_comp, use_container_width=True, hide_index=True)
    o_cols = list(("Branch", "SKU", "Item_Name", "Sold_Sellable_Units", "Remaining_Sellable_Units", "COGS_ZAR", "Revenue_ZAR", "Net_Profit_ZAR", "Profit_Margin_Pct"))
    st.dataframe(v_df.sort_values(by="Net_Profit_ZAR", ascending=False)[o_cols], use_container_width=True, hide_index=True)
    for _, lm in v_df[v_df["Profit_Margin_Pct"] < 15.0].iterrows():
        st.warning(f"⚠️ **Margin Squeeze:** **{lm['Item_Name']}** ({lm['Branch']}) is at **{lm['Profit_Margin_Pct']}%**. Suggest selling at **R {round(lm['Unit_Cost_ZAR']*1.25, 2):.2f}**.")

with ot2:
    ph = st.session_state.price_hist_df if sel_br == "ALL SHOPS (Combined)" else st.session_state.price_hist_df[st.session_state.price_hist_df["Branch"] == sel_br]
    st.dataframe(ph.sort_values(by="Date", ascending=False), use_container_width=True, hide_index=True)

with ot3:
    all_fp = v_cred.groupby(list(("Customer_Name", "Customer_Contact", "Branch")), as_index=False).agg(Visits=("Credit_ID", "count"), Taken=("Total_Amount_ZAR", "sum"), Paid=("Amount_Paid_ZAR", "sum"), Owed=("Balance_Owed_ZAR", "sum"), Last_Paid=("Last_Payment_Date", "max"))
    st.dataframe(all_fp.sort_values(by="Owed", ascending=False), use_container_width=True, hide_index=True)
    st.dataframe(v_cred, use_container_width=True, hide_index=True)

with ot4:
    with st.form("o_add", clear_on_submit=True):
        in_br = st.text_input("Shop Name:", value="Shop 1 - Soweto")
        in_sku = st.text_input("Barcode / SKU:")
        in_nm = st.text_input("Product Name:")
        c1, c2 = st.columns(2)
        in_lb = c1.text_input("Selling Unit:", value="Half-Loaf")
        in_sp = c2.number_input("Pieces/Pack (1=Whole, 2=Halves, 20=Loose):", min_value=1, value=2)
        c3, c4 = st.columns(2)
        in_pk = c3.number_input("Opening Full Packs:", min_value=0.0, value=20.0)
        in_al = c4.number_input("Low Stock Alert (Pieces):", min_value=1, value=10)
        c5, c6 = st.columns(2)
        in_pc = c5.number_input("Receipt Pack Cost (ZAR):", min_value=0.0, value=14.0)
        in_up = c6.number_input("Sell Price/Piece (ZAR):", min_value=0.0, value=10.0)
        if st.form_submit_button("➕ Save Product", type="primary", use_container_width=True) and in_nm.strip():
            nr = pd.DataFrame([{"Branch": in_br.strip(), "SKU": in_sku.strip().upper() if in_sku.strip() else f"ITM-{len(df)+101}", "Item_Name": in_nm.strip(), "Unit_Label": in_lb.strip(), "Units_Per_Pack": int(in_sp), "Opening_Packs": float(in_pk), "Inbound_Packs": 0.0, "Sold_Sellable_Units": 0, "Pack_Cost_ZAR": float(in_pc), "Unit_Sell_Price_ZAR": float(in_up), "Low_Stock_Units": int(in_al)}])
            st.session_state.retail_df = pd.concat([st.session_state.retail_df, nr], ignore_index=True)
            st.rerun()
