#!/usr/bin/env python3
"""Amazon sales performance analysis and 2025 forecast.

This script follows the accompanying project guidelines:
1. Load and explore the workbook.
2. Clean missing values, detect/treat outliers, encode categories, and engineer
   date features.
3. Produce descriptive statistics, trends, top-product/region comparisons,
   a region/category heatmap, seasonality analysis, and a 12-month forecast.
4. Export auditable CSV tables, PNG charts, and a markdown report.

The source workbook is never modified. Run from the project root:

    python src/sales_analysis.py

Optional arguments:

    python src/sales_analysis.py --input data/amazon_sales_dataset_2019_2024_corrected.xlsx \
        --output outputs
"""

from __future__ import annotations

import argparse
import json
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.stats import zscore
from statsmodels.tsa.holtwinters import ExponentialSmoothing

warnings.filterwarnings("ignore")
sns.set_theme(style="whitegrid", context="talk")


NUMERIC_COLUMNS = [
    "Quantity Sold",
    "Unit Price",
    "Discount (%)",
    "Total Sales",
    "Profit Margin",
]


def parse_args() -> argparse.Namespace:
    """Parse command-line options while keeping sensible project defaults."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default="data/amazon_sales_dataset_2019_2024_corrected.xlsx",
        help="Path to the source XLSX workbook.",
    )
    parser.add_argument(
        "--output",
        default="outputs",
        help="Directory for tables, figures, and the generated report.",
    )
    return parser.parse_args()


def ensure_output_dirs(output_dir: Path) -> tuple[Path, Path]:
    """Create the two output folders used by the analysis."""
    table_dir = output_dir / "tables"
    figure_dir = output_dir / "figures"
    table_dir.mkdir(parents=True, exist_ok=True)
    figure_dir.mkdir(parents=True, exist_ok=True)
    return table_dir, figure_dir


def load_source(path: Path) -> pd.DataFrame:
    """Load the single worksheet and validate the expected source columns."""
    df = pd.read_excel(path)
    expected = {
        "Order ID",
        "Order Date",
        "Customer ID",
        "Customer Name",
        "Region",
        "Product Category",
        "Product Name",
        "Quantity Sold",
        "Unit Price",
        "Discount (%)",
        "Salesperson",
        "Payment Method",
        "Order Status",
        "Total Sales",
        "Profit Margin",
    }
    missing = expected.difference(df.columns)
    if missing:
        raise ValueError(f"Missing expected columns: {sorted(missing)}")
    return df


def clean_and_transform(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clean values, detect outliers, and create analysis/model features."""
    clean = df.copy()
    original_rows = len(clean)

    # Convert the date column explicitly and drop only records with invalid dates.
    clean["Order Date"] = pd.to_datetime(clean["Order Date"], errors="coerce")
    invalid_dates = int(clean["Order Date"].isna().sum())
    clean = clean.dropna(subset=["Order Date"]).copy()

    # The source contains one missing product label; keep the transaction and
    # make its treatment explicit instead of dropping a valid sale.
    missing_product_names = int(clean["Product Name"].isna().sum())
    clean["Product Name"] = clean["Product Name"].fillna("Unknown Product")

    # Interpolate numeric gaps in date order where present, then use the column
    # median for any leading/trailing gaps. The supplied data has no numeric gaps.
    numeric_missing_before = int(clean[NUMERIC_COLUMNS].isna().sum().sum())
    clean = clean.sort_values("Order Date").reset_index(drop=True)
    for col in NUMERIC_COLUMNS:
        clean[col] = clean[col].interpolate(method="linear", limit_direction="both")
        clean[col] = clean[col].fillna(clean[col].median())
    numeric_missing_after = int(clean[NUMERIC_COLUMNS].isna().sum().sum())

    # Date-derived fields support annual, quarterly, monthly, and seasonal views.
    clean["Year"] = clean["Order Date"].dt.year
    clean["Quarter"] = "Q" + clean["Order Date"].dt.quarter.astype(str)
    clean["Month"] = clean["Order Date"].dt.month
    clean["Month Name"] = clean["Order Date"].dt.month_name()
    clean["Year-Month"] = clean["Order Date"].dt.to_period("M").astype(str)
    clean["Day of Week"] = clean["Order Date"].dt.day_name()

    # Flag statistical anomalies using a conventional absolute z-score > 3.
    # Keep raw columns unchanged and create capped analysis columns so that
    # legitimate extreme transactions do not dominate aggregate comparisons.
    outlier_counts: dict[str, int] = {}
    for col in NUMERIC_COLUMNS:
        z = zscore(clean[col].astype(float), nan_policy="omit")
        flag_col = f"{col} Outlier Flag"
        clean[flag_col] = np.abs(z) > 3
        outlier_counts[col] = int(clean[flag_col].sum())
        lower = clean[col].quantile(0.01)
        upper = clean[col].quantile(0.99)
        clean[f"{col} Analysis"] = clean[col].clip(lower, upper)

    # Compact numeric codes are useful for inspection, while one-hot columns
    # are exported separately for downstream modeling.
    clean["Region Code"], _ = pd.factorize(clean["Region"], sort=True)
    clean["Product Category Code"], _ = pd.factorize(
        clean["Product Category"], sort=True
    )

    duplicate_rows = int(clean.duplicated().sum())
    duplicate_order_ids = int(clean["Order ID"].duplicated().sum())
    metadata = {
        "original_rows": original_rows,
        "cleaned_rows": int(len(clean)),
        "invalid_dates_removed": invalid_dates,
        "missing_product_names_filled": missing_product_names,
        "numeric_missing_before": numeric_missing_before,
        "numeric_missing_after": numeric_missing_after,
        "duplicate_rows": duplicate_rows,
        "duplicate_order_ids": duplicate_order_ids,
        "outlier_counts_zscore_gt_3": outlier_counts,
        "date_min": clean["Order Date"].min().date().isoformat(),
        "date_max": clean["Order Date"].max().date().isoformat(),
    }
    return clean, metadata


