# Amazon Sales Performance Analysis and Forecasting

A reproducible Python data analytics project that analyzes Amazon sales transactions from 2019 through 2024, identifies sales patterns and performance differences, and forecasts monthly sales for 2025.

## Project objective

This project was completed as part of a data analytics internship task. The objective is to analyze sales performance and uncover:

- Overall sales and profit patterns
- High- and low-performing products
- Regional and product-category performance
- Order-status and customer behavior patterns
- Monthly and quarterly trends
- Seasonal and cyclic sales patterns
- Potential declining or underperforming segments
- Future sales trends using time-series forecasting

The project includes data loading, data cleaning, feature engineering, exploratory data analysis, visualization, categorical encoding, and sales forecasting.

## Dataset

The source dataset is an Excel workbook containing transaction-level Amazon sales records.

### Dataset summary

- Records: 5,000 transactions
- Date range: January 1, 2019 to December 31, 2024
- File format: Excel workbook (`.xlsx`)
- Time granularity: Individual order transactions
- Worksheet: `amazon_sales_dataset_2019_2024_`

### Main columns

| Column | Description |
|---|---|
| `Order ID` | Unique order identifier |
| `Order Date` | Date on which the order was placed |
| `Customer ID` | Unique customer identifier |
| `Customer Name` | Customer name |
| `Region` | Customer sales region |
| `Product Category` | Product category |
| `Product Name` | Product name |
| `Quantity Sold` | Number of units sold |
| `Unit Price` | Price per unit |
| `Discount (%)` | Discount applied to the order |
| `Salesperson` | Assigned salesperson |
| `Payment Method` | Payment method used |
| `Order Status` | Order status |
| `Total Sales` | Total sales amount |
| `Profit Margin` | Supplied profit-margin value |

## Project structure

```text
amazon_sales_analysis_project/
│
├── data/
│   └── amazon_sales_dataset_2019_2024_corrected.xlsx
│
├── docs/
│   └── project_guidelines.md
│
├── outputs/
│   ├── analysis_report.md
│   ├── run_metadata.json
│   │
│   ├── figures/
│   │   ├── monthly_sales_trend.png
│   │   ├── top_products.png
│   │   ├── region_category_heatmap.png
│   │   ├── seasonality_by_month.png
│   │   ├── outlier_boxplots.png
│   │   └── sales_forecast_2025.png
│   │
│   └── tables/
│       ├── annual_summary.csv
│       ├── category_summary.csv
│       ├── cleaned_sales_data.csv
│       ├── descriptive_statistics.csv
│       ├── encoded_model_data.csv
│       ├── monthly_summary.csv
│       ├── product_summary.csv
│       ├── region_category_heatmap.csv
│       ├── region_summary.csv
│       ├── sales_forecast_2025.csv
│       ├── seasonality_summary.csv
│       └── status_summary.csv
│
├── src/
│   └── sales_analysis.py
│
├── .gitignore
├── README.md
└── requirements.txt
```

## Technologies used

- Python
- Pandas
- NumPy
- SciPy
- Statsmodels
- Matplotlib
- Seaborn
- OpenPyXL
- Git and GitHub

## Installation

Make sure Python is installed on your computer.

### Windows PowerShell

```powershell
python -m pip install -r requirements.txt
```

### macOS/Linux

```bash
python3 -m pip install -r requirements.txt
```

The required packages are listed in `requirements.txt`:

```text
pandas
openpyxl
numpy
scipy
statsmodels
matplotlib
seaborn
```

## Run the analysis

### Windows PowerShell

From the project root, run:

```powershell
python src/sales_analysis.py
```

### macOS/Linux

```bash
python3 src/sales_analysis.py
```

The script reads the Excel file from the `data` folder and writes all generated outputs to the `outputs` folder.

You can also specify a custom input file and output directory:

```powershell
python src/sales_analysis.py `
  --input data/amazon_sales_dataset_2019_2024_corrected.xlsx `
  --output outputs
```

