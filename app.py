"""
E-Commerce Executive BI Dashboard
BIDM - Section 5 | Assignment 3

Upgrade of the Section 3 analysis (static Matplotlib charts) into a live,
filterable Streamlit dashboard built with Plotly.
"""
from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
DATA_PATH = Path(__file__).parent / "data" / "ecommerce_sales_analytics_5000.csv"
REQUIRED_COLUMNS = {
    "order_id", "order_date", "customer_id", "product_category", "region",
    "quantity", "unit_price", "discount", "payment_method",
    "delivery_days", "customer_rating", "revenue",
}
PLOT_TEMPLATE = "plotly_dark"
ACCENT = "#14b8a6"
BLUE = "#3b82f6"
AUTHOR = "Youssef Hossni Abdelmlek Mohamed Abdelrady  |  Seat 27421"

st.set_page_config(
    page_title="E-Commerce Executive BI Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    [data-testid="stMetric"] {
        background: #111a2e;
        border: 1px solid #1f2b45;
        border-radius: 12px;
        padding: 14px 16px;
    }
    [data-testid="stMetricLabel"] p {font-size: 0.85rem; opacity: 0.8;}
    .block-container {padding-top: 2rem;}
    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------------------------------- #
# Small helpers (work on old and new Streamlit versions)
# --------------------------------------------------------------------------- #
def show_chart(fig: go.Figure, key: str | None = None) -> None:
    fig.update_layout(
        template=PLOT_TEMPLATE,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=50, b=10),
    )
    try:
        st.plotly_chart(fig, width="stretch", key=key)
    except TypeError:
        st.plotly_chart(fig, use_container_width=True, key=key)


def show_table(data, **kwargs) -> None:
    try:
        st.dataframe(data, width="stretch", **kwargs)
    except TypeError:
        st.dataframe(data, use_container_width=True, **kwargs)


def money(value: float) -> str:
    return f"{value:,.0f}"


# --------------------------------------------------------------------------- #
# Data loading (cached)
# --------------------------------------------------------------------------- #
@st.cache_data(show_spinner="Loading data ...")
def load_data(source: str | bytes) -> pd.DataFrame:
    buffer = io.BytesIO(source) if isinstance(source, bytes) else source
    df = pd.read_csv(buffer)
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")

    df["order_date"] = pd.to_datetime(df["order_date"], format="%m/%d/%Y", errors="coerce")
    df = df.dropna(subset=["order_date"]).drop_duplicates("order_id")
    df["month"] = df["order_date"].dt.to_period("M").dt.to_timestamp()
    df["quarter"] = df["order_date"].dt.to_period("Q").dt.to_timestamp()
    df["year"] = df["order_date"].dt.year
    return df.sort_values("order_date").reset_index(drop=True)


def get_data() -> pd.DataFrame:
    if DATA_PATH.exists():
        return load_data(str(DATA_PATH))

    st.warning(
        f"Data file not found at `data/{DATA_PATH.name}`. "
        "Add it to the `data/` folder, or upload it below to try the dashboard."
    )
    uploaded = st.file_uploader("Upload the e-commerce CSV file", type="csv")
    if uploaded is None:
        st.stop()
    return load_data(uploaded.getvalue())


# --------------------------------------------------------------------------- #
# Business logic
# --------------------------------------------------------------------------- #
def compute_kpis(frame: pd.DataFrame) -> dict[str, float] | None:
    if frame.empty:
        return None
    return {
        "revenue": frame["revenue"].sum(),
        "orders": float(len(frame)),
        "aov": frame["revenue"].mean(),
        "rating": frame["customer_rating"].mean(),
        "delivery": frame["delivery_days"].mean(),
        "discount": frame["discount"].mean() * 100,
    }


def pct_delta(current: float, previous: float | None) -> str | None:
    if previous in (None, 0) or pd.isna(previous):
        return None
    return f"{(current - previous) / previous * 100:+.1f}%"


