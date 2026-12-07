import streamlit as st
import pandas as pd
import altair as alt

df = st.session_state.processed_df

st.title("🧠 Executive Insights & Adaptive AI Analysis")
st.caption("Identifies both fast-moving stockout risks and cash trapped in stagnant/dead inventory.")

crit = df[df["Status"] == "🔴 CRITICAL"]
dead_stagnant = df[df["Status"].isin(list(("⚫ DEAD STOCK (0 Sold)", "🟠 STAGNANT (Slow Mover)")))]
trapped_cash = df["Trapped_Capital_ZAR"].sum()
total_po = df["Est_Order_Cost_ZAR"].sum()

k1, k2, k3, k4 = st.columns(4)
k1.metric("🔴 Critical Stockouts", f"{len(crit)} SKUs", delta="Order Immediately", delta_color="inverse")
k2.metric("⚫🟠 Dead / Stagnant", f"{len(dead_stagnant)} SKUs", delta="Slow / Non-Moving", delta_color="off")
k3.metric("💸 Cash Trapped in Stock", f"R {trapped_cash:,.2f}", delta="Liquidate / Discount", delta_color="inverse")
k4.metric("💰 Required PO Spend", f"R {total_po:,.2f}", delta="Fast-Moving Replenishment")

st.divider()

col_left, col_right = st.columns(2)

with col_left:
    st.subheader("🚨 Fast-Mover Stockout Alerts")
    if not crit.empty:
        for _, row in crit.iterrows():
            st.error(
                f"**{row['Item_Name']} (`{row['SKU']}`)** runs out in **{row['Days_of_Stock_Left']} days** "
                f"(Lead time: {row['Supplier_Lead_Time_Days']}d | Learned Buffer: {int(row['Learned_Buffer_Pct']*100)}%). "
                f"Order **{row['Suggested_Order_Qty']} units** (R {row['Est_Order_Cost_ZAR']:,.2f})."
            )
    else:
        st.success("✅ Zero critical stockout risks detected.")

with col_right:
    st.subheader("🕸️ Dead & Stagnant Stock (Cash Recovery)")
    if not dead_stagnant.empty:
        for _, row in dead_stagnant.iterrows():
            if row["Total_90d_Sales"] == 0:
                st.warning(
                    f"**⚫ DEAD STOCK — {row['Item_Name']} (`{row['SKU']}`):** **0 units sold in 90 days**. "
                    f"**{row['Current_Stock']} units** sitting idle (**R {row['Trapped_Capital_ZAR']:,.2f}** trapped). "
                    f"Action: Run clearance promo or return to supplier."
                )
            else:
                st.info(
                    f"**🟠 STAGNANT — {row['Item_Name']} (`{row['SKU']}`):** **{row['Days_of_Stock_Left']} days of cover** on shelf. "
                    f"**R {row['Trapped_Capital_ZAR']:,.2f}** tied up. Action: Pause reordering and bundle with fast movers."
                )
    else:
        st.success("✅ Healthy stock turnover—no stagnant inventory detected.")

st.divider()

st.subheader("🔮 Adaptive ML Demand & Volatility Inspector")
selected_item = st.selectbox("Select any product to inspect its learned trajectory:", df["Item_Name"].tolist())
item_row = df[df["Item_Name"] == selected_item].iloc[0]

c_chart, c_meta = st.columns([2, 1])
with c_chart:
    traj_df = pd.DataFrame({
        "Timeline": list(("1. Month 1", "2. Month 2", "3. Month 3 (+Live Scans)", "4. AI Next-Month Forecast")),
        "Units": list((item_row["Month_1_Sales"], item_row["Month_2_Sales"], item_row["Effective_Month_3"], item_row["Predicted_Next_30d_Sales"])),
        "Type": list(("Historical", "Historical", "Historical", "AI Prediction"))
    })
    bar = alt.Chart(traj_df).mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8, size=55).encode(
        x=alt.X("Timeline:N", sort=None, title="Period"),
        y=alt.Y("Units:Q", title="Units"),
        color=alt.Color("Type:N", scale=alt.Scale(domain=list(("Historical", "AI Prediction")), range=list(("#3B82F6", "#10B981")))),
        tooltip=list(("Timeline", "Units", "Type"))
    ).properties(height=280)
    st.altair_chart(bar, use_container_width=True)

with c_meta:
    st.markdown("**How AI Adapted to This Item**")
    st.write(f"**Classification:** {item_row['Status']}")
    st.write(f"**Demand Volatility Score:** {item_row['Demand_Volatility']} *(0 = steady, >0.3 = erratic)*")
    st.write(f"**Auto-Tuned Safety Buffer:** {int(item_row['Learned_Buffer_Pct']*100)}%")
    st.write(f"**Capital Tied on Shelf:** R {item_row['Stock_Value_ZAR']:,.2f}")
    if item_row["Live_Scan_Out_Qty"] > 0:
        st.success(f"🧠 Learned from **{int(item_row['Live_Scan_Out_Qty'])}** live barcode scans today!")
