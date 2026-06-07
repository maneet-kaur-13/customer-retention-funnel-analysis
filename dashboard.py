"""
dashboard.py
Interactive Streamlit dashboard for Customer Retention & Funnel Analysis.
Run with: streamlit run dashboard.py
"""

import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Customer Retention & Funnel Analysis",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Customer Retention & Funnel Analysis")
st.caption("SQL-based cohort analysis on synthetic e-commerce data | Python · SQL · Streamlit")

# ── Load data ─────────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    conn = sqlite3.connect("orders.db")

    funnel = pd.read_sql("""
        SELECT order_number,
            COUNT(DISTINCT customer_id) AS customers,
            ROUND(COUNT(DISTINCT customer_id)*100.0/
                (SELECT COUNT(DISTINCT customer_id) FROM orders),1) AS pct_of_total
        FROM orders GROUP BY order_number ORDER BY order_number LIMIT 8
    """, conn)

    churn_conc = pd.read_sql("""
        SELECT max_order AS churned_after_order, COUNT(*) AS customers,
            ROUND(COUNT(*)*100.0/(SELECT COUNT(DISTINCT customer_id) FROM orders),1) AS pct
        FROM (SELECT customer_id, MAX(order_number) AS max_order FROM orders GROUP BY customer_id)
        GROUP BY max_order ORDER BY max_order LIMIT 8
    """, conn)

    cat_churn = pd.read_sql("""
        SELECT category,
            COUNT(DISTINCT customer_id) AS total_customers,
            ROUND(SUM(CASE WHEN max_order=1 THEN 1 ELSE 0 END)*100.0/COUNT(DISTINCT customer_id),1) AS churn_rate_pct,
            ROUND(AVG(avg_value),0) AS avg_order_value
        FROM (SELECT customer_id, category, MAX(order_number) AS max_order, AVG(order_value) AS avg_value
              FROM orders GROUP BY customer_id, category)
        GROUP BY category ORDER BY churn_rate_pct DESC
    """, conn)

    cohort = pd.read_sql("""
        WITH first_orders AS (
            SELECT customer_id, MIN(order_date) AS first_date,
                STRFTIME('%Y-%m', MIN(order_date)) AS cohort_month
            FROM orders GROUP BY customer_id
        ),
        tagged AS (
            SELECT o.customer_id, f.cohort_month,
                CAST((JULIANDAY(o.order_date)-JULIANDAY(f.first_date))/30 AS INTEGER) AS month_num
            FROM orders o JOIN first_orders f ON o.customer_id=f.customer_id
        )
        SELECT cohort_month, month_num, COUNT(DISTINCT customer_id) AS active
        FROM tagged WHERE month_num BETWEEN 0 AND 5
        GROUP BY cohort_month, month_num ORDER BY cohort_month, month_num
    """, conn)

    val_seg = pd.read_sql("""
        SELECT CASE WHEN first_value<300 THEN 'Low (<₹300)'
                    WHEN first_value<1000 THEN 'Mid (₹300-1000)'
                    ELSE 'High (₹1000+)' END AS segment,
            COUNT(*) AS customers,
            ROUND(SUM(CASE WHEN max_order=1 THEN 1 ELSE 0 END)*100.0/COUNT(*),1) AS churn_rate_pct,
            ROUND(AVG(max_order),2) AS avg_orders
        FROM (SELECT customer_id, MAX(order_number) AS max_order, MIN(order_value) AS first_value
              FROM orders GROUP BY customer_id)
        GROUP BY segment ORDER BY churn_rate_pct DESC
    """, conn)

    conn.close()
    return funnel, churn_conc, cat_churn, cohort, val_seg

funnel, churn_conc, cat_churn, cohort, val_seg = load_data()

# ── KPI Row ───────────────────────────────────────────────────────────────────
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Customers", "12,000")
k2.metric("Total Orders", "22,121+")
k3.metric("Churn After Order 1", f"{churn_conc[churn_conc['churned_after_order']==1]['pct'].values[0]}%")
k4.metric("Churn Within 2 Orders", f"{round(churn_conc[churn_conc['churned_after_order']<=2]['pct'].sum(),1)}%")