def abs_delta(current: float, previous: float | None, digits: int = 2) -> str | None:
    if previous is None or pd.isna(previous):
        return None
    return f"{current - previous:+.{digits}f}"


def build_insights(cur: pd.DataFrame, kpis: dict, targets: dict) -> list[tuple[str, str]]:
    """Automated insight engine: returns (level, message) pairs."""
    insights: list[tuple[str, str]] = []

    by_cat = cur.groupby("product_category")["revenue"].sum().sort_values(ascending=False)
    share = by_cat.iloc[0] / by_cat.sum() * 100
    insights.append(("info", f"**{by_cat.index[0]}** is the leading category with "
                             f"**{share:.1f}%** of revenue; **{by_cat.index[-1]}** is the weakest "
                             f"({by_cat.iloc[-1] / by_cat.sum() * 100:.1f}%)."))

    by_reg = cur.groupby("region")["revenue"].sum().sort_values(ascending=False)
    insights.append(("info", f"**{by_reg.index[0]}** is the strongest region "
                             f"({by_reg.iloc[0] / by_reg.sum() * 100:.1f}% of revenue)."))

    monthly = cur.groupby("month")["revenue"].sum()
    if len(monthly) > 1:
        insights.append(("info", f"Best month: **{monthly.idxmax():%b %Y}** "
                                 f"({money(monthly.max())}); weakest: **{monthly.idxmin():%b %Y}** "
                                 f"({money(monthly.min())})."))

    gap = kpis["rating"] - targets["rating"]
    if gap < 0:
        low = (cur["customer_rating"] < 3).mean() * 100
        insights.append(("error", f"ALERT: customer rating is **{kpis['rating']:.2f}**, "
                                  f"{abs(gap):.2f} below the {targets['rating']:.1f} target. "
                                  f"{low:.0f}% of the filtered orders are rated below 3."))
    else:
        insights.append(("success", f"Customer rating is **{kpis['rating']:.2f}**, "
                                    f"above the {targets['rating']:.1f} target."))

    if kpis["delivery"] > targets["delivery"]:
        insights.append(("warning", f"Average delivery takes **{kpis['delivery']:.1f} days**, "
                                    f"above the {targets['delivery']:.0f}-day target."))
    else:
        insights.append(("success", f"Average delivery takes **{kpis['delivery']:.1f} days**, "
                                    f"within the {targets['delivery']:.0f}-day target."))

    heavy = cur[cur["discount"] >= 0.25]
    if not heavy.empty and len(heavy) < len(cur):
        rest = cur[cur["discount"] < 0.25]
        insights.append(("warning", f"Orders with a discount of 25% or more are "
                                    f"**{len(heavy) / len(cur) * 100:.0f}%** of the total and their "
                                    f"average order value is {money(heavy['revenue'].mean())} "
                                    f"vs {money(rest['revenue'].mean())} for the others."))
    return insights


# --------------------------------------------------------------------------- #
# Charts
# --------------------------------------------------------------------------- #
def chart_category(cur: pd.DataFrame) -> go.Figure:
    cat = (cur.groupby("product_category", as_index=False)
              .agg(Revenue=("revenue", "sum"), Avg_Rating=("customer_rating", "mean"))
              .sort_values("Revenue"))
    fig = px.bar(
        cat, x="Revenue", y="product_category", orientation="h",
        color="Avg_Rating", color_continuous_scale="Tealgrn", text_auto=".3s",
        labels={"product_category": "Category", "Avg_Rating": "Avg rating"},
        title="Revenue by category (colour = average rating)",
    )
    return fig


