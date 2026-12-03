# Executive BI Dashboard — Superstore

An executive-style interactive Business Intelligence dashboard built with **Python, Streamlit, Pandas and Plotly**.
live URL: https://executive-bi-dashboard-bkwedx5dw7srmbjgqf4xcj.streamlit.app/
## Features

- Clean and cached CSV loading (`@st.cache_data`).
- Four sidebar filters: order-date range, region, category and customer segment.
- Five KPI cards: sales, profit, orders, customers and profit margin.
- Interactive Plotly visuals: monthly sales/profit trend, category sales mix, regional comparison, discount-vs-profit relationship and product drilldown.
- Automated insight callouts for category, region, low-profit product group and loss-making transaction rows.
- Download the currently filtered data as CSV.
- Empty-state handling for missing files, invalid schema and zero matching records.
- Dark custom Streamlit theme.


The app intentionally does not fabricate a business dataset. If the file is absent, it displays setup instructions instead of presenting synthetic data as real.

## Run locally

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```


> GitHub Pages does not run Streamlit Python apps. Use Streamlit Community Cloud for this dashboard. GitHub Pages is suitable only for a static HTML export.

## Project structure

```text
executive_bi_dashboard/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── .streamlit/
│   └── config.toml
└── data/
    └── .gitkeep
```

## Notes on KPI definitions

- **Sales / Profit:** sum of transaction-level Sales / Profit after filters.
- **Orders:** distinct Order ID count.
- **Customers:** distinct Customer ID count.
- **Profit Margin:** total Profit divided by total Sales.
- **Sales delta:** compares selected sales with the immediately preceding period of equal calendar-day length, using the same categorical filters. It is omitted when no prior-period baseline exists.

## Data source

The dashboard uses the public Kaggle Sample Superstore dataset. Dataset download is performed by the project owner so the original source file and its provenance remain intact.
