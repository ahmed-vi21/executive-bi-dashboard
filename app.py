
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

# ---------------------------- Page setup ----------------------------
st.set_page_config(page_title="Executive BI | Superstore", page_icon="📊", layout="wide")
DATA_PATH = Path(__file__).parent / "data" / "Sample - Superstore.csv"

st.markdown("""
<style>
    .block-container {padding-top: 1.7rem; padding-bottom: 2rem;}
    [data-testid="stMetric"] {background: linear-gradient(135deg,#111827,#1e293b);
        border: 1px solid #334155; padding: 16px 18px; border-radius: 14px;}
    [data-testid="stMetricLabel"] {color:#cbd5e1;}
    [data-testid="stMetricValue"] {color:#f8fafc;}
    h1, h2, h3 {letter-spacing: -0.03em;}
    div[data-testid="stAlert"] {border-radius: 12px;}
</style>
""", unsafe_allow_html=True)

st.title("📊 Executive Business Intelligence Dashboard")
st.caption("SUPERSTORE PERFORMANCE | Sales • Profitability • Customers • Products")

# ---------------------------- Data loading & cleaning ----------------------------
@st.cache_data(show_spinner="Loading and preparing business data...")
def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, encoding="latin1")
    df.columns = [str(c).strip() for c in df.columns]

    # Normalize common column-name variations into the Sample Superstore schema.
    aliases = {
        "Order Date": ["Order Date", "order_date", "OrderDate"],
        "Ship Date": ["Ship Date", "ship_date", "ShipDate"],
        "Sales": ["Sales", "sales", "Revenue"],
        "Profit": ["Profit", "profit"],
        "Quantity": ["Quantity", "quantity", "Qty"],
        "Discount": ["Discount", "discount"],
        "Region": ["Region", "region"],
        "Category": ["Category", "category"],
        "Sub-Category": ["Sub-Category", "Sub Category", "subcategory"],
        "Segment": ["Segment", "segment"],
        "Ship Mode": ["Ship Mode", "ShipMode", "ship_mode"],
        "Customer ID": ["Customer ID", "CustomerID", "customer_id"],
        "Customer Name": ["Customer Name", "CustomerName", "customer_name"],
        "Order ID": ["Order ID", "OrderID", "order_id"],
        "State": ["State", "state"],
        "City": ["City", "city"],
        "Product Name": ["Product Name", "ProductName", "product_name"],
    }
    rename = {}
    for canonical, choices in aliases.items():
        found = next((c for c in choices if c in df.columns), None)
        if found and found != canonical:
            rename[found] = canonical
    df = df.rename(columns=rename)

    required = ["Order Date", "Sales", "Profit", "Quantity", "Region", "Category"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))

    df["Order Date"] = pd.to_datetime(df["Order Date"], errors="coerce")
    if "Ship Date" in df:
        df["Ship Date"] = pd.to_datetime(df["Ship Date"], errors="coerce")
    for col in ["Sales", "Profit", "Quantity", "Discount"]:
        if col in df:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["Order Date", "Sales", "Profit", "Quantity", "Region", "Category"])
    df = df.drop_duplicates()
    df["Year"] = df["Order Date"].dt.year
    df["Month"] = df["Order Date"].dt.to_period("M").dt.to_timestamp()
    df["Month Label"] = df["Month"].dt.strftime("%b %Y")
    if "Order ID" not in df:
        df["Order ID"] = df.index.astype(str)
    if "Customer ID" not in df:
        df["Customer ID"] = "Unknown"
    if "Segment" not in df:
        df["Segment"] = "Not provided"
    if "Sub-Category" not in df:
        df["Sub-Category"] = "Not provided"
    if "Ship Mode" not in df:
        df["Ship Mode"] = "Not provided"
    return df

