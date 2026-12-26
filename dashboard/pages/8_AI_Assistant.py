"""8. AI Data Assistant — Read-Only SQL-Validated Analytics Assistant."""

import json
import os
import re
import sqlite3
import sys
import urllib.request
from pathlib import Path
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.components import inject_theme, load_analytics_bundle, render_top_header

FORBIDDEN_SQL = re.compile(
    r"\b(DROP|DELETE|INSERT|UPDATE|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|PRAGMA)\b",
    re.IGNORECASE,
)
APPROVED_TABLES = {"clean_delivered_orders", "stores", "cost_rider_by_hour", "experiment_assignment"}


def validate_readonly_sql(sql: str) -> tuple[bool, str]:
    """Ensure SQL is a single read-only SELECT/WITH statement referencing approved tables."""
    cleaned = sql.strip().strip("`").replace("```sql", "").replace("```", "").strip().rstrip(";")
    if not cleaned.upper().startswith(("SELECT", "WITH")):
        return False, "Only read-only SELECT / WITH queries are permitted."
    if FORBIDDEN_SQL.search(cleaned):
        return False, "Destructive or DDL SQL keywords are blocked."
    if ";" in cleaned:
        return False, "Multiple SQL statements are not permitted."
    if not any(tbl in cleaned for tbl in APPROVED_TABLES):
        return False, "Query must reference an approved analytical table."
    return True, cleaned


@st.cache_resource
def get_readonly_sqlite_conn() -> sqlite3.Connection:
    bundle = load_analytics_bundle()
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    bundle["df"].to_sql("clean_delivered_orders", conn, index=False)
    bundle["stores"].to_sql("stores", conn, index=False)
    bundle["experiment"].to_sql("experiment_assignment", conn, index=False)
    from src.data_loader import load_raw_tables
    load_raw_tables()["cost_rider_by_hour"].to_sql("cost_rider_by_hour", conn, index=False)
    return conn


FALLBACK_QUERIES: dict[str, dict[str, str]] = {
    "worst_city": {
        "title": "Which city has the worst night contribution margin?",
        "definition": "Post-launch Night Owl (00:00–04:00 IST) contribution margin per order, including ₹2,300/night fixed store cost across all night-enabled stores (including zero-order store-nights).",
        "sql": """
        WITH launch_dates AS (
            SELECT DISTINCT order_date FROM clean_delivered_orders WHERE since_launch = 1
        ),
        city_store_cost AS (
            SELECT s.city, COUNT(*) * 2300.0 AS store_cost
            FROM stores s CROSS JOIN launch_dates d WHERE s.night_enabled = 1 GROUP BY s.city
        ),
        city_night AS (
            SELECT city, COUNT(*) AS orders, SUM(net_revenue) AS net_rev,
                   SUM(rider_cost) AS rider_cost, SUM(packaging_cost) AS pkg_cost
            FROM clean_delivered_orders WHERE since_launch = 1 AND is_night = 1 GROUP BY city
        )
        SELECT cn.city, cn.orders,
               ROUND((cn.net_rev - cn.rider_cost - cn.pkg_cost - csc.store_cost) / cn.orders, 2) AS cm_per_night_order
        FROM city_night cn
        JOIN city_store_cost csc ON cn.city = csc.city
        ORDER BY cm_per_night_order ASC;
        """,
    },
    "repeat_rate": {
        "title": "What is the night repeat rate?",
        "definition": "Percentage of post-launch night customers (00:00–04:00 IST) who placed 2 or more delivered night orders.",
        "sql": """
        WITH c AS (
            SELECT customer_id, COUNT(*) AS n
            FROM clean_delivered_orders
            WHERE since_launch = 1 AND is_night = 1
            GROUP BY customer_id
        )
        SELECT COUNT(*) AS night_customers,
               SUM(CASE WHEN n >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
               ROUND(100.0 * AVG(CASE WHEN n >= 2 THEN 1.0 ELSE 0.0 END), 2) AS night_repeat_rate_pct
        FROM c;
        """,
    },
    "experiment": {
        "title": "Does free delivery increase night order frequency?",
        "definition": "Post-launch night orders per assigned user across the full N=42,000 randomized population (including users with zero orders).",
        "sql": """
        WITH u AS (
            SELECT e.customer_id, e.experiment_group, COUNT(o.order_id) AS night_orders
            FROM experiment_assignment e
            LEFT JOIN clean_delivered_orders o
              ON e.customer_id = o.customer_id AND o.since_launch = 1 AND o.is_night = 1
            GROUP BY e.customer_id, e.experiment_group
        )
        SELECT experiment_group, COUNT(*) AS assigned_users,
               ROUND(AVG(night_orders), 4) AS night_orders_per_user
        FROM u GROUP BY experiment_group;
        """,
    },
    "hourly_cost": {
        "title": "Which hour has the highest operating cost?",
        "definition": "Total post-launch variable fulfillment cost (rider payout + ₹7/order packaging) by IST order hour.",
        "sql": """
        SELECT order_hour, COUNT(*) AS orders,
               ROUND(SUM(rider_cost + packaging_cost), 2) AS total_variable_cost_inr
        FROM clean_delivered_orders
        WHERE since_launch = 1
        GROUP BY order_hour
        ORDER BY total_variable_cost_inr DESC
        LIMIT 5;
        """,
    },
}


