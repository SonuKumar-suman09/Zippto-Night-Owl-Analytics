# Zippto Night Owl — Late-Night Delivery Intelligence

**Live Dashboard:** [zippto-night-owl-analytics-dashboard.streamlit.app](https://zippto-night-owl-analytics-dashboard.streamlit.app/)

Evaluating whether midnight-to-4 AM quick-commerce delivery (`00:00–04:00 IST`) is unit-economics viable, and whether waiving delivery fees creates sustainable customer value.

---

## Why We Built This

Quick-commerce platforms often assume that extending store hours past midnight unlocks easy incremental volume. In practice, late-night operations carry steep fixed store overhead and higher rider payouts, while basket sizes tend to shrink.

Using 16 weeks of operational data (`340,249` raw order records, `42,000` customers across Bengaluru, Mumbai, Gurugram, and Hyderabad, `28` dark stores, and `240` riders), this project audits the raw data, reconciles every rupee of revenue and cost, evaluates the post-launch free-delivery A/B test, and surfaces the findings in an interactive Streamlit dashboard.

---

## Key Findings at a Glance

- **Night delivery is currently margin-negative:** Across `29,343` post-launch night orders, Zippto loses **₹24.36 per order** (`-₹714,893.05` total contribution margin), compared to **+₹94.88 per order** during daytime hours (`144,383` orders, `+₹13,699,481.55` total).
- **Hyderabad and Gurugram drive most of the loss:** Every city is negative at night once fixed store-night costs (`₹2,300` per night-enabled store per night, including zero-order store-nights) are included—led by **Hyderabad (`-₹54.67`/order)** and **Gurugram (`-₹53.49`/order)**, while **Bengaluru (`-₹4.69`/order)** is close to breakeven.
- **Free delivery lifts volume temporarily, but destroys margin:** Across all `42,000` assigned users, free delivery increased night orders per user by **+14.85%** (`0.7467` vs. `0.6501`, `p = 1.66e-10`). However, the weekly lift decayed steadily from **+36.57% in Week 9** down to **-0.03% in Week 16**, while cutting night contribution margin per assigned user by **-33.13%** (`-₹12.73`/user, `p = 7.31e-54`).
- **Strong organic loyalty among night shoppers:** Despite lower AOV (`₹475.08` night vs. `₹575.30` day) and higher refund rates (`2.72%` vs. `1.81%`), **85.72%** of post-launch night customers placed two or more night orders, and on-time delivery is noticeably better at night (`80.31%` vs. `66.58%`).

---

## Dashboard Preview

![Zippto Night Owl — Executive Intelligence Home](docs/screenshots/executive_home.jpg)

---

## Architecture & Workflow

```mermaid
flowchart LR
    A["Raw Data (v1.1 ZIP)<br/>orders, customers, stores, riders, costs"] --> B["Cleaning & Normalization<br/>dedup, city map, UTC→IST, -R refunds"]
    B --> C["Feature Engineering<br/>00–04 IST Night flag, post-launch, SLA"]
    C --> D["SQL & Python Cross-Check<br/>12 business questions & audit CSVs"]
    C --> E["Unit Economics & Experiment<br/>zero-order store-nights, N=42k A/B test"]
    D --> F["Streamlit Dashboard (8 Pages)<br/>Plotly visuals & Read-Only SQL Assistant"]
    E --> F
```

---

## Project Layout

```
zippto-night-owl/
├── data/
│   ├── raw/                  # Original v1.1 archive & extracted CSVs (preserved unmodified)
│   ├── processed/            # Cleaned delivered, refunded, cancelled, and unified order tables
│   └── exports/              # cleaning_audit.csv & business_answers.csv
├── notebooks/                # Executed 01–05 analytical notebooks with saved outputs
├── src/                      # Modular Python pipeline (cleaning, features, UE, experiment, forecast)
├── sql/                      # Schema, cleaning logic, 12 business questions, and experiment readout
├── dashboard/                # Dark-mode Streamlit + Plotly app (app.py + 8 pages)
└── tests/                    # Automated pytest suite
```

---

## Running Locally

```bash
pip install -r requirements.txt
pytest -q
streamlit run dashboard/app.py
```

On first launch, if `data/raw/extracted/` or `data/processed/clean_delivered_orders.csv` is missing (such as on a fresh Streamlit Community Cloud container), `dashboard/app.py` automatically downloads the v1.1 dataset and runs the cleaning pipeline.

## Deploying on Streamlit Community Cloud

1. Sign in at [share.streamlit.io](https://share.streamlit.io).
2. Select `SonuKumar-suman09/Zippto-Night-Owl-Analytics`, branch `main`, and entry point `dashboard/app.py`.
3. Optionally add `OPENAI_API_KEY` under **Settings → Secrets** to enable live LLM SQL translation on the AI Assistant page (a deterministic read-only SQL fallback is built in).