if not DATA_PATH.exists():
    st.error("Dataset not found. Add the real Kaggle Sample Superstore CSV to `data/Sample - Superstore.csv`.")
    st.markdown("""
    **Dataset download:** [Kaggle — Superstore Dataset Final](https://www.kaggle.com/datasets/vivek468/superstore-dataset-final)

    1. Download and extract the CSV from Kaggle.
    2. Rename the file to `Sample - Superstore.csv`.
    3. Put it inside the project's `data/` folder.
    4. Restart the app.
    """)
    st.stop()

try:
    raw = load_data(str(DATA_PATH))
except Exception as exc:
    st.error(f"Could not read the dataset: {exc}")
    st.info("Check the CSV encoding and ensure it contains Order Date, Sales, Profit, Quantity, Region and Category columns.")
    st.stop()

# ---------------------------- Sidebar filters ----------------------------
st.sidebar.title("🎛️ Dashboard Filters")
st.sidebar.caption("All KPIs and charts update with these filters.")
date_min, date_max = raw["Order Date"].min().date(), raw["Order Date"].max().date()
date_range = st.sidebar.date_input("Order date range", value=(date_min, date_max),
                                   min_value=date_min, max_value=date_max)
regions = st.sidebar.multiselect("Region", sorted(raw["Region"].dropna().unique()),
                                 default=sorted(raw["Region"].dropna().unique()))
categories = st.sidebar.multiselect("Category", sorted(raw["Category"].dropna().unique()),
                                    default=sorted(raw["Category"].dropna().unique()))
segments = st.sidebar.multiselect("Customer segment", sorted(raw["Segment"].dropna().unique()),
                                  default=sorted(raw["Segment"].dropna().unique()))
if len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = date_min, date_max

filtered = raw[
    raw["Order Date"].dt.date.between(start_date, end_date)
    & raw["Region"].isin(regions)
    & raw["Category"].isin(categories)
    & raw["Segment"].isin(segments)
].copy()

if filtered.empty:
    st.warning("No records match the selected filters. Widen the date range or select at least one region, category and segment.")
    st.stop()

# ---------------------------- KPI calculations ----------------------------
sales = filtered["Sales"].sum()
profit = filtered["Profit"].sum()
orders = filtered["Order ID"].nunique()
customers = filtered["Customer ID"].nunique()
margin = (profit / sales * 100) if sales else 0
avg_order = sales / orders if orders else 0

# Compare with previous period of equal length, bounded by available dataset.
period_days = max((end_date - start_date).days + 1, 1)
prev_end = pd.Timestamp(start_date) - pd.Timedelta(days=1)
prev_start = prev_end - pd.Timedelta(days=period_days - 1)
previous = raw[
    raw["Order Date"].dt.date.between(prev_start.date(), prev_end.date())
    & raw["Region"].isin(regions)
    & raw["Category"].isin(categories)
    & raw["Segment"].isin(segments)
]
prev_sales = previous["Sales"].sum()
sales_delta = ((sales - prev_sales) / abs(prev_sales) * 100) if prev_sales else None

st.subheader("Executive snapshot")
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Sales", f"${sales:,.0f}", f"{sales_delta:+.1f}% vs previous period" if sales_delta is not None else "No prior-period baseline")
k2.metric("Total Profit", f"${profit:,.0f}")
k3.metric("Orders", f"{orders:,}")
k4.metric("Customers", f"{customers:,}")
k5.metric("Profit Margin", f"{margin:.1f}%")
st.caption(f"Showing {len(filtered):,} transaction rows • {start_date:%d %b %Y} – {end_date:%d %b %Y}")