def build_tables(clean: pd.DataFrame, table_dir: Path) -> dict[str, pd.DataFrame]:
    """Build all summary tables used in the report and charts."""
    analysis_sales = "Total Sales Analysis"
    analysis_profit = "Profit Margin Analysis"
    tables: dict[str, pd.DataFrame] = {}

    # Descriptive statistics for the core numeric measures.
    desc = clean[NUMERIC_COLUMNS].describe().T.reset_index().rename(
        columns={"index": "Metric"}
    )
    desc["missing"] = clean[NUMERIC_COLUMNS].isna().sum().values
    tables["descriptive_statistics"] = desc

    # Segment summaries use capped analysis values for robust comparisons.
    product = (
        clean.groupby("Product Name")
        .agg(
            Orders=("Order ID", "nunique"),
            Quantity_Sold=("Quantity Sold", "sum"),
            Total_Sales=(analysis_sales, "sum"),
            Profit=(analysis_profit, "sum"),
            Avg_Discount=("Discount (%)", "mean"),
        )
        .sort_values("Total_Sales", ascending=False)
        .reset_index()
    )
    product["Sales_Share"] = product["Total_Sales"] / product["Total_Sales"].sum()
    product["Avg_Order_Value"] = product["Total_Sales"] / product["Orders"]
    tables["product_summary"] = product

    for group_name, filename in [
        ("Region", "region_summary"),
        ("Product Category", "category_summary"),
        ("Order Status", "status_summary"),
    ]:
        summary = (
            clean.groupby(group_name)
            .agg(
                Orders=("Order ID", "nunique"),
                Quantity_Sold=("Quantity Sold", "sum"),
                Total_Sales=(analysis_sales, "sum"),
                Profit=(analysis_profit, "sum"),
                Avg_Discount=("Discount (%)", "mean"),
            )
            .sort_values("Total_Sales", ascending=False)
            .reset_index()
        )
        summary["Sales_Share"] = summary["Total_Sales"] / summary["Total_Sales"].sum()
        summary["Avg_Order_Value"] = summary["Total_Sales"] / summary["Orders"]
        tables[filename] = summary

    annual = (
        clean.groupby("Year")
        .agg(
            Orders=("Order ID", "nunique"),
            Quantity_Sold=("Quantity Sold", "sum"),
            Total_Sales=(analysis_sales, "sum"),
            Profit=(analysis_profit, "sum"),
        )
        .reset_index()
    )
    annual["YoY_Growth"] = annual["Total_Sales"].pct_change()
    tables["annual_summary"] = annual

    # Reindex monthly sales to a continuous monthly timeline before modeling.
    monthly = (
        clean.set_index("Order Date")
        .resample("MS")
        .agg(
            Orders=("Order ID", "nunique"),
            Quantity_Sold=("Quantity Sold", "sum"),
            Total_Sales=(analysis_sales, "sum"),
            Profit=(analysis_profit, "sum"),
        )
        .fillna(0)
    )
    monthly.index.name = "Month"
    monthly = monthly.reset_index()
    monthly["Year"] = monthly["Month"].dt.year
    monthly["Month_Number"] = monthly["Month"].dt.month
    monthly["Month_Name"] = monthly["Month"].dt.month_name()
    tables["monthly_summary"] = monthly

    seasonal = (
        monthly.groupby("Month_Number")
        .agg(
            Average_Monthly_Sales=("Total_Sales", "mean"),
            Total_Sales=("Total_Sales", "sum"),
            Average_Orders=("Orders", "mean"),
        )
        .reset_index()
    )
    seasonal["Month_Name"] = pd.to_datetime(
        seasonal["Month_Number"], format="%m"
    ).dt.month_name()
    tables["seasonality_summary"] = seasonal

    # Region/category cross-tab for the required heatmap.
    heatmap = (
        clean.pivot_table(
            index="Region",
            columns="Product Category",
            values=analysis_sales,
            aggfunc="sum",
            fill_value=0,
        )
        .sort_index()
    )
    tables["region_category_heatmap"] = heatmap.reset_index()

    for name, table in tables.items():
        table.to_csv(table_dir / f"{name}.csv", index=False)
    return tables


