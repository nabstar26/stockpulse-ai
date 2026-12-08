import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime

st.set_page_config(page_title="StockPulse Retail | Multi-Shop Operations", page_icon="🏪", layout="centered", initial_sidebar_state="collapsed")

st.markdown("""
    <style>
    [data-testid="stSidebarNav"] { display: none; }
    .block-container { padding-top: 1.2rem; padding-bottom: 2rem; }
    div[data-testid="stMetric"] {
        background: linear-gradient(135deg, #1E2530 0%, #161B22 100%);
        border: 1px solid #30363D; padding: 12px 16px; border-radius: 12px;
    }
    button[kind="primary"] { height: 3rem; font-size: 1.05rem; font-weight: 600; }
    </style>
""", unsafe_allow_html=True)


def get_retail_starter():
    return pd.DataFrame({
        "Branch": list(("Shop 1 - Soweto", "Shop 1 - Soweto", "Shop 1 - Soweto", "Shop 1 - Soweto", "Shop 2 - Eldorado", "Shop 2 - Eldorado")),
        "SKU": list(("BR-HALF", "HB-HALF", "CG-LOOSE", "CK-2L", "BR-HALF", "MZ-5KG")),
        "Item_Name": list(("Albany Brown Bread (Halves)", "Hubbly Flavour 50g (Halves)", "Peter Stuyvesant (Loose)", "Coca-Cola 2L (Whole)", "Albany Brown Bread (Halves)", "White Star Maize 5kg (Whole)")),
        "Unit_Label": list(("Half-Loaf", "Half-Pack", "Loose Smoke", "Bottle", "Half-Loaf", "Bag")),
        "Units_Per_Pack": list((2, 2, 20, 1, 2, 1)),
        "Opening_Packs": list((20.0, 15.0, 10.0, 36.0, 18.0, 25.0)),
        "Inbound_Packs": list((0.0, 0.0, 0.0, 0.0, 0.0, 0.0)),
        "Sold_Sellable_Units": list((22, 14, 85, 16, 18, 9)),
        "Pack_Cost_ZAR": list((14.00, 30.00, 36.00, 19.00, 14.00, 58.00)),
        "Unit_Sell_Price_ZAR": list((10.00, 20.00, 3.00, 25.00, 10.00, 72.00)),
        "Low_Stock_Units": list((12, 8, 40, 12, 12, 8))
    })

def get_credit_starter():
    return pd.DataFrame({
        "Credit_ID": list(("CR-101", "CR-102", "CR-103")),
        "Date_Taken": list(("2026-12-05 14:20", "2026-12-06 09:15", "2026-12-07 11:40")),
        "Branch": list(("Shop 1 - Soweto", "Shop 1 - Soweto", "Shop 2 - Eldorado")),
        "Customer_Name": list(("Thabo Mokoena", "Thabo Mokoena", "Lerato Khumalo")),
        "Customer_Contact": list(("072-555-0192 (House 14B)", "072-555-0192 (House 14B)", "083-555-0481")),
        "Item_Name": list(("Albany Brown Bread (Halves)", "Peter Stuyvesant (Loose)", "White Star Maize 5kg (Whole)")),
        "Qty_Units": list((2, 5, 1)),
        "Total_Amount_ZAR": list((20.00, 15.00, 72.00)),
        "Amount_Paid_ZAR": list((20.00, 0.00, 0.00)),
        "Status": list(("PAID", "UNPAID", "UNPAID")),
        "Last_Payment_Date": list(("2026-12-06 17:00", "-", "-"))
    })

for key, fn in list((("retail_df", get_retail_starter), ("credit_df", get_credit_starter))):
    if key not in st.session_state:
        st.session_state[key] = fn()
if "user_role" not in st.session_state:
    st.session_state.user_role = None
if "user_branch" not in st.session_state:
    st.session_state.user_branch = None