def generate_sql_with_openai(question: str, api_key: str) -> str | None:
    """Translate a natural-language question into a read-only SQLite query via OpenAI."""
    schema_hint = (
        "Tables: clean_delivered_orders(order_id, customer_id, city, order_date, order_hour, "
        "is_night, since_launch, gmv, refund_gmv, discount, delivery_fee, net_revenue, rider_cost, "
        "packaging_cost, on_time), stores(store_id, city, night_enabled), "
        "experiment_assignment(customer_id, experiment_group)."
    )
    payload = json.dumps({
        "model": "gpt-4o-mini",
        "temperature": 0,
        "messages": [
            {"role": "system", "content": f"Return ONLY a single SQLite SELECT query. {schema_hint}"},
            {"role": "user", "content": question},
        ],
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=payload,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"]
    except Exception:
        return None


inject_theme()
bundle = load_analytics_bundle()
render_top_header("8. AI Data Assistant", bundle["df"])

api_key = os.getenv("OPENAI_API_KEY", "").strip()
mode_label = "OpenAI API (SQL-Validated)" if api_key else "Deterministic Read-Only SQL Engine"
st.caption(f"Engine: {mode_label} | Every answer is computed directly from verified analytical tables.")

st.markdown("**Quick Questions**")
q_cols = st.columns(4)
presets = [
    ("Worst Night City", "Which city has the worst night contribution margin?"),
    ("Free Delivery Lift", "Does free delivery increase night order frequency?"),
    ("Night Repeat Rate", "What is the night repeat rate?"),
    ("Peak Cost Hour", "Which hour has the highest operating cost?"),
]
for col, (btn_label, q_text) in zip(q_cols, presets):
    if col.button(btn_label, width="stretch"):
        st.session_state["ai_prompt"] = q_text

prompt = st.text_input(
    "Ask a question about Zippto Night Owl:",
    value=st.session_state.get("ai_prompt", ""),
    placeholder="e.g. Which city has the worst night contribution margin?",
)

if prompt:
    q_low = prompt.lower()
    if "worst" in q_low or "city" in q_low or "margin" in q_low:
        key = "worst_city"
    elif "repeat" in q_low:
        key = "repeat_rate"
    elif "free delivery" in q_low or "experiment" in q_low or "frequency" in q_low:
        key = "experiment"
    else:
        key = "hourly_cost"

    spec = FALLBACK_QUERIES[key]
    raw_sql = generate_sql_with_openai(prompt, api_key) if api_key else None
    if not raw_sql:
        raw_sql = spec["sql"]

    ok, clean_sql = validate_readonly_sql(raw_sql)
    if ok:
        conn = get_readonly_sqlite_conn()
        res_df = pd.read_sql_query(clean_sql, conn)
        st.subheader(spec["title"])
        st.caption(f"**Definition:** {spec['definition']}")
        st.dataframe(res_df, width="stretch")
    else:
        st.error(clean_sql)