def chart_trend(cur: pd.DataFrame, grain: str) -> go.Figure:
    column = {"Month": "month", "Quarter": "quarter", "Year": "year"}[grain]
    agg = (cur.groupby(column, as_index=False)
              .agg(Revenue=("revenue", "sum"), Discount=("discount", "mean")))
    agg["Discount"] *= 100
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=agg[column], y=agg["Revenue"], name="Revenue", marker_color=BLUE),
                  secondary_y=False)
    fig.add_trace(go.Scatter(x=agg[column], y=agg["Discount"], name="Avg discount %",
                             mode="lines+markers", line=dict(color=ACCENT, width=3)),
                  secondary_y=True)
    fig.update_layout(title=f"Revenue and average discount by {grain.lower()}",
                      hovermode="x unified", legend=dict(orientation="h", y=1.12))
    fig.update_yaxes(title_text="Revenue", secondary_y=False)
    fig.update_yaxes(title_text="Avg discount %", secondary_y=True)
    return fig


def chart_bubble(cur: pd.DataFrame) -> tuple[go.Figure, float | None]:
    grp = (cur.groupby(["region", "product_category"], as_index=False)
              .agg(Delivery=("delivery_days", "mean"), Rating=("customer_rating", "mean"),
                   Revenue=("revenue", "sum"), Orders=("order_id", "count")))
    fig = px.scatter(
        grp, x="Delivery", y="Rating", size="Revenue", color="product_category",
        hover_name="region", hover_data={"Orders": True, "Revenue": ":,.0f"},
        labels={"Delivery": "Avg delivery days", "Rating": "Avg customer rating",
                "product_category": "Category"},
        title="Delivery time vs customer rating (bubble = revenue)",
        size_max=45,
    )
    r2 = None
    if len(grp) >= 3 and grp["Delivery"].nunique() > 1:
        slope, intercept = np.polyfit(grp["Delivery"], grp["Rating"], 1)
        xs = np.linspace(grp["Delivery"].min(), grp["Delivery"].max(), 20)
        fig.add_trace(go.Scatter(x=xs, y=slope * xs + intercept, mode="lines",
                                 name="OLS trend", line=dict(color="#f59e0b", dash="dash")))
        r2 = float(np.corrcoef(grp["Delivery"], grp["Rating"])[0, 1] ** 2)
    return fig, r2


def chart_sunburst(cur: pd.DataFrame) -> go.Figure:
    grp = cur.groupby(["region", "product_category", "payment_method"], as_index=False)["revenue"].sum()
    return px.sunburst(grp, path=["region", "product_category", "payment_method"], values="revenue",
                       color="revenue", color_continuous_scale="Tealgrn",
                       title="Drill-down: region > category > payment method")


def chart_payment(cur: pd.DataFrame) -> go.Figure:
    grp = cur.groupby("payment_method", as_index=False)["revenue"].sum()
    fig = px.pie(grp, names="payment_method", values="revenue", hole=0.55,
                 title="Payment method mix")
    fig.update_traces(textinfo="percent+label")
    return fig


def chart_box(cur: pd.DataFrame) -> go.Figure:
    return px.box(cur, x="region", y="revenue", color="region", points="outliers",
                  title="Order value spread by region", labels={"region": "Region", "revenue": "Order revenue"})


def region_scorecard(cur: pd.DataFrame) -> pd.DataFrame:
    base = (cur.groupby("region")
               .agg(Revenue=("revenue", "sum"), Orders=("order_id", "count"),
                    AOV=("revenue", "mean"), CSAT=("customer_rating", "mean"),
                    Delivery=("delivery_days", "mean"))
               .reset_index().sort_values("Revenue", ascending=False))
    monthly = cur.pivot_table(index="month", columns="region", values="revenue", aggfunc="sum").fillna(0)
    base["Trend"] = base["region"].map(lambda r: monthly[r].tail(6).round(0).tolist())
    return base