For macOS/Linux:

```bash
python3 src/sales_analysis.py \
  --input data/amazon_sales_dataset_2019_2024_corrected.xlsx \
  --output outputs
```

A successful run prints a result similar to:

```text
{
  "ok": true,
  "rows": 5000,
  "date_range": [
    "2019-01-01",
    "2024-12-31"
  ],
  "report": "outputs/analysis_report.md",
  "forecast_total_2025": 971426.28
}
```

The exact forecast value may vary slightly across Python, Statsmodels, or operating-system versions because the forecasting model uses numerical optimization.

## Data cleaning

The analysis script applies the following cleaning steps:

1. Loads the Excel workbook using Pandas.
2. Converts `Order Date` to a datetime format.
3. Removes rows with invalid dates.
4. Fills missing product names with `Unknown Product`.
5. Checks for missing numeric values.
6. Interpolates numeric gaps in date order when necessary.
7. Uses median values as a fallback for remaining leading or trailing gaps.
8. Checks for duplicate rows.
9. Checks for duplicate order IDs.
10. Preserves the original sales and profit values.
11. Creates capped analysis columns for robust aggregate comparisons.

### Data-quality results

- Invalid dates removed: 0
- Missing product names filled: 1
- Numeric missing values after cleaning: 0
- Duplicate rows: 0
- Duplicate order IDs: 0

## Feature engineering

The following derived fields are created from `Order Date`:

- `Year`
- `Quarter`
- `Month`
- `Month Name`
- `Year-Month`
- `Day of Week`

Additional categorical codes are created for:

- Region
- Product category

A one-hot encoded modeling dataset is exported as:

```text
outputs/tables/encoded_model_data.csv
```

## Outlier detection and treatment

Outliers are detected using an absolute z-score greater than 3 for:

- `Quantity Sold`
- `Unit Price`
- `Discount (%)`
- `Total Sales`
- `Profit Margin`

The analysis identified:

- 0 quantity outliers
- 0 unit-price outliers
- 0 discount outliers
- 31 total-sales outliers
- 31 profit-margin outliers

Raw values are preserved in the cleaned dataset. For robust comparisons, the script creates analysis columns capped at the 1st and 99th percentiles.

This allows the analysis to identify unusual transactions without deleting potentially valid sales records.

## Exploratory data analysis

The project includes the following analysis outputs.

### Monthly sales trend

The monthly trend chart shows changes in sales from 2019 through 2024.

![Monthly sales trend](outputs/figures/monthly_sales_trend.png)

### Top-performing products

The top-products chart displays the 15 products with the highest aggregate sales.

![Top products](outputs/figures/top_products.png)

### Regional and category performance

The heatmap compares total sales across regions and product categories.

![Region and category heatmap](outputs/figures/region_category_heatmap.png)

### Seasonality analysis

The seasonality chart compares average sales by calendar month across the six-year period.

![Monthly seasonality](outputs/figures/seasonality_by_month.png)

### Outlier screening

The box plots show the distribution of the main numeric sales variables and support the outlier-detection process.

![Outlier box plots](outputs/figures/outlier_boxplots.png)

## Key findings

The analysis produced the following main findings:

- The dataset contains 5,000 transactions covering 2019 through 2024.
- Total recorded sales are approximately $5.94 million.
- 2022 was the strongest calendar year by sales.
- 2024 sales declined by approximately 3.1% compared with 2023.
- South America was the highest-performing region.
- North America was the lowest-performing region by aggregate sales.
- Sports was the highest-performing product category.
- Beauty was the lowest-performing product category.
- May had the highest average monthly sales.
- February had the lowest average monthly sales.
- Returned orders represented the largest order-status group.
- The product-level results are relatively sparse because the dataset contains many distinct product labels with only a small number of transactions per product.

The detailed findings are available in:

```text
outputs/analysis_report.md
```