st.title("🏪 StockPulse Retail")
if st.session_state.user_role is None:
    with st.form("pin_login_form"):
        pin_in = st.text_input("Enter PIN (9999=Owner | 1111=Shop 1 | 2222=Shop 2):", type="password")
        if st.form_submit_button("🔓 Unlock System", type="primary", use_container_width=True):
            roles = {"9999": ("OWNER", "ALL SHOPS"), "1111": ("CASHIER", "Shop 1 - Soweto"), "2222": ("CASHIER", "Shop 2 - Eldorado")}
            if pin_in.strip() in roles:
                st.session_state.user_role, st.session_state.user_branch = roles[pin_in.strip()]
                st.rerun()
            else:
                st.error("Invalid PIN.")
    st.stop()

top1, top2 = st.columns([3, 1])
if st.session_state.user_role == "OWNER":
    top1.success("👑 **OWNER MODE**")
else:
    top1.info(f"👤 **CASHIER: {st.session_state.user_branch}**")

if top2.button("🔒 Lock", use_container_width=True):
    st.session_state.user_role = None
    st.rerun()

df = st.session_state.retail_df.copy()
df["Remaining_Sellable_Units"] = (((df["Opening_Packs"] + df["Inbound_Packs"]) * df["Units_Per_Pack"]) - df["Sold_Sellable_Units"]).round(1)
df["Remaining_Packs"] = (df["Remaining_Sellable_Units"] / df["Units_Per_Pack"]).round(2)
df["Unit_Cost_ZAR"] = (df["Pack_Cost_ZAR"] / df["Units_Per_Pack"]).round(2)
df["Revenue_ZAR"] = (df["Sold_Sellable_Units"] * df["Unit_Sell_Price_ZAR"]).round(2)
df["COGS_ZAR"] = (df["Sold_Sellable_Units"] * df["Unit_Cost_ZAR"]).round(2)
df["Net_Profit_ZAR"] = (df["Revenue_ZAR"] - df["COGS_ZAR"]).round(2)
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
    c2.metric("📒 Unpaid Credit (Skoloto)", f"R {unpaid_tot:,.2f}")

    ct1, ct2, ct3 = st.tabs(list(("⚡ Log Sale / Inbound", "📒 Customer Credit", "📦 My Shop Stock")))
    with ct1:
        with st.form("c_move", clear_on_submit=True):
            item_sel = st.selectbox("Select Product:", shop_df["Item_Name"].tolist())
            r_sel = shop_df[shop_df["Item_Name"] == item_sel].iloc[0]
            st.caption(f"Unit: **{r_sel['Unit_Label']}** (R {r_sel['Unit_Sell_Price_ZAR']:.2f} each | {int(r_sel['Units_Per_Pack'])}/pack)")
            m_type = st.radio("Type:", list(("Cash Sale", "Credit Sale (Skoloto)", "Inbound Delivery (+ Full Packs)")), horizontal=True)
            qty_in = st.number_input("Quantity (Pieces for Sale / Full Packs for Inbound):", min_value=1, value=1)
            c_name = st.text_input("Customer Name (If Credit):")
            c_info = st.text_input("Customer Phone / House Note:")
            if st.form_submit_button("✅ Confirm", type="primary", use_container_width=True):
                idx = st.session_state.retail_df[(st.session_state.retail_df["Branch"] == my_shop) & (st.session_state.retail_df["Item_Name"] == item_sel)].index[0]
                if "Inbound" in m_type:
                    st.session_state.retail_df.at[idx, "Inbound_Packs"] += float(qty_in)
                    st.rerun()
                elif "Credit" in m_type and c_name.strip():
                    st.session_state.retail_df.at[idx, "Sold_Sellable_Units"] += int(qty_in)
                    amt = round(int(qty_in) * float(r_sel["Unit_Sell_Price_ZAR"]), 2)
                    new_c = pd.DataFrame([{"Credit_ID": f"CR-{len(cred)+101}", "Date_Taken": datetime.now().strftime("%Y-%m-%d %H:%M"), "Branch": my_shop, "Customer_Name": c_name.strip().title(), "Customer_Contact": c_info.strip(), "Item_Name": item_sel, "Qty_Units": int(qty_in), "Total_Amount_ZAR": amt, "Amount_Paid_ZAR": 0.0, "Status": "UNPAID", "Last_Payment_Date": "-"}])
                    st.session_state.credit_df = pd.concat([st.session_state.credit_df, new_c], ignore_index=True)
                    st.rerun()
                elif "Cash" in m_type:
                    st.session_state.retail_df.at[idx, "Sold_Sellable_Units"] += int(qty_in)
                    st.rerun()
                else:
                    st.error("Enter Customer Name for Credit!")

    with ct2:
        unpaid_df = shop_cred[shop_cred["Balance_Owed_ZAR"] > 0]
        if not unpaid_df.empty:
            pay_id = st.selectbox("Select Unpaid Credit ID:", unpaid_df["Credit_ID"].tolist())
            p_row = unpaid_df[unpaid_df["Credit_ID"] == pay_id].iloc[0]
            st.write(f"**{p_row['Customer_Name']}** ({p_row['Customer_Contact']}) — Owed: **R {p_row['Balance_Owed_ZAR']:.2f}**")
            pay_amt = st.number_input("Amount Paid Now (ZAR):", min_value=1.0, max_value=float(p_row["Balance_Owed_ZAR"]), value=float(p_row["Balance_Owed_ZAR"]))
            if st.button("💰 Record Payment", type="primary", use_container_width=True):
                c_idx = st.session_state.credit_df[st.session_state.credit_df["Credit_ID"] == pay_id].index[0]
                tot_p = float(st.session_state.credit_df.at[c_idx, "Amount_Paid_ZAR"]) + float(pay_amt)
                st.session_state.credit_df.at[c_idx, "Amount_Paid_ZAR"] = tot_p
                st.session_state.credit_df.at[c_idx, "Last_Payment_Date"] = datetime.now().strftime("%Y-%m-%d %H:%M")
                st.session_state.credit_df.at[c_idx, "Status"] = "PAID" if tot_p >= float(st.session_state.credit_df.at[c_idx, "Total_Amount_ZAR"]) else "PARTIAL"
                st.rerun()
        st.markdown("**Customer Credit Footprint:**")
        fp = shop_cred.groupby(list(("Customer_Name", "Customer_Contact")), as_index=False).agg(Visits=("Credit_ID", "count"), Taken_ZAR=("Total_Amount_ZAR", "sum"), Paid_ZAR=("Amount_Paid_ZAR", "sum"), Owed_ZAR=("Balance_Owed_ZAR", "sum"), Last_Paid=("Last_Payment_Date", "max"))
        st.dataframe(fp, use_container_width=True, hide_index=True)

    with ct3:
        safe_cols = list(("SKU", "Item_Name", "Unit_Label", "Remaining_Sellable_Units", "Remaining_Packs", "Unit_Sell_Price_ZAR"))
        st.dataframe(shop_df[safe_cols], use_container_width=True, hide_index=True)
    st.stop()