# --------------------------------------------------------------------------- #
# Sidebar: filters (OLAP slice & dice)
# --------------------------------------------------------------------------- #
def sidebar_filters(df: pd.DataFrame):
    st.sidebar.title("🎛️ Filters")
    st.sidebar.caption("Slice and dice the data cube live.")

    min_d, max_d = df["order_date"].min().date(), df["order_date"].max().date()
    preset = st.sidebar.selectbox("Period", ["Last 12 months", "Last 24 months", "All time", "Custom range"])
    if preset == "All time":
        start, end = min_d, max_d
    elif preset == "Custom range":
        picked = st.sidebar.date_input("Order date range", value=(min_d, max_d),
                                       min_value=min_d, max_value=max_d)
        if not isinstance(picked, (tuple, list)) or len(picked) != 2:
            st.info("Select both a start date and an end date in the sidebar.")
            st.stop()
        start, end = picked
    else:
        months = 12 if preset == "Last 12 months" else 24
        end = max_d
        start = max(min_d, (pd.Timestamp(max_d) - pd.DateOffset(months=months)).date())

    regions = sorted(df["region"].unique())
    categories = sorted(df["product_category"].unique())
    payments = sorted(df["payment_method"].unique())

    sel_regions = st.sidebar.multiselect("Region", regions, default=regions)
    sel_categories = st.sidebar.multiselect("Product category", categories, default=categories)
    sel_payments = st.sidebar.multiselect("Payment method", payments, default=payments)
    rating_range = st.sidebar.slider("Customer rating", 1.0, 5.0, (1.0, 5.0), step=0.1)
    max_discount = int(round(df["discount"].max() * 100))
    discount_range = st.sidebar.slider("Discount (%)", 0, max_discount, (0, max_discount))

    with st.sidebar.expander("🎯 Business targets"):
        targets = {
            "rating": st.number_input("Customer rating target (min)", 1.0, 5.0, 4.0, 0.1),
            "delivery": st.number_input("Delivery days target (max)", 1.0, 30.0, 5.0, 0.5),
            "aov": st.number_input("Average order value target (min)", 0, 100000, 1000, 50),
        }
    return start, end, sel_regions, sel_categories, sel_payments, rating_range, discount_range, targets


def apply_filters(df, regions, categories, payments, rating_range, discount_range) -> pd.DataFrame:
    return df[
        df["region"].isin(regions)
        & df["product_category"].isin(categories)
        & df["payment_method"].isin(payments)
        & df["customer_rating"].between(*rating_range)
        & (df["discount"] * 100).round().between(*discount_range)
    ]


# --------------------------------------------------------------------------- #
# Main app
# --------------------------------------------------------------------------- #
def render_kpis(kpis: dict, prev: dict | None, targets: dict) -> None:
    p = prev or {}
    cols = st.columns(5)
    cols[0].metric("Total revenue", money(kpis["revenue"]),
                   pct_delta(kpis["revenue"], p.get("revenue")))
    cols[1].metric("Orders", f"{kpis['orders']:,.0f}",
                   pct_delta(kpis["orders"], p.get("orders")))
    cols[2].metric("Avg order value", money(kpis["aov"]),
                   pct_delta(kpis["aov"], p.get("aov")))
    cols[2].caption(f"🎯 Target ≥ {money(targets['aov'])} · "
                    f"{'✅ met' if kpis['aov'] >= targets['aov'] else '⚠️ below'}")
    cols[3].metric("Customer rating", f"{kpis['rating']:.2f} / 5",
                   abs_delta(kpis["rating"], p.get("rating")))
    cols[3].caption(f"🎯 Target ≥ {targets['rating']:.1f} · "
                    f"{'✅ met' if kpis['rating'] >= targets['rating'] else '⚠️ below'}")
    cols[4].metric("Avg delivery (days)", f"{kpis['delivery']:.1f}",
                   abs_delta(kpis["delivery"], p.get("delivery"), 1), delta_color="inverse")
    cols[4].caption(f"🎯 Target ≤ {targets['delivery']:.0f} · "
                    f"{'✅ met' if kpis['delivery'] <= targets['delivery'] else '⚠️ above'}")


