import streamlit as st
if "processed_df" not in st.session_state:
    st.switch_page("app.py")
import pandas as pd
import altair as alt

df = st.session_state.processed_df

st.title("📊 Visual Dashboard & Interactive Graphs")
st.caption("💡 **Click any chart slice or product bar** to jump straight to its underlying record on the Raw Data page.")

g1, g2 = st.columns(2)

# --- GRAPH 1: CLICKABLE DONUT CHART ---
with g1:
    st.subheader("Stock Health Breakdown (Click Slice)")
    status_counts = df["Status"].value_counts().reset_index()
    status_counts.columns = list(("Status", "Count"))
    color_map = {
        "🔴 CRITICAL": "#EF4444",
        "🟡 REORDER SOON": "#F59E0B",
        "🟢 HEALTHY": "#10B981",
        "🟠 STAGNANT (Slow Mover)": "#F97316",
        "⚫ DEAD STOCK (0 Sold)": "#6B7280"
    }

    sel_status = alt.selection_point(fields=list(("Status",)), name="pick_status")
    c_scale = alt.Scale(domain=list(color_map.keys()), range=list(color_map.values()))
    donut = alt.Chart(status_counts).mark_arc(innerRadius=65, outerRadius=110).encode(
        theta=alt.Theta("Count:Q"),
        color=alt.Color("Status:N", scale=c_scale),
        tooltip=list(("Status", "Count"))
    ).add_params(sel_status).properties(height=300)

    ev1 = st.altair_chart(donut, use_container_width=True, on_select="rerun")
    if ev1 and "selection" in ev1 and "pick_status" in ev1["selection"]:
        pts = ev1["selection"]["pick_status"]
        if pts:
            st.session_state.drill_filter = pts[0]["Status"]
            st.switch_page("pages/3_Raw_Data.py")

# --- GRAPH 2: CLICKABLE TRAPPED CAPITAL BAR CHART ---
with g2:
    st.subheader("Trapped Cash by SKU (Click Bar)")
    trapped_df = df[df["Trapped_Capital_ZAR"] > 0]
    if not trapped_df.empty:
        sel_trap = alt.selection_point(fields=list(("SKU",)), name="pick_trap")
        trap_bar = alt.Chart(trapped_df).mark_bar(cornerRadiusTopRight=6, cornerRadiusBottomRight=6, color="#F97316").encode(
            x=alt.X("Trapped_Capital_ZAR:Q", title="Trapped Capital (ZAR)"),
            y=alt.Y("SKU:N", sort="-x", title="Slow/Dead SKU"),
            tooltip=list(("SKU", "Item_Name", "Current_Stock", "Days_of_Stock_Left", "Trapped_Capital_ZAR"))
        ).add_params(sel_trap).properties(height=300)

        ev2 = st.altair_chart(trap_bar, use_container_width=True, on_select="rerun")
        if ev2 and "selection" in ev2 and "pick_trap" in ev2["selection"]:
            pts = ev2["selection"]["pick_trap"]
            if pts:
                st.session_state.drill_filter = pts[0]["SKU"]
                st.switch_page("pages/3_Raw_Data.py")
    else:
        st.success("Zero cash trapped in stagnant or dead stock!")

st.divider()

# --- GRAPH 3: CLICKABLE STOCK VS REORDER COMPARISON ---
st.subheader("Current Stock vs. AI Reorder Point (Click Any Product Bar)")
comp_df = df.melt(
    id_vars=list(("SKU", "Item_Name")),
    value_vars=list(("Current_Stock", "Reorder_Point")),
    var_name="Metric",
    value_name="Units"
)

sel_comp = alt.selection_point(fields=list(("SKU",)), name="pick_comp")
comp_scale = alt.Scale(domain=list(("Current_Stock", "Reorder_Point")), range=list(("#10B981", "#F59E0B")))
grouped_chart = alt.Chart(comp_df).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
    x=alt.X("SKU:N", title="Product SKU (Click to view raw data)"),
    y=alt.Y("Units:Q", title="Units"),
    xOffset="Metric:N",
    color=alt.Color("Metric:N", scale=comp_scale),
    tooltip=list(("SKU", "Item_Name", "Metric", "Units"))
).add_params(sel_comp).properties(height=320)

ev3 = st.altair_chart(grouped_chart, use_container_width=True, on_select="rerun")
if ev3 and "selection" in ev3 and "pick_comp" in ev3["selection"]:
    pts = ev3["selection"]["pick_comp"]
    if pts:
        st.session_state.drill_filter = pts[0]["SKU"]
        st.switch_page("pages/3_Raw_Data.py")
