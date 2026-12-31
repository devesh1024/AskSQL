"""Sales dashboard. It is a page inside app.py, so do not run this file directly.

Needs data/superstore.csv with these columns: Order ID, Order Date, Region,
Category, Sub-Category, Sales, Profit. See the README, section "Data".
"""
import os

import pandas as pd
import streamlit as st

CSV_PATH = "data/superstore.csv"
COL = {"date": "Order Date", "sales": "Sales", "profit": "Profit", "region": "Region",
       "category": "Category", "subcategory": "Sub-Category", "order_id": "Order ID"}


@st.cache_data
def load_raw(file_mtime: float) -> pd.DataFrame:
    # file_mtime is only a cache key: when you replace the CSV, the cache refreshes.
    return pd.read_csv(CSV_PATH, encoding="latin-1")


def render() -> None:
    st.title("Sales dashboard")
    st.caption("Built on the Superstore sales dataset in data/superstore.csv.")

    if not os.path.exists(CSV_PATH):
        st.error(f"{CSV_PATH} not found. Download the dataset as described in the README, section Data.")
        return

    raw = load_raw(os.path.getmtime(CSV_PATH))
    missing = [c for c in COL.values() if c not in raw.columns]
    if missing:
        st.error(
            "data/superstore.csv is missing columns the dashboard needs: "
            + ", ".join(missing)
            + ". Download the Superstore version that includes Profit (see the README, section Data)."
        )
        st.write("Columns found in your file:")
        st.code(", ".join(raw.columns))
        return

    df = raw.copy()
    df[COL["date"]] = pd.to_datetime(df[COL["date"]], errors="coerce")
    df = df.dropna(subset=[COL["date"]]).drop_duplicates()

    with st.sidebar:
        st.header("Filters")
        all_regions = sorted(df[COL["region"]].unique())
        all_categories = sorted(df[COL["category"]].unique())
        regions = st.multiselect("Region", all_regions, default=all_regions)
        categories = st.multiselect("Category", all_categories, default=all_categories)
        lo, hi = df[COL["date"]].min().date(), df[COL["date"]].max().date()
        dates = st.date_input("Order date range", (lo, hi), min_value=lo, max_value=hi)

    if not isinstance(dates, tuple) or len(dates) != 2:
        st.info("Pick both a start and an end date in the sidebar.")
        return
    start, end = dates

    mask = (df[COL["region"]].isin(regions) & df[COL["category"]].isin(categories)
            & (df[COL["date"]].dt.date >= start) & (df[COL["date"]].dt.date <= end))
    f = df[mask]

    if f.empty:
        st.warning("No rows match these filters.")
        return

    sales, profit = f[COL["sales"]].sum(), f[COL["profit"]].sum()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Sales", f"${sales:,.0f}")
    c2.metric("Profit", f"${profit:,.0f}")
    c3.metric("Profit margin", f"{100 * profit / sales:.1f}%")
    c4.metric("Orders", f"{f[COL['order_id']].nunique():,}")

    st.subheader("Monthly sales")
    monthly = f.set_index(COL["date"])[COL["sales"]].resample("MS").sum()
    st.line_chart(monthly)

    left, right = st.columns(2)
    with left:
        st.subheader("Profit by region")
        st.bar_chart(f.groupby(COL["region"])[COL["profit"]].sum())
    with right:
        st.subheader("Profit by category")
        st.bar_chart(f.groupby(COL["category"])[COL["profit"]].sum())

    st.subheader("Sub-categories losing the most money")
    losses = f.groupby(COL["subcategory"])[COL["profit"]].sum().sort_values().head(10).round(0)
    st.dataframe(losses.rename("Total profit").to_frame())