def main() -> None:
    df = get_data()
    start, end, regions, categories, payments, rating_range, discount_range, targets = sidebar_filters(df)

    st.title("📊 E-Commerce Executive BI Dashboard")
    st.caption("Interactive upgrade of the Section 3 analysis: filter the data cube, "
               "track KPIs against targets and drill down to the raw orders.")

    base = apply_filters(df, regions, categories, payments, rating_range, discount_range)
    start_ts, end_ts = pd.Timestamp(start), pd.Timestamp(end)
    cur = base[base["order_date"].between(start_ts, end_ts + pd.Timedelta(days=1) - pd.Timedelta(seconds=1))]

    # Guard against empty filters: users never see a traceback
    if not (regions and categories and payments) or cur.empty:
        st.warning("No orders match the selected filters. Widen the period or select "
                   "at least one value in every filter.")
        st.stop()

    span = end_ts - start_ts
    prev_start, prev_end = start_ts - span - pd.Timedelta(days=1), start_ts - pd.Timedelta(days=1)
    prev = base[base["order_date"].between(prev_start, prev_end + pd.Timedelta(days=1) - pd.Timedelta(seconds=1))]

    kpis = compute_kpis(cur)
    prev_kpis = compute_kpis(prev)
    st.caption(f"Showing **{start:%d %b %Y} to {end:%d %b %Y}** · {len(cur):,} orders. "
               + ("Deltas compare with the previous period of the same length."
                  if prev_kpis else "No earlier data is available for period comparison."))
    render_kpis(kpis, prev_kpis, targets)

    st.subheader("💡 Automated insights")
    for level, message in build_insights(cur, kpis, targets):
        getattr(st, level)(message)

    tab_overview, tab_drill, tab_data = st.tabs(["📈 Overview", "🔎 Drill-down", "🗂️ Data & export"])

    with tab_overview:
        left, right = st.columns(2)
        with left:
            show_chart(chart_category(cur), key="cat")
        with right:
            grain = st.radio("Time grain", ["Month", "Quarter", "Year"], horizontal=True, index=2 if len(cur["month"].unique()) > 36 else 0)
            show_chart(chart_trend(cur, grain), key="trend")
        st.subheader("🏆 Regional scorecard")
        card = region_scorecard(cur)
        show_table(
            card, hide_index=True,
            column_config={
                "region": "Region",
                "Revenue": st.column_config.ProgressColumn(
                    "Revenue", format="%.0f", min_value=0, max_value=float(card["Revenue"].max())),
                "Orders": st.column_config.NumberColumn("Orders", format="%d"),
                "AOV": st.column_config.NumberColumn("Avg order", format="%.0f"),
                "CSAT": st.column_config.NumberColumn("Rating", format="⭐ %.2f"),
                "Delivery": st.column_config.NumberColumn("Delivery days", format="%.1f"),
                "Trend": st.column_config.LineChartColumn("Last 6 months"),
            },
        )

    with tab_drill:
        left, right = st.columns(2)
        with left:
            bubble, r2 = chart_bubble(cur)
            show_chart(bubble, key="bubble")
            if r2 is not None:
                st.caption(f"OLS trend R² = {r2:.2f}. A low R² means delivery time alone does not explain ratings.")
        with right:
            show_chart(chart_sunburst(cur), key="sun")
        left, right = st.columns(2)
        with left:
            show_chart(chart_payment(cur), key="pay")
        with right:
            show_chart(chart_box(cur), key="box")

    with tab_data:
        st.write(f"Filtered orders: **{len(cur):,}**")
        view = cur.drop(columns=["month", "quarter", "year"])
        show_table(view.head(500), hide_index=True)
        st.caption("The table shows the first 500 rows. The download contains all filtered rows.")
        st.download_button("⬇️ Download filtered data (CSV)",
                           view.to_csv(index=False).encode("utf-8"),
                           file_name="filtered_orders.csv", mime="text/csv")

    st.divider()
    st.caption(f"BIDM Section 5 · Assignment 3 · {AUTHOR}")


main()