st.divider()

# ── Row 1: Funnel + Churn Concentration ──────────────────────────────────────
col1, col2 = st.columns(2)

with col1:
    st.subheader("Purchase Funnel — Drop-off by Stage")
    fig = go.Figure(go.Funnel(
        y=[f"Order {n}" for n in funnel["order_number"]],
        x=funnel["customers"],
        textinfo="value+percent initial",
        marker_color=["#2563eb","#3b82f6","#60a5fa","#93c5fd","#bfdbfe","#dbeafe","#eff6ff","#f8fafc"]
    ))
    fig.update_layout(margin=dict(t=20, b=20), height=350)
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("Churn Concentration by Order Number")
    fig2 = px.bar(
        churn_conc, x="churned_after_order", y="pct",
        labels={"churned_after_order": "Churned After Order #", "pct": "% of Total Customers"},
        color="pct", color_continuous_scale="Blues_r",
        text="pct"
    )
    fig2.update_traces(texttemplate="%{text}%", textposition="outside")
    fig2.update_layout(coloraxis_showscale=False, height=350, margin=dict(t=20, b=20))
    st.plotly_chart(fig2, use_container_width=True)

# ── Row 2: Category + Value Segment ──────────────────────────────────────────
col3, col4 = st.columns(2)

with col3:
    st.subheader("Churn Rate by Product Category")
    fig3 = px.bar(
        cat_churn.sort_values("churn_rate_pct"),
        x="churn_rate_pct", y="category", orientation="h",
        labels={"churn_rate_pct": "Churn Rate (%)", "category": ""},
        color="churn_rate_pct", color_continuous_scale="Reds",
        text="churn_rate_pct"
    )
    fig3.update_traces(texttemplate="%{text}%", textposition="outside")
    fig3.update_layout(coloraxis_showscale=False, height=300, margin=dict(t=20, b=20))
    st.plotly_chart(fig3, use_container_width=True)

with col4:
    st.subheader("Churn Rate by Order Value Segment")
    fig4 = px.bar(
        val_seg, x="segment", y="churn_rate_pct",
        labels={"segment": "Value Segment", "churn_rate_pct": "Churn Rate (%)"},
        color="churn_rate_pct", color_continuous_scale="Oranges",
        text="churn_rate_pct"
    )
    fig4.update_traces(texttemplate="%{text}%", textposition="outside")
    fig4.update_layout(coloraxis_showscale=False, height=300, margin=dict(t=20, b=20))
    st.plotly_chart(fig4, use_container_width=True)

# ── Row 3: Cohort Heatmap ─────────────────────────────────────────────────────
st.subheader("Cohort Retention Heatmap (Month 0–5)")

cohort_pivot = cohort.pivot(index="cohort_month", columns="month_num", values="active").fillna(0)
# Normalize to % of month-0 cohort size
cohort_pct = cohort_pivot.div(cohort_pivot[0], axis=0).round(3) * 100

fig5 = px.imshow(
    cohort_pct,
    labels=dict(x="Months Since First Order", y="Cohort Month", color="Retention %"),
    color_continuous_scale="Blues",
    text_auto=".1f",
    aspect="auto"
)
fig5.update_layout(height=420, margin=dict(t=20, b=20))
st.plotly_chart(fig5, use_container_width=True)

# ── Intervention Recommendations ──────────────────────────────────────────────
st.divider()
st.subheader("💡 Intervention Recommendations")

r1, r2, r3 = st.columns(3)
r1.info("**Post-Order-1 Nurture Sequence**\nTargeted email/push within 48hrs of first order to drive second purchase — highest impact given 65.9% churn at this stage.")
r2.info("**Category-Specific Reorder Nudges**\nGrocery has highest volume of churners (2,801). Automated reorder reminders at 10-day intervals projected to improve retention by 10–12%.")
r3.info("**Second-Order Discount for At-Risk Users**\nCustomers inactive 15+ days post-order-1 offered a 10% discount coupon — estimated 3–5% incremental reorder uplift.")
