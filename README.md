# 📊 E-Commerce Executive BI Dashboard

> BIDM – Section 5 · Assignment 3 · Interactive Plotly + Streamlit dashboard, deployed from GitHub.

**🔗 Live app:** https://bidm-ecommerce-dashboard-zshqk7hz8pvzb27tokbz3v.streamlit.app/
![Dashboard overview](docs/screenshot-1.png)
![Charts](docs/screenshot-2.png)
![Drill-down](docs/screenshot-3.png)
![Payment mix and order spread](docs/screenshot-4.png)

This project upgrades my **Section 3** analysis (static Matplotlib charts on the same e-commerce dataset) into a live
business-intelligence dashboard. Instead of editing code and re-sending screenshots, a manager can now filter the data
cube by period, region, category, payment method, rating and discount, and see the KPIs, charts and insights update instantly.

## ✨ Features

| Assignment requirement | How it is implemented |
|---|---|
| Clean business dataset, relative path, `@st.cache_data` | `data/ecommerce_sales_analytics_5000.csv`, loaded with `Path(__file__).parent` and cached |
| ≥ 3 sidebar filters with empty-state handling | Period, region, category, payment method, rating range, discount range. Empty selections show a warning and `st.stop()` (no traceback) |
| 3–5 KPI cards with deltas or targets | Revenue, orders, average order value, customer rating, delivery days. Deltas vs the previous period of equal length, plus editable business targets |
| ≥ 3 interactive Plotly visuals | Ranked bar coloured by rating, dual-axis trend, bubble scatter with OLS trend, sunburst drill-down, donut, box plot |
| Automated insight callout | Insight engine that writes alerts and highlights from the filtered data |
| Filtered CSV download | `st.download_button` in the **Data & export** tab |
| Professional repository | Conventional Commits, `requirements.txt`, `.gitignore`, custom theme in `.streamlit/config.toml`, this README |

### OLAP operations inside the dashboard

- **Slice / Dice:** the sidebar filters (one value or several values per dimension).
- **Roll-up:** time-grain switch (Month → Quarter → Year).
- **Drill-down:** sunburst (region → category → payment method) and the raw-orders table.
- **Pivot:** regional scorecard with inline progress bars and 6-month sparklines.

## 🗂️ Dataset

E-Commerce Sales Dataset (Kaggle): https://www.kaggle.com/datasets/abbas829/ecommerce-sales-dataset

5,000 orders, 12 columns: order date, customer, product category (Beauty, Clothing, Electronics, Home), region (North,
South, East, West), quantity, unit price, discount, payment method (Card, COD, Wallet), delivery days, customer rating and revenue.

## 💡 Business recommendations (from the analysis)

1. **Concentrate marketing and stock on Electronics and the West region.** Electronics brings about 35.8% of the
   5.11 M total revenue, and West is the strongest region (26.3%). Use bundle offers to lift Beauty, the weakest category (15.0%).
2. **Fix customer satisfaction before scaling.** The average rating is only 2.97 / 5 and half of the orders are rated below 3.
   Delivery days and order value are almost uncorrelated with the rating (correlations of about -0.02 and 0.01), so run
   customer surveys and quality checks to find the real cause.
3. **Review the discount policy.** Discounts reach 35%. Test smaller, targeted discounts and watch the average order value
   (1,022 overall) in the dashboard before and after the change.

## ⚠️ Data notes

- The data looks synthetic (one order per day, evenly spread ratings) and has **no cost or profit column**, so the dashboard analyses revenue, not profit.
- Order dates run into the future (up to September 2035), so the "last 12 months" preset refers to the last year **in the data**, not today's date.

## 🚀 Run locally

```bash
python -m venv .venv
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

## ☁️ Deploy (Streamlit Community Cloud)

1. Push this repository to GitHub.
2. Go to https://share.streamlit.io and sign in with GitHub.
3. **Create app** → choose this repo, branch `main`, main file `app.py` → **Deploy**.
4. Every future `git push` updates the live app automatically.

## 📁 Project structure

```
.
├── app.py                  # Interactive BI dashboard
├── requirements.txt        # Cloud dependencies
├── .gitignore              # Blocks .venv/, __pycache__/ and secrets
├── .streamlit/config.toml  # Executive dark theme
├── data/                   # Clean dataset (relative path)
├── docs/                   # Screenshots
└── README.md
```

## 👤 Author

Youssef Hossni Abdelmlek Mohamed Abdelrady · Seat 27421 · BIDM – Section 5