# ---------------------------- Visual 1: trend ----------------------------
st.divider()
left, right = st.columns([1.65, 1])
monthly = (filtered.groupby("Month", as_index=False)
           .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum")))
with left:
    st.subheader("📈 Revenue & profit trend")
    fig = px.line(monthly, x="Month", y=["Sales", "Profit"], markers=True,
                  labels={"value": "Amount (USD)", "Month": "Order month", "variable": "Metric"},
                  template="plotly_dark")
    fig.update_layout(legend_title_text="", hovermode="x unified", margin=dict(l=10,r=10,t=25,b=10))
    st.plotly_chart(fig, use_container_width=True)
with right:
    st.subheader("🧩 Sales mix by category")
    cat = filtered.groupby("Category", as_index=False)["Sales"].sum()
    fig = px.pie(cat, names="Category", values="Sales", hole=.58, template="plotly_dark")
    fig.update_layout(margin=dict(l=5,r=5,t=25,b=5), legend_title_text="")
    st.plotly_chart(fig, use_container_width=True)

# ---------------------------- Visual 2: comparison ----------------------------
c1, c2 = st.columns(2)
with c1:
    st.subheader("🏆 Regional performance")
    regional = filtered.groupby("Region", as_index=False).agg(Sales=("Sales","sum"), Profit=("Profit","sum"))
    fig = px.bar(regional.sort_values("Sales", ascending=False), x="Region", y=["Sales","Profit"],
                 barmode="group", template="plotly_dark", labels={"value":"Amount (USD)"})
    fig.update_layout(legend_title_text="", margin=dict(l=5,r=5,t=25,b=10))
    st.plotly_chart(fig, use_container_width=True)
with c2:
    st.subheader("🔎 Discount vs. profitability")
    if "Discount" in filtered and filtered["Discount"].notna().any():
        fig = px.scatter(filtered, x="Discount", y="Profit", color="Category",
                         size="Sales", hover_data=["Product Name"] if "Product Name" in filtered else None,
                         opacity=.65, template="plotly_dark",
                         labels={"Discount":"Discount rate","Profit":"Profit (USD)"})
        fig.update_layout(margin=dict(l=5,r=5,t=25,b=10))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Discount data is not available in this dataset.")

# ---------------------------- Drilldown ----------------------------
st.divider()
st.subheader("🔬 Product drilldown")
product_col = "Sub-Category" if "Sub-Category" in filtered else "Category"
products = filtered.groupby(product_col, as_index=False).agg(
    Sales=("Sales","sum"), Profit=("Profit","sum"), Quantity=("Quantity","sum"))
products = products.sort_values("Sales", ascending=False)
fig = px.bar(products, x="Sales", y=product_col, color="Profit", orientation="h",
             color_continuous_scale="RdYlGn", template="plotly_dark",
             hover_data=["Quantity"])
fig.update_layout(yaxis={"categoryorder":"total ascending"}, margin=dict(l=5,r=5,t=20,b=10))
st.plotly_chart(fig, use_container_width=True)

# ---------------------------- Automated insights ----------------------------
st.subheader("💡 Automated business insights")
best_category = filtered.groupby("Category")["Sales"].sum().idxmax()
best_region = filtered.groupby("Region")["Profit"].sum().idxmax()
worst_product = products.sort_values("Profit").iloc[0]
loss_rows = int((filtered["Profit"] < 0).sum())
insights = [
    f"**Revenue leader:** {best_category} is the highest-sales category in the current selection.",
    f"**Profit leader:** {best_region} generates the highest total profit among the selected regions.",
    f"**Watchlist:** {worst_product[product_col]} has the weakest total profit among the displayed product groups.",
    f"**Loss-making lines:** {loss_rows:,} of {len(filtered):,} transaction rows have negative profit."
]
for item in insights:
    st.markdown("- " + item)

# ---------------------------- Data export ----------------------------
st.divider()
st.subheader("⬇️ Filtered data")
st.download_button("Download filtered CSV", data=filtered.to_csv(index=False).encode("utf-8-sig"),
                   file_name="superstore_filtered.csv", mime="text/csv")
with st.expander("Preview filtered transactions"):
    st.dataframe(filtered.head(100), use_container_width=True, hide_index=True)

st.caption("Executive BI Dashboard • Built with Streamlit, Pandas and Plotly")
