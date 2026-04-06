"""
dashboard.py
────────────
Streamlit dashboard for the E-Commerce Sales Analytics project.

Usage:
  streamlit run dashboard.py
"""

import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ═══════════════════════════════════════════════════════════════════════════════
# Page configuration
# ═══════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="E-Commerce Sales Analytics",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Dark sidebar */
    [data-testid="stSidebar"] { background-color: #0f172a; }
    [data-testid="stSidebar"] * { color: #e2e8f0 !important; }

    /* KPI cards */
    .kpi-card {
        background: linear-gradient(135deg, #1e293b, #334155);
        border-radius: 12px;
        padding: 20px 24px;
        border-left: 4px solid #38bdf8;
        color: #f1f5f9;
        margin-bottom: 8px;
    }
    .kpi-value { font-size: 2rem; font-weight: 700; color: #38bdf8; }
    .kpi-label { font-size: 0.85rem; color: #94a3b8; letter-spacing: 0.05em; text-transform: uppercase; }

    /* Section headers */
    .section-header {
        font-size: 1.1rem; font-weight: 600;
        color: #38bdf8; border-bottom: 1px solid #334155;
        padding-bottom: 6px; margin-top: 24px; margin-bottom: 12px;
    }

    /* Top customer badge */
    .top-badge {
        background: linear-gradient(90deg, #f59e0b, #ef4444);
        color: white; border-radius: 20px;
        padding: 4px 14px; font-weight: 700; font-size: 0.8rem;
    }

    /* General chart background */
    .js-plotly-plot .plotly .bg { fill: transparent !important; }
</style>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# Data loading helpers
# ═══════════════════════════════════════════════════════════════════════════════
PROCESSED = "processed"

@st.cache_data
def load(filename: str) -> pd.DataFrame:
    path = os.path.join(PROCESSED, filename)
    if not os.path.exists(path):
        st.error(f"Missing file: {path}  —  Run spark_processing.py first.")
        st.stop()
    return pd.read_csv(path)

# Load all pre-aggregated outputs
df_clean        = load("sales_clean.csv")
df_total_rev    = load("total_revenue.csv")
df_aov          = load("aov.csv")
df_top10_prod   = load("top10_products.csv")
df_cat          = load("revenue_by_category.csv")
df_city         = load("revenue_by_city.csv")
df_daily        = load("revenue_trend_daily.csv")
df_monthly      = load("monthly_revenue.csv")
df_top_cust     = load("top_customers.csv")
df_most_sold    = load("most_sold_products.csv")
df_cat_contrib  = load("category_contribution.csv")

# Ensure date column is parsed correctly
df_clean["Date"] = pd.to_datetime(df_clean["Date"])
df_daily["Date"] = pd.to_datetime(df_daily["Date"])

# ═══════════════════════════════════════════════════════════════════════════════
# Sidebar — Filters
# ═══════════════════════════════════════════════════════════════════════════════
st.sidebar.image(
    "https://img.icons8.com/fluency/96/shopping-cart.png", width=60
)
st.sidebar.title("🛒 Sales Analytics")
st.sidebar.markdown("---")

# Category filter
all_categories = ["All"] + sorted(df_clean["Category"].unique().tolist())
sel_category = st.sidebar.selectbox("📦 Filter by Category", all_categories)

# City filter
all_cities = ["All"] + sorted(df_clean["City"].unique().tolist())
sel_city = st.sidebar.selectbox("🏙️ Filter by City", all_cities)

# Product search
search_product = st.sidebar.text_input("🔍 Search Product", placeholder="e.g. iPhone")

st.sidebar.markdown("---")
st.sidebar.caption("Data pipeline: PySpark → Pandas → Streamlit")

# ── Apply filters to full dataset ─────────────────────────────────────────────
df_filtered = df_clean.copy()
if sel_category != "All":
    df_filtered = df_filtered[df_filtered["Category"] == sel_category]
if sel_city != "All":
    df_filtered = df_filtered[df_filtered["City"] == sel_city]
if search_product.strip():
    df_filtered = df_filtered[
        df_filtered["Product"].str.contains(search_product.strip(), case=False, na=False)
    ]

# Derived filtered aggregations (used in charts when filters are active)
def filtered_agg(col_group: str, value_col: str = "Revenue") -> pd.DataFrame:
    return (
        df_filtered.groupby(col_group)[value_col]
        .sum().reset_index()
        .rename(columns={value_col: "TotalRevenue"})
        .sort_values("TotalRevenue", ascending=False)
    )

using_filter = (sel_category != "All" or sel_city != "All" or search_product.strip() != "")

# Filtered revenue values for KPIs
filtered_total_rev = df_filtered["Revenue"].sum()
filtered_orders    = df_filtered["OrderID"].nunique()
filtered_aov_val   = filtered_total_rev / filtered_orders if filtered_orders else 0

# ═══════════════════════════════════════════════════════════════════════════════
# Header
# ═══════════════════════════════════════════════════════════════════════════════
st.title("📊 E-Commerce Sales Analytics Dashboard")
st.caption("Powered by Apache Spark + Streamlit  |  Synthetic dataset — 8 000 orders")
if using_filter:
    active = []
    if sel_category != "All": active.append(f"Category: **{sel_category}**")
    if sel_city      != "All": active.append(f"City: **{sel_city}**")
    if search_product.strip(): active.append(f"Product search: **{search_product}**")
    st.info("🔽 Active filters: " + "  ·  ".join(active))

st.markdown("---")

# ═══════════════════════════════════════════════════════════════════════════════
# KPI Row
# ═══════════════════════════════════════════════════════════════════════════════
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">💰 Total Revenue</div>
        <div class="kpi-value">₹{filtered_total_rev:,.0f}</div>
    </div>""", unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">🛍️ Total Orders</div>
        <div class="kpi-value">{filtered_orders:,}</div>
    </div>""", unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">📈 Avg Order Value (AOV)</div>
        <div class="kpi-value">₹{filtered_aov_val:,.0f}</div>
    </div>""", unsafe_allow_html=True)

with col4:
    top_cust_id      = df_top_cust.iloc[0]["CustomerID"]
    top_cust_spending= df_top_cust.iloc[0]["TotalSpending"]
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">🏆 Top Customer</div>
        <div class="kpi-value" style="font-size:1.4rem">{top_cust_id}</div>
        <div class="kpi-label">₹{top_cust_spending:,.0f} spent</div>
    </div>""", unsafe_allow_html=True)

st.markdown("---")

# ═══════════════════════════════════════════════════════════════════════════════
# Row 2 — Top Products & Revenue by Category
# ═══════════════════════════════════════════════════════════════════════════════
col_a, col_b = st.columns([6, 4])

with col_a:
    st.markdown('<div class="section-header">🏆 Top 10 Products by Revenue</div>', unsafe_allow_html=True)

    if using_filter:
        data_prod = (
            df_filtered.groupby(["Product","Category"])["Revenue"]
            .sum().reset_index()
            .rename(columns={"Revenue":"TotalRevenue"})
            .nlargest(10, "TotalRevenue")
        )
    else:
        data_prod = df_top10_prod

    fig_prod = px.bar(
        data_prod.sort_values("TotalRevenue"),
        x="TotalRevenue", y="Product", orientation="h",
        color="TotalRevenue",
        color_continuous_scale="Blues",
        labels={"TotalRevenue": "Revenue (₹)", "Product": ""},
        template="plotly_dark",
    )
    fig_prod.update_layout(
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        coloraxis_showscale=False, height=380,
        margin=dict(l=0, r=10, t=10, b=10),
    )
    st.plotly_chart(fig_prod, use_container_width=True)

with col_b:
    st.markdown('<div class="section-header">🍕 Revenue by Category</div>', unsafe_allow_html=True)

    if using_filter:
        data_cat = filtered_agg("Category")
    else:
        data_cat = df_cat.rename(columns={"TotalRevenue":"TotalRevenue"})

    fig_pie = px.pie(
        data_cat, names="Category", values="TotalRevenue",
        hole=0.45, template="plotly_dark",
        color_discrete_sequence=px.colors.qualitative.Bold,
    )
    fig_pie.update_traces(textinfo="percent+label", pull=[0.04]*len(data_cat))
    fig_pie.update_layout(
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        showlegend=False, height=380,
        margin=dict(l=10, r=10, t=10, b=10),
    )
    st.plotly_chart(fig_pie, use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════════
# Row 3 — Revenue by City & Most Sold Products
# ═══════════════════════════════════════════════════════════════════════════════
col_c, col_d = st.columns(2)

with col_c:
    st.markdown('<div class="section-header">🏙️ Revenue by City</div>', unsafe_allow_html=True)

    if using_filter:
        data_city = filtered_agg("City").head(15)
    else:
        data_city = df_city.head(15)

    fig_city = px.bar(
        data_city.sort_values("TotalRevenue"),
        x="TotalRevenue", y="City", orientation="h",
        color="TotalRevenue",
        color_continuous_scale="Teal",
        labels={"TotalRevenue": "Revenue (₹)", "City": ""},
        template="plotly_dark",
    )
    fig_city.update_layout(
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        coloraxis_showscale=False, height=420,
        margin=dict(l=0, r=10, t=10, b=10),
    )
    st.plotly_chart(fig_city, use_container_width=True)

with col_d:
    st.markdown('<div class="section-header">📦 Most Sold Products (by Quantity)</div>', unsafe_allow_html=True)

    if using_filter:
        data_qty = (
            df_filtered.groupby("Product")["Quantity"]
            .sum().reset_index()
            .rename(columns={"Quantity":"TotalQuantity"})
            .nlargest(10, "TotalQuantity")
        )
    else:
        data_qty = df_most_sold

    fig_qty = px.bar(
        data_qty.sort_values("TotalQuantity"),
        x="TotalQuantity", y="Product", orientation="h",
        color="TotalQuantity",
        color_continuous_scale="Oranges",
        labels={"TotalQuantity": "Units Sold", "Product": ""},
        template="plotly_dark",
    )
    fig_qty.update_layout(
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        coloraxis_showscale=False, height=420,
        margin=dict(l=0, r=10, t=10, b=10),
    )
    st.plotly_chart(fig_qty, use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════════
# Row 4 — Revenue Trends
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header">📅 Revenue Trend over Time (Daily)</div>', unsafe_allow_html=True)

if using_filter:
    daily_data = (
        df_filtered.groupby("Date")["Revenue"]
        .sum().reset_index()
        .rename(columns={"Revenue":"DailyRevenue"})
        .sort_values("Date")
    )
else:
    daily_data = df_daily

fig_daily = px.line(
    daily_data, x="Date", y="DailyRevenue",
    labels={"DailyRevenue": "Revenue (₹)", "Date": ""},
    template="plotly_dark",
    color_discrete_sequence=["#38bdf8"],
)
fig_daily.update_traces(line_width=1.5)
fig_daily.update_layout(
    plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
    height=280, margin=dict(l=0, r=0, t=10, b=10),
)
st.plotly_chart(fig_daily, use_container_width=True)

# Monthly trend
st.markdown('<div class="section-header">📆 Monthly Revenue Trend</div>', unsafe_allow_html=True)

if using_filter:
    monthly_data = (
        df_filtered.groupby("YearMonth")["Revenue"]
        .sum().reset_index()
        .rename(columns={"Revenue":"MonthlyRevenue"})
        .sort_values("YearMonth")
    )
else:
    monthly_data = df_monthly

fig_monthly = px.bar(
    monthly_data, x="YearMonth", y="MonthlyRevenue",
    labels={"MonthlyRevenue": "Revenue (₹)", "YearMonth": "Month"},
    template="plotly_dark",
    color="MonthlyRevenue",
    color_continuous_scale="Viridis",
)
fig_monthly.update_layout(
    plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
    coloraxis_showscale=False, height=300,
    margin=dict(l=0, r=0, t=10, b=10),
    xaxis_tickangle=-45,
)
st.plotly_chart(fig_monthly, use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════════
# Row 5 — Top Customers & Category Contribution
# ═══════════════════════════════════════════════════════════════════════════════
col_e, col_f = st.columns([5, 5])

with col_e:
    st.markdown('<div class="section-header">👥 Top 20 Customers by Spending</div>', unsafe_allow_html=True)

    # Highlight top customer with a badge
    df_cust_display = df_top_cust.copy()
    df_cust_display["TotalSpending"] = df_cust_display["TotalSpending"].map("₹{:,.0f}".format)

    def highlight_top(row):
        if row.name == 0:
            return ["background-color: #1e3a5f; color: #38bdf8; font-weight: bold"] * len(row)
        return [""] * len(row)

    st.dataframe(
        df_cust_display.style.apply(highlight_top, axis=1),
        use_container_width=True, height=400,
    )

with col_f:
    st.markdown('<div class="section-header">📊 Category Contribution to Revenue (%)</div>', unsafe_allow_html=True)

    fig_contrib = px.bar(
        df_cat_contrib.sort_values("ContributionPct", ascending=True),
        x="ContributionPct", y="Category", orientation="h",
        color="ContributionPct",
        color_continuous_scale="RdYlGn",
        text="ContributionPct",
        labels={"ContributionPct": "Contribution (%)", "Category": ""},
        template="plotly_dark",
    )
    fig_contrib.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig_contrib.update_layout(
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        coloraxis_showscale=False, height=400,
        margin=dict(l=0, r=40, t=10, b=10),
    )
    st.plotly_chart(fig_contrib, use_container_width=True)


# ═══════════════════════════════════════════════════════════════════════════════
# Row 6
# ═══════════════════════════════════════════════════════════════════════════════
col_title, col_search = st.columns([3, 2])

with col_title:
    st.markdown('<div class="section-header">👤 Customer Details</div>', unsafe_allow_html=True)

with col_search:
    search_customer = st.text_input(
        "🔍 Search",
        placeholder="Enter Customer ID..."
    )

if search_customer.strip():
    customer_df = df_clean[
        df_clean["CustomerID"].str.contains(search_customer.strip(), case=False, na=False)
    ]

    if not customer_df.empty:
        total_spent = customer_df["Revenue"].sum()
        total_orders = customer_df["OrderID"].nunique()

        col1, col2 = st.columns(2)

        with col1:
            st.metric("💰 Total Spending", f"₹{total_spent:,.0f}")

        with col2:
            st.metric("🛒 Total Orders", total_orders)

        st.markdown("### 🧾 Customer Orders")
        st.dataframe(customer_df.sort_values("Date", ascending=False), use_container_width=True)

    else:
        st.warning("No customer found with that ID.")

# ═══════════════════════════════════════════════════════════════════════════════
# Row 7 — Filtered Raw Data Preview
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("---")
with st.expander("🔎 Filtered Data Preview (first 500 rows)"):
    st.dataframe(df_filtered.head(500), use_container_width=True)
    st.caption(f"Showing {min(500, len(df_filtered))} of {len(df_filtered)} filtered rows.")



# ── Footer ──────────────────────────────────────────────────────────────────
st.markdown("---")
st.caption(
    "🚀 Built with **Apache Spark (PySpark)** for data processing  "
    "and **Streamlit + Plotly** for visualisation  |  "
    "Scalable E-Commerce Sales Analytics Dashboard"
)