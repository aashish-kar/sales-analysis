# Amazon Sales Performance Analysis and Forecasting

## Scope and dataset

- Source: `amazon_sales_dataset_2019_2024_corrected.xlsx`
- Coverage: 2019-01-01 to 2024-12-31
- Transactions: 5,000 after cleaning (source rows: 5,000)
- Time granularity: transaction-level orders aggregated to continuous monthly series for trend and forecasting analysis.

## Data cleaning and transformation

1. Parsed `Order Date` as a datetime and removed 0 invalid date rows.
2. Filled 1 missing `Product Name` value(s) with `Unknown Product` so the transaction remained in the analysis.
3. Interpolated numeric gaps in date order and applied medians to any remaining edge gaps. Numeric missing values before/after: 0 / 0.
4. Checked duplicates: 0 duplicate rows and 0 duplicate order IDs.
5. Engineered `Year`, `Quarter`, `Month`, `Month Name`, `Year-Month`, and `Day of Week`.
6. Screened `Quantity Sold`, `Unit Price`, `Discount (%)`, `Total Sales`, and `Profit Margin` with absolute z-scores greater than 3. Counts: {"Quantity Sold": 0, "Unit Price": 0, "Discount (%)": 0, "Total Sales": 31, "Profit Margin": 31}.
7. Preserved raw measures and created 1st–99th percentile capped `Analysis` columns for robust aggregate comparisons. A one-hot encoded modeling table is exported as `outputs/tables/encoded_model_data.csv`.

## Key findings

### Overall performance

- Total recorded sales were **$5,935,726.92**, with **$2,065,362.60** in the supplied profit-margin field.
- The strongest calendar year was **2022**, with **$1,091,454.07** in capped analysis sales.
- The latest year, **2024**, recorded **$925,921.10**, a **-3.1%** year-over-year change.
- Seasonality is visible: **May** has the highest average monthly sales (**$90,305.03**), while **February** is lowest (**$74,626.55**).

### Regions and categories

- Top region: **South America** with **$1,318,899.59** (22.3% of that summary's sales).
- Lowest region: **North America** with **$1,071,111.69**.
- Top category: **Sports** with **$892,463.51**.
- Lowest category: **Beauty** with **$791,692.11**.
- The heatmap in `outputs/figures/region_category_heatmap.png` shows where region/category combinations concentrate sales and where localized opportunities may exist.

### Products and order status

- Highest-sales product: **Present** (14 orders; **$24,650.30**).
- Lowest-sales product: **Partner** (1 order(s); **$44.91**). Product-level totals are sparse because the source contains 965 distinct product labels.
- `Returned` is the largest order-status group at **26.5%** of transactions; status totals are in `outputs/tables/status_summary.csv`.

## Forecast

The script fits a Holt–Winters model with additive trend, damped trend, and 12-month additive seasonality. A final model is fit to all observed monthly data and forecasts January–December 2025. A 12-month holdout backtest is reported before refitting:

- Backtest period: 2024-01-01 to 2024-12-01
- MAE: **$10,452.09**
- RMSE: **$14,449.35**
- MAPE: **15.29%**
- Forecast 2025 total: **$971,426.28**
- Forecast 2025 monthly average: **$80,952.19**

The forecast table is `outputs/tables/sales_forecast_2025.csv`; the chart is `outputs/figures/sales_forecast_2025.png`. The interval is an approximate residual-based 95% band, not a full state-space prediction interval.

## Deliverables and reproducibility

- `src/sales_analysis.py`: commented end-to-end analysis script.
- `outputs/tables/`: cleaned summaries, seasonality tables, forecast, and encoded model data.
- `outputs/figures/`: line, bar, heatmap, seasonality, box-plot, and forecast visuals.
- `README.md`: project setup and run instructions.