branches = list(("ALL SHOPS (Combined)",)) + sorted(df["Branch"].unique().tolist())
sel_br = st.selectbox("📍 Filter Shop:", branches)
v_df = df if sel_br == "ALL SHOPS (Combined)" else df[df["Branch"] == sel_br]
v_cred = cred if sel_br == "ALL SHOPS (Combined)" else cred[cred["Branch"] == sel_br]

k1, k2, k3, k4 = st.columns(4)
k1.metric("💵 Sales", f"R {v_df['Revenue_ZAR'].sum():,.2f}")
k2.metric("🧾 Cost", f"R {v_df['COGS_ZAR'].sum():,.2f}")
k3.metric("📈 Net Profit", f"R {v_df['Net_Profit_ZAR'].sum():,.2f}")
k4.metric("📒 Unpaid Credit", f"R {v_cred['Balance_Owed_ZAR'].sum():,.2f}")

ot1, ot2, ot3, ot4 = st.tabs(list(("🏆 Shops & Fast Movers", "📒 All Credit & Footprints", "➕ Add / Split Rules", "🕵️ Shrinkage Audit")))
with ot1:
    st.markdown("**Branch-by-Branch Comparison:**")
    b_comp = df.groupby("Branch", as_index=False).agg(Sales_ZAR=("Revenue_ZAR", "sum"), Cost_ZAR=("COGS_ZAR", "sum"), Profit_ZAR=("Net_Profit_ZAR", "sum"), Stock_Val_ZAR=("Stock_Cost_Value_ZAR", "sum"))
    st.dataframe(b_comp, use_container_width=True, hide_index=True)
    st.markdown("**Fastest-Moving & Highest-Profit Items:**")
    o_cols = list(("Branch", "Item_Name", "Unit_Label", "Sold_Sellable_Units", "Remaining_Sellable_Units", "COGS_ZAR", "Revenue_ZAR", "Net_Profit_ZAR"))
    st.dataframe(v_df.sort_values(by="Net_Profit_ZAR", ascending=False)[o_cols], use_container_width=True, hide_index=True)
    st.download_button("📥 Download Owner Report (CSV)", data=df.to_csv(index=False), file_name="Owner_Report.csv", mime="text/csv", use_container_width=True)

