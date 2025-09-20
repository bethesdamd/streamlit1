import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.figure_factory as ff

st.set_page_config(page_title="EDA Demo — Ingredients Supply & Sales", layout="wide")

@st.cache_data
def load_data():
    return pd.read_csv("eda_demo_dataset.csv", parse_dates=["order_date"])

df = load_data()

# ── Sidebar filters ─────────────────────────────────────────────────────────────
st.sidebar.header("Filters")
date_min, date_max = df["order_date"].min(), df["order_date"].max()
date_range = st.sidebar.date_input("Order date range", (date_min, date_max), min_value=date_min, max_value=date_max)
regions = st.sidebar.multiselect("Region", sorted(df["region"].unique()))
states = st.sidebar.multiselect("State", sorted(df["state"].unique()))
products = st.sidebar.multiselect("Product", sorted(df["product"].unique()))
channels = st.sidebar.multiselect("Channel", sorted(df["channel"].unique()))
segments = st.sidebar.multiselect("Customer Segment", sorted(df["customer_segment"].unique()))
promo_only = st.sidebar.checkbox("Promo orders only", value=False)

f = (df["order_date"].between(pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])))
if regions:  f &= df["region"].isin(regions)
if states:   f &= df["state"].isin(states)
if products: f &= df["product"].isin(products)
if channels: f &= df["channel"].isin(channels)
if segments: f &= df["customer_segment"].isin(segments)
if promo_only: f &= df["promo_flag"] == True

d = df.loc[f].copy()

# ── KPI row ────────────────────────────────────────────────────────────────────
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Revenue", f"${d['sales_usd'].sum():,.0f}")
c2.metric("Units", f"{int(d['units'].sum()):,}")
c3.metric("Gross Margin", f"{(d['gross_margin_pct'].mean()*100):.1f}%")
c4.metric("On-time %", f"{(d['on_time'].mean()*100):.1f}%")
c5.metric("Defect Rate", f"{(d['defect_rate'].mean()*100):.2f}%")

st.divider()

# ── Time Series & Mix ─────────────────────────────────────────────────────────
t1, t2 = st.columns((2,1.3))
with t1:
    ts = d.groupby("order_date", as_index=False)["sales_usd"].sum()
    fig = px.line(ts, x="order_date", y="sales_usd", title="Revenue over Time")
    st.plotly_chart(fig, use_container_width=True)

with t2:
    mix = d.groupby("product", as_index=False)["sales_usd"].sum().sort_values("sales_usd", ascending=False)
    fig = px.bar(mix, x="sales_usd", y="product", orientation="h", title="Product Mix (Revenue)")
    st.plotly_chart(fig, use_container_width=True)

# ── Distribution & Outliers ───────────────────────────────────────────────────
c1, c2 = st.columns(2)
with c1:
    fig = px.box(d, x="product", y="unit_price_usd", color="product", points="suspectedoutliers",
                 title="Unit Price by Product (Outliers Visible)")
    st.plotly_chart(fig, use_container_width=True)

with c2:
    fig = px.histogram(d, x="lead_time_days", nbins=25, color="warehouse", barmode="overlay",
                       title="Lead Time Distribution by Warehouse", marginal="box")
    st.plotly_chart(fig, use_container_width=True)

# ── Relationships ─────────────────────────────────────────────────────────────
c3, c4 = st.columns(2)
with c3:
    fig = px.scatter(d, x="distance_km", y="freight_cost_usd", color="region",
                     size="units", hover_data=["state","warehouse","product"],
                     trendline="ols", title="Freight vs. Distance (size=units)")
    st.plotly_chart(fig, use_container_width=True)

with c4:
    fig = px.density_heatmap(d, x="gross_margin_pct", y="defect_rate", nbinsx=30, nbinsy=30,
                             histfunc="avg", color_continuous_scale="Viridis",
                             title="Margin vs. Defect Rate (density)")
    st.plotly_chart(fig, use_container_width=True)

# ── Geo (no token needed) ─────────────────────────────────────────────────────
st.subheader("Geography: Revenue by Location")
fig = px.scatter_geo(
    d, lat="lat", lon="lon",
    color="region", size="sales_usd",
    hover_name="state", hover_data=["product","sales_usd","units"],
    projection="natural earth", title="Customer Locations — Bubble = Revenue"
)
st.plotly_chart(fig, use_container_width=True)

# ── Cohorts / Segments ────────────────────────────────────────────────────────
st.subheader("Channel × Segment Performance")
pivot = d.pivot_table(index="channel", columns="customer_segment", values="sales_usd", aggfunc="sum").fillna(0)
fig = px.imshow(pivot, text_auto=".2s", aspect="auto", title="Revenue Heatmap: Channel × Segment ($)")
st.plotly_chart(fig, use_container_width=True)

# ── Table ─────────────────────────────────────────────────────────────────────
st.subheader("Detail Table")
st.dataframe(d.sort_values("order_date", ascending=False))

