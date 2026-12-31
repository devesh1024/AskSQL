"""Sales analysis: clean the data, compute KPIs, answer business questions, save charts.

Run from the project root after placing the CSV at data/superstore.csv:
    python analysis/eda.py
Charts are saved to analysis/figures/.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

CSV_PATH = Path("data/superstore.csv")
FIG_DIR = Path("analysis/figures")

# Change these if your CSV uses different column names.
COL = {"date": "Order Date", "sales": "Sales", "profit": "Profit", "region": "Region",
       "category": "Category", "subcategory": "Sub-Category", "discount": "Discount",
       "order_id": "Order ID"}

REQUIRED = [COL["date"], COL["sales"], COL["profit"], COL["region"], COL["category"],
            COL["subcategory"], COL["discount"], COL["order_id"]]


def load(path: Path = CSV_PATH) -> pd.DataFrame:
    df = pd.read_csv(path, encoding="latin-1")
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise SystemExit(
            f"{path} is missing columns: {', '.join(missing)}. "
            "Download the Superstore version that includes Profit and Discount "
            "(see the README, section Data)."
        )
    rows_before = len(df)
    df[COL["date"]] = pd.to_datetime(df[COL["date"]], errors="coerce")
    df = df.dropna(subset=[COL["date"], COL["sales"], COL["profit"]]).drop_duplicates()
    print(f"Rows: {rows_before:,} raw -> {len(df):,} after cleaning")
    return df

def kpis(df: pd.DataFrame) -> dict:
    sales, profit = df[COL["sales"]].sum(), df[COL["profit"]].sum()
    return {
        "total_sales": round(float(sales), 2),
        "total_profit": round(float(profit), 2),
        "profit_margin_pct": round(float(100 * profit / sales), 2),
        "orders": df[COL["order_id"]].nunique(),
        "date_range": f"{df[COL['date']].min():%Y-%m-%d} to {df[COL['date']].max():%Y-%m-%d}",
    }


def question_margin_by_region_category(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby([COL["region"], COL["category"]])[[COL["sales"], COL["profit"]]].sum()
    g["margin_pct"] = 100 * g[COL["profit"]] / g[COL["sales"]]
    return g.sort_values("margin_pct")


def question_discount_vs_profit(df: pd.DataFrame) -> pd.Series:
    bins = [-0.01, 0, 0.1, 0.2, 0.3, 0.5, 1.0]
    labels = ["0%", "1-10%", "11-20%", "21-30%", "31-50%", "51%+"]
    band = pd.cut(df[COL["discount"]], bins=bins, labels=labels)
    return df.groupby(band, observed=True)[COL["profit"]].mean().round(2)


def question_worst_subcategories(df: pd.DataFrame, top: int = 10) -> pd.Series:
    return df.groupby(COL["subcategory"])[COL["profit"]].sum().sort_values().head(top).round(2)


def save_charts(df: pd.DataFrame) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    monthly = df.set_index(COL["date"])[COL["sales"]].resample("MS").sum()
    ax = monthly.plot(figsize=(10, 4), title="Monthly sales")
    ax.set_ylabel("Sales")
    plt.tight_layout(); plt.savefig(FIG_DIR / "monthly_sales.png", dpi=120); plt.close()

    disc = question_discount_vs_profit(df)
    ax = disc.plot.bar(figsize=(8, 4), title="Average profit per order line by discount band")
    ax.set_ylabel("Average profit")
    plt.tight_layout(); plt.savefig(FIG_DIR / "discount_vs_profit.png", dpi=120); plt.close()

    worst = question_worst_subcategories(df)
    ax = worst.plot.barh(figsize=(8, 5), title="10 sub-categories with the largest total loss")
    plt.tight_layout(); plt.savefig(FIG_DIR / "worst_subcategories.png", dpi=120); plt.close()
    print(f"Charts saved to {FIG_DIR}/")


def main() -> None:
    df = load()
    print("\nKPIs:", kpis(df))
    print("\nMargin by region and category (lowest first):")
    print(question_margin_by_region_category(df).head(8).round(2))
    print("\nAverage profit by discount band:")
    print(question_discount_vs_profit(df))
    print("\nWorst sub-categories by total profit:")
    print(question_worst_subcategories(df))
    save_charts(df)


if __name__ == "__main__":
    main()