def forecast_monthly(monthly: pd.DataFrame, table_dir: Path) -> tuple[pd.DataFrame, dict]:
    """Fit Holt-Winters with annual seasonality and backtest on 2024."""
    series = monthly.set_index("Month")["Total_Sales"].asfreq("MS")
    if series.isna().any():
        series = series.interpolate(limit_direction="both")

    # Hold out the final 12 months to measure forecast quality before
    # refitting on all observed history.
    train = series.iloc[:-12]
    test = series.iloc[-12:]
    model = ExponentialSmoothing(
        train,
        trend="add",
        damped_trend=True,
        seasonal="add",
        seasonal_periods=12,
        initialization_method="estimated",
    ).fit(optimized=True, use_brute=True)
    backtest = model.forecast(12)
    errors = test - backtest
    mae = float(np.abs(errors).mean())
    rmse = float(np.sqrt((errors**2).mean()))
    mape = float((np.abs(errors) / test.replace(0, np.nan)).mean() * 100)

    final_model = ExponentialSmoothing(
        series,
        trend="add",
        damped_trend=True,
        seasonal="add",
        seasonal_periods=12,
        initialization_method="estimated",
    ).fit(optimized=True, use_brute=True)
    forecast_index = pd.date_range(
        series.index.max() + pd.offsets.MonthBegin(1), periods=12, freq="MS"
    )
    point_forecast = final_model.forecast(12).clip(lower=0)
    residual_std = float(np.std(final_model.resid, ddof=1))
    forecast = pd.DataFrame(
        {
            "Month": forecast_index,
            "Forecast_Sales": point_forecast.values,
            "Lower_95": np.maximum(point_forecast.values - 1.96 * residual_std, 0),
            "Upper_95": point_forecast.values + 1.96 * residual_std,
        }
    )
    forecast.to_csv(table_dir / "sales_forecast_2025.csv", index=False)
    metrics = {
        "model": "Holt-Winters additive trend + additive 12-month seasonality",
        "backtest_period": f"{test.index.min().date()} to {test.index.max().date()}",
        "MAE": mae,
        "RMSE": rmse,
        "MAPE_percent": mape,
        "residual_std": residual_std,
        "forecast_total_2025": float(forecast["Forecast_Sales"].sum()),
        "forecast_average_monthly_2025": float(forecast["Forecast_Sales"].mean()),
    }
    return forecast, metrics


