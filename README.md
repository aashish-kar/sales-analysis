# Amazon Sales Performance Analysis and Forecasting

This project implements the attached internship guidelines against the
2019–2024 Amazon sales workbook.

## Contents

- `data/amazon_sales_dataset_2019_2024_corrected.xlsx` — source workbook copy.
- `src/sales_analysis.py` — commented, reproducible end-to-end analysis script.
- `outputs/analysis_report.md` — generated findings and forecast summary.
- `outputs/tables/` — cleaned data, descriptive statistics, product/region/
  category/status summaries, monthly and seasonal aggregates, forecast, and
  one-hot encoded modeling data.
- `outputs/figures/` — required trend, top-product, heatmap, seasonality,
  outlier, and forecast charts.

## Run

From the project root:

```bash
python3 -m pip install -r requirements.txt
python3 src/sales_analysis.py
```

To use a different workbook or output directory:

```bash
python3 src/sales_analysis.py \
  --input data/amazon_sales_dataset_2019_2024_corrected.xlsx \
  --output outputs
```

## Analysis choices

- Missing product labels are retained as `Unknown Product`.
- Numeric gaps are interpolated in date order, with median fallback for edge
  gaps.
- Absolute z-scores greater than 3 are flagged. Raw values are preserved, while
  1st–99th percentile capped `Analysis` columns are used for robust aggregate
  comparisons.
- Monthly sales are modeled with Holt–Winters additive trend, damped trend, and
  12-month additive seasonality. A 12-month holdout backtest is reported before
  fitting the final model and forecasting 2025.

The folder is structured to be committed directly to GitHub. The script is
self-contained and does not modify the source workbook.