with ot2:
    st.markdown("**Customer Footprint Across All Shops:**")
    all_fp = v_cred.groupby(list(("Customer_Name", "Customer_Contact", "Branch")), as_index=False).agg(Visits=("Credit_ID", "count"), Taken_ZAR=("Total_Amount_ZAR", "sum"), Paid_ZAR=("Amount_Paid_ZAR", "sum"), Owed_ZAR=("Balance_Owed_ZAR", "sum"), Last_Paid=("Last_Payment_Date", "max"))
    st.dataframe(all_fp.sort_values(by="Owed_ZAR", ascending=False), use_container_width=True, hide_index=True)
    st.markdown("**Itemized Credit Log:**")
    st.dataframe(v_cred, use_container_width=True, hide_index=True)

with ot3:
    with st.form("o_add", clear_on_submit=True):
        in_br = st.text_input("Shop Name:", value="Shop 1 - Soweto")
        in_nm = st.text_input("Product Name:", placeholder="e.g. Albany Bread (Halves)")
        c1, c2 = st.columns(2)
        in_lb = c1.text_input("Selling Unit:", value="Half-Loaf")
        in_sp = c2.number_input("Pieces per Pack (1=Whole, 2=Halves, 20=Loose):", min_value=1, value=2)
        c3, c4 = st.columns(2)
        in_pk = c3.number_input("Opening Full Packs:", min_value=0.0, value=20.0)
        in_al = c4.number_input("Low Stock Alert (Pieces):", min_value=1, value=10)
        c5, c6 = st.columns(2)
        in_pc = c5.number_input("Receipt Pack Cost (ZAR):", min_value=0.0, value=14.0)
        in_up = c6.number_input("Sell Price per Piece (ZAR):", min_value=0.0, value=10.0)
        if st.form_submit_button("➕ Save Product", type="primary", use_container_width=True) and in_nm.strip():
            nr = pd.DataFrame([{"Branch": in_br.strip(), "SKU": f"ITM-{len(df)+101}", "Item_Name": in_nm.strip(), "Unit_Label": in_lb.strip(), "Units_Per_Pack": int(in_sp), "Opening_Packs": float(in_pk), "Inbound_Packs": 0.0, "Sold_Sellable_Units": 0, "Pack_Cost_ZAR": float(in_pc), "Unit_Sell_Price_ZAR": float(in_up), "Low_Stock_Units": int(in_al)}])
            st.session_state.retail_df = pd.concat([st.session_state.retail_df, nr], ignore_index=True)
            st.rerun()

with ot4:
    aud_sh = st.selectbox("Shop to Audit:", sorted(df["Branch"].unique().tolist()), key="o_aud")
    aud_sub = df[df["Branch"] == aud_sh]
    aud_it = st.selectbox("Item Counted:", aud_sub["Item_Name"].tolist())
    ra = aud_sub[aud_sub["Item_Name"] == aud_it].iloc[0]
    exp_u = int(ra["Remaining_Sellable_Units"])
    act_u = st.number_input(f"Actual {ra['Unit_Label']}s on Shelf (System expects {exp_u}):", min_value=0, value=exp_u)
    diff = act_u - exp_u
    if diff < 0:
        st.error(f"🚨 **SHRINKAGE:** {abs(diff)} {ra['Unit_Label']}(s) missing (Cost Loss: R {abs(diff)*ra['Unit_Cost_ZAR']:,.2f})")
    elif diff > 0:
        st.warning(f"⚠️ {diff} extra {ra['Unit_Label']}(s) on shelf.")
    else:
        st.success("✅ Exact match!")
