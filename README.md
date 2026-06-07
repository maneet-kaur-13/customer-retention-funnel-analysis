# Customer Retention & Funnel Analysis

SQL-based cohort retention analysis on 50K+ synthetic e-commerce orders — identifying funnel drop-offs, churn concentration, and high-risk customer segments, with an interactive Streamlit dashboard for retention KPI tracking and intervention recommendations.

## Tech Stack
- **Python** — data generation, SQL execution, Excel export
- **SQL (SQLite)** — cohort analysis, funnel queries, segmentation
- **Streamlit + Plotly** — interactive dashboard
- **Excel** — summary tables for offline analysis

## Project Structure
```
├── synthetic_data_gen.py   # Generates realistic e-commerce order data
├── analysis.sql            # All SQL queries (funnel, cohort, segmentation)
├── analysis.py             # Runs SQL queries, prints findings, exports Excel
├── dashboard.py            # Streamlit dashboard
├── orders.db               # SQLite database (generated)
├── orders.csv              # Raw data export
└── retention_analysis.xlsx # Summary tables (generated)
```

## Key Findings
- **65.9%** of customers churned after just their first order
- **82.4%** churned within the first 2 orders
- Beauty and Grocery categories showed highest churn rates (68.2%, 66.4%)
- High-value segment (₹1000+) had 66.7% churn — highest revenue opportunity
- Retained customers (3+ orders) generated **35% more revenue** despite being fewer

## Intervention Recommendations
1. Post-order-1 nurture email sequence (highest leverage point)
2. Category-specific reorder nudges for Grocery segment
3. Second-order discount for customers inactive 15+ days
4. Projected retention uplift: **10–15%** based on segmentation analysis

## How to Run

```bash
# Install dependencies
pip install pandas numpy streamlit plotly openpyxl

# Generate data
python synthetic_data_gen.py

# Run analysis & export Excel
python analysis.py

# Launch dashboard
streamlit run dashboard.py
```