## Forecasting methodology

Monthly sales are forecast using a Holt-Winters exponential smoothing model with:

- Additive trend
- Damped trend
- Additive seasonality
- 12-month seasonal period

The forecasting workflow is:

1. Aggregate cleaned transaction data into a continuous monthly sales series.
2. Hold out the final 12 months for backtesting.
3. Train the Holt-Winters model on the earlier observations.
4. Evaluate the backtest using MAE, RMSE, and MAPE.
5. Refit the model using all available monthly data.
6. Forecast January through December 2025.
7. Export the forecast table and visualization.

### Forecast results

- Forecast period: January–December 2025
- Forecast total: approximately $971K
- Forecast monthly average: approximately $81K
- Backtest MAE: approximately $10K
- Backtest RMSE: approximately $14K
- Backtest MAPE: approximately 15%

The forecast table is available at:

```text
outputs/tables/sales_forecast_2025.csv
```

The forecast visualization is available at:

```text
outputs/figures/sales_forecast_2025.png
```

The forecast interval is an approximate residual-based 95% band. It should be interpreted as an analytical estimate rather than a guaranteed prediction interval.

## Output files

### Reports

```text
outputs/analysis_report.md
```

Contains:

- Dataset scope
- Cleaning methodology
- Data-quality results
- Key findings
- Regional and category insights
- Product-level insights
- Forecasting methodology
- Forecast results

### Tables

The `outputs/tables` folder contains:

- Cleaned transaction data
- One-hot encoded modeling data
- Descriptive statistics
- Annual sales summaries
- Monthly sales summaries
- Product summaries
- Region summaries
- Category summaries
- Order-status summaries
- Region/category heatmap data
- Seasonality summaries
- 2025 forecast data

### Figures

The `outputs/figures` folder contains:

- Monthly sales trend
- Top-products bar chart
- Region/category heatmap
- Monthly seasonality chart
- Outlier box plots
- 2025 forecast chart

## Reproducibility

The analysis is reproducible because:

- The source dataset is included in the `data` folder.
- The complete analysis workflow is contained in `src/sales_analysis.py`.
- Package dependencies are listed in `requirements.txt`.
- The script uses relative paths from the project root.
- Generated tables, charts, and reports are saved automatically.
- The source workbook is not modified by the analysis script.

## Git workflow

The project was organized using Git with separate commits for:

1. Project setup and source dataset
2. Documentation and project guidelines
3. Analysis and forecasting script
4. Cleaned data and summary tables
5. Exploratory visualizations and forecast report

To check the commit history:

```bash
git log --oneline -5
```

To check the repository status:

```bash
git status
```

A clean repository should show:

```text
nothing to commit, working tree clean
```

## Limitations

- The dataset contains many distinct product labels with relatively few transactions per product, so product-level rankings should be interpreted carefully.
- The supplied `Profit Margin` field is treated as provided and is not independently recalculated.
- Outlier treatment uses percentile capping for analysis summaries while preserving the raw values.
- The Holt-Winters forecast is based only on historical monthly sales in this dataset.
- The forecast does not include external drivers such as advertising spend, inventory, holidays, competitor activity, macroeconomic conditions, or pricing changes.
- Forecast results may vary slightly across Python and Statsmodels versions.

## Future improvements

Possible extensions include:

- Testing additional forecasting models such as SARIMA, Prophet, or machine-learning models
- Creating a customer-retention and repeat-purchase analysis
- Adding salesperson performance analysis
- Investigating returned and cancelled orders separately
- Adding interactive dashboards with Plotly or Power BI
- Incorporating marketing expenditure and inventory data
- Performing product-level forecasting for products with sufficient history
- Adding automated model comparison and cross-validation
- Deploying the analysis as a dashboard or web application

## License

This project is intended for educational and internship-submission purposes.

## Author

Amazon Sales Performance Analysis and Forecasting project completed for a data analytics internship task.