def make_figures(
    clean: pd.DataFrame,
    tables: dict[str, pd.DataFrame],
    forecast: pd.DataFrame,
    figure_dir: Path,
) -> None:
    """Create the required line, bar, heatmap, seasonality, and box plots."""
    monthly = tables["monthly_summary"]
    plt.figure(figsize=(14, 6))
    plt.plot(monthly["Month"], monthly["Total_Sales"], marker="o", linewidth=2)
    plt.title("Monthly Sales Trend (2019–2024)")
    plt.xlabel("Order month")
    plt.ylabel("Sales (USD, capped for analysis)")
    plt.tight_layout()
    plt.savefig(figure_dir / "monthly_sales_trend.png", dpi=180)
    plt.close()

    top_products = tables["product_summary"].head(15).sort_values("Total_Sales")
    plt.figure(figsize=(12, 8))
    sns.barplot(
        data=top_products,
        x="Total_Sales",
        y="Product Name",
        color="#2b6cb0",
    )
    plt.title("Top 15 Products by Sales")
    plt.xlabel("Sales (USD, capped for analysis)")
    plt.ylabel("")
    plt.tight_layout()
    plt.savefig(figure_dir / "top_products.png", dpi=180)
    plt.close()

    heatmap = tables["region_category_heatmap"].set_index("Region")
    plt.figure(figsize=(12, 6))
    sns.heatmap(heatmap, annot=True, fmt=",.0f", cmap="YlGnBu", cbar_kws={"label": "Sales (USD)"})
    plt.title("Sales Heatmap: Region × Product Category")
    plt.xlabel("Product category")
    plt.ylabel("Region")
    plt.tight_layout()
    plt.savefig(figure_dir / "region_category_heatmap.png", dpi=180)
    plt.close()

    seasonal = tables["seasonality_summary"].sort_values("Month_Number")
    plt.figure(figsize=(12, 6))
    sns.barplot(data=seasonal, x="Month_Name", y="Average_Monthly_Sales", color="#38a169")
    plt.title("Average Monthly Seasonality (2019–2024)")
    plt.xlabel("")
    plt.ylabel("Average sales (USD)")
    plt.xticks(rotation=35, ha="right")
    plt.tight_layout()
    plt.savefig(figure_dir / "seasonality_by_month.png", dpi=180)
    plt.close()

    # Box plots show the outlier-screened variables and support the documented
    # z-score treatment decision.
    box_cols = ["Quantity Sold", "Unit Price", "Discount (%)", "Total Sales"]
    melted = clean[box_cols].melt(var_name="Metric", value_name="Value")
    plt.figure(figsize=(12, 7))
    sns.boxplot(data=melted, x="Metric", y="Value", color="#90cdf4")
    plt.title("Distribution and Outlier Screening")
    plt.xlabel("")
    plt.xticks(rotation=20)
    plt.tight_layout()
    plt.savefig(figure_dir / "outlier_boxplots.png", dpi=180)
    plt.close()

    # Historical series + 2025 forecast and approximate 95% residual band.
    plt.figure(figsize=(14, 7))
    plt.plot(monthly["Month"], monthly["Total_Sales"], label="Actual", linewidth=2)
    plt.plot(forecast["Month"], forecast["Forecast_Sales"], label="2025 forecast", linewidth=2)
    plt.fill_between(
        forecast["Month"],
        forecast["Lower_95"],
        forecast["Upper_95"],
        alpha=0.2,
        label="Approx. 95% band",
    )
    plt.axvline(monthly["Month"].max(), color="black", linestyle="--", alpha=0.7)
    plt.title("Monthly Sales Forecast for 2025")
    plt.xlabel("Month")
    plt.ylabel("Sales (USD, capped for analysis)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(figure_dir / "sales_forecast_2025.png", dpi=180)
    plt.close()


def write_encoded_data(clean: pd.DataFrame, table_dir: Path) -> None:
    """Export a modeling-ready dataset with one-hot categorical variables."""
    model_columns = [
        "Order Date",
        "Quantity Sold",
        "Unit Price",
        "Discount (%)",
        "Total Sales Analysis",
        "Profit Margin Analysis",
        "Year",
        "Month",
        "Region",
        "Product Category",
        "Order Status",
        "Payment Method",
    ]
    model_data = clean[model_columns].copy()
    model_data = pd.get_dummies(
        model_data,
        columns=["Region", "Product Category", "Order Status", "Payment Method"],
        dtype=int,
    )
    model_data.to_csv(table_dir / "encoded_model_data.csv", index=False)


def write_report(
    output_dir: Path,
    clean: pd.DataFrame,
    tables: dict[str, pd.DataFrame],
    metadata: dict,
    forecast_metrics: dict,
) -> Path:
    """Write a concise, source-grounded markdown report with key findings."""
    annual = tables["annual_summary"]
    region = tables["region_summary"]
    category = tables["category_summary"]
    product = tables["product_summary"]
    seasonal = tables["seasonality_summary"]
    status = tables["status_summary"]
    peak_year = annual.loc[annual["Total_Sales"].idxmax()]
    latest_year = annual.iloc[-1]
    strongest_month = seasonal.loc[seasonal["Average_Monthly_Sales"].idxmax()]
    weakest_month = seasonal.loc[seasonal["Average_Monthly_Sales"].idxmin()]
    top_region = region.iloc[0]
    low_region = region.iloc[-1]
    top_category = category.iloc[0]
    low_category = category.iloc[-1]
    top_product = product.iloc[0]
    low_product = product.iloc[-1]
    returned_share = float(status.loc[status["Order Status"] == "Returned", "Orders"].iloc[0] / len(clean))

    report = f"""# Amazon Sales Performance Analysis and Forecasting

## Scope and dataset

- Source: `amazon_sales_dataset_2019_2024_corrected.xlsx`
- Coverage: {metadata["date_min"]} to {metadata["date_max"]}
- Transactions: {metadata["cleaned_rows"]:,} after cleaning (source rows: {metadata["original_rows"]:,})
- Time granularity: transaction-level orders aggregated to continuous monthly series for trend and forecasting analysis.

## Data cleaning and transformation

1. Parsed `Order Date` as a datetime and removed {metadata["invalid_dates_removed"]} invalid date rows.
2. Filled {metadata["missing_product_names_filled"]} missing `Product Name` value(s) with `Unknown Product` so the transaction remained in the analysis.
3. Interpolated numeric gaps in date order and applied medians to any remaining edge gaps. Numeric missing values before/after: {metadata["numeric_missing_before"]} / {metadata["numeric_missing_after"]}.
4. Checked duplicates: {metadata["duplicate_rows"]} duplicate rows and {metadata["duplicate_order_ids"]} duplicate order IDs.
5. Engineered `Year`, `Quarter`, `Month`, `Month Name`, `Year-Month`, and `Day of Week`.
6. Screened `Quantity Sold`, `Unit Price`, `Discount (%)`, `Total Sales`, and `Profit Margin` with absolute z-scores greater than 3. Counts: {json.dumps(metadata["outlier_counts_zscore_gt_3"])}.
7. Preserved raw measures and created 1st–99th percentile capped `Analysis` columns for robust aggregate comparisons. A one-hot encoded modeling table is exported as `outputs/tables/encoded_model_data.csv`.

## Key findings

### Overall performance

- Total recorded sales were **${clean["Total Sales"].sum():,.2f}**, with **${clean["Profit Margin"].sum():,.2f}** in the supplied profit-margin field.
- The strongest calendar year was **{int(peak_year["Year"])}**, with **${peak_year["Total_Sales"]:,.2f}** in capped analysis sales.
- The latest year, **{int(latest_year["Year"])}**, recorded **${latest_year["Total_Sales"]:,.2f}**, a **{latest_year["YoY_Growth"]:.1%}** year-over-year change.
- Seasonality is visible: **{strongest_month["Month_Name"]}** has the highest average monthly sales (**${strongest_month["Average_Monthly_Sales"]:,.2f}**), while **{weakest_month["Month_Name"]}** is lowest (**${weakest_month["Average_Monthly_Sales"]:,.2f}**).

### Regions and categories

- Top region: **{top_region["Region"]}** with **${top_region["Total_Sales"]:,.2f}** ({top_region["Sales_Share"]:.1%} of that summary's sales).
- Lowest region: **{low_region["Region"]}** with **${low_region["Total_Sales"]:,.2f}**.
- Top category: **{top_category["Product Category"]}** with **${top_category["Total_Sales"]:,.2f}**.
- Lowest category: **{low_category["Product Category"]}** with **${low_category["Total_Sales"]:,.2f}**.
- The heatmap in `outputs/figures/region_category_heatmap.png` shows where region/category combinations concentrate sales and where localized opportunities may exist.

### Products and order status

- Highest-sales product: **{top_product["Product Name"]}** ({int(top_product["Orders"]):,} orders; **${top_product["Total_Sales"]:,.2f}**).
- Lowest-sales product: **{low_product["Product Name"]}** ({int(low_product["Orders"]):,} order(s); **${low_product["Total_Sales"]:,.2f}**). Product-level totals are sparse because the source contains {clean["Product Name"].nunique():,} distinct product labels.
- `Returned` is the largest order-status group at **{returned_share:.1%}** of transactions; status totals are in `outputs/tables/status_summary.csv`.

## Forecast

The script fits a Holt–Winters model with additive trend, damped trend, and 12-month additive seasonality. A final model is fit to all observed monthly data and forecasts January–December 2025. A 12-month holdout backtest is reported before refitting:

- Backtest period: {forecast_metrics["backtest_period"]}
- MAE: **${forecast_metrics["MAE"]:,.2f}**
- RMSE: **${forecast_metrics["RMSE"]:,.2f}**
- MAPE: **{forecast_metrics["MAPE_percent"]:.2f}%**
- Forecast 2025 total: **${forecast_metrics["forecast_total_2025"]:,.2f}**
- Forecast 2025 monthly average: **${forecast_metrics["forecast_average_monthly_2025"]:,.2f}**

The forecast table is `outputs/tables/sales_forecast_2025.csv`; the chart is `outputs/figures/sales_forecast_2025.png`. The interval is an approximate residual-based 95% band, not a full state-space prediction interval.

## Deliverables and reproducibility

- `src/sales_analysis.py`: commented end-to-end analysis script.
- `outputs/tables/`: cleaned summaries, seasonality tables, forecast, and encoded model data.
- `outputs/figures/`: line, bar, heatmap, seasonality, box-plot, and forecast visuals.
- `README.md`: project setup and run instructions.
"""
    report_path = output_dir / "analysis_report.md"
    report_path.write_text(report, encoding="utf-8")
    return report_path


def main() -> int:
    args = parse_args()
    input_path = Path(args.input)
    output_dir = Path(args.output)
    table_dir, figure_dir = ensure_output_dirs(output_dir)

    source = load_source(input_path)
    clean, metadata = clean_and_transform(source)
    tables = build_tables(clean, table_dir)
    write_encoded_data(clean, table_dir)
    forecast, forecast_metrics = forecast_monthly(tables["monthly_summary"], table_dir)
    make_figures(clean, tables, forecast, figure_dir)

    clean.to_csv(table_dir / "cleaned_sales_data.csv", index=False)
    (output_dir / "run_metadata.json").write_text(
        json.dumps(
            {"cleaning": metadata, "forecast": forecast_metrics},
            indent=2,
            default=str,
        ),
        encoding="utf-8",
    )
    report_path = write_report(
        output_dir, clean, tables, metadata, forecast_metrics
    )
    print(
        json.dumps(
            {
                "ok": True,
                "rows": len(clean),
                "date_range": [metadata["date_min"], metadata["date_max"]],
                "report": str(report_path),
                "forecast_total_2025": forecast_metrics["forecast_total_2025"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
