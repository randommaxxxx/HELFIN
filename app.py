import streamlit as st
import pandas as pd
from datetime import date, datetime
from services.db import init_db, add_transaction, get_transactions, delete_transaction, set_budget, get_budget
from services.analytics import (
    monthly_summary, category_summary, financial_health_score,
    detect_anomalies, recurring_expenses, forecast_next_month, savings_opportunities
)
from services.ai_advisor import generate_advice
from services.importers import parse_sms, parse_csv, parse_receipt

st.set_page_config(page_title="HELFIN", page_icon="💰", layout="wide")

init_db()

st.markdown("""
<style>
.main-title {font-size: 2.6rem; font-weight: 800; margin-bottom: 0;}
.subtitle {color:#6b7280; margin-bottom:1.5rem;}
.metric-card {padding:18px; border-radius:16px; background:#f7f8fa; border:1px solid #e5e7eb;}
.small {color:#6b7280;font-size:.9rem}
</style>
""", unsafe_allow_html=True)
st.markdown("""
<div class="helfin-brand">
    <div class="helfin-coin">
        <span>H</span>
    </div>
    <div class="helfin-name">
        <div>HELFIN</div>
        <small>Your Money. Smarter.</small>
    </div>
</div>
""", unsafe_allow_html=True)
st.markdown('<div class="subtitle">AI-powered personal expense tracker, financial health advisor and spending forecaster.</div>', unsafe_allow_html=True)

with st.sidebar:
    st.header("⚙️ Settings")
    current_budget = get_budget()
    budget = st.number_input("Monthly budget (₹)", min_value=0.0, value=float(current_budget or 40000), step=500.0)
    if st.button("Save budget", width="stretch"):
        set_budget(budget)
        st.success("Budget saved.")
    st.divider()
    st.caption("Your data is stored locally in SQLite. No bank login is required.")

tabs = st.tabs(["📊 Dashboard", "➕ Add Expense", "🧾 Receipt AI", "📱 SMS AI", "📥 Import CSV", "🤖 AI Advisor", "📈 Forecast", "🔎 Transactions"])

df = get_transactions()

with tabs[0]:
    if df.empty:
        st.info("No transactions yet. Add an expense, scan a receipt, paste an SMS, or import a CSV.")
    else:
        this_month = date.today().strftime("%Y-%m")
        mdf = df[df["date"].str[:7] == this_month]
        spent = float(mdf["amount"].sum())
        budget_val = float(get_budget() or 0)
        remaining = budget_val - spent if budget_val else 0
        score, score_reasons = financial_health_score(df, budget_val)
        recurring = recurring_expenses(df)
        anomalies = detect_anomalies(df)

        c1,c2,c3,c4 = st.columns(4)
        c1.metric("This month", f"₹{spent:,.0f}")
        c2.metric("Budget", f"₹{budget_val:,.0f}" if budget_val else "Not set")
        c3.metric("Remaining", f"₹{remaining:,.0f}" if budget_val else "—")
        c4.metric("Health score", f"{score}/100")

        st.subheader("Spending by category")
        cats = category_summary(mdf)
        if not cats.empty:
            st.bar_chart(cats.set_index("category")["amount"])

        left, right = st.columns(2)
        with left:
            st.subheader("Recent transactions")
            st.dataframe(mdf.sort_values("date", ascending=False).head(10), width="stretch", hide_index=True)
        with right:
            st.subheader("Recurring expenses")
            if recurring:
                st.dataframe(pd.DataFrame(recurring), width="stretch", hide_index=True)
            else:
                st.caption("Recurring expenses will appear after enough history is available.")

        if anomalies:
            st.warning(f"⚠️ {len(anomalies)} unusual transaction(s) detected.")
            st.dataframe(pd.DataFrame(anomalies), width="stretch", hide_index=True)

        st.subheader("Monthly trend")
        trend = monthly_summary(df)
        if not trend.empty:
            st.line_chart(trend.set_index("month")["amount"])

with tabs[1]:
    st.subheader("Add an expense")
    with st.form("expense_form"):
        c1,c2 = st.columns(2)
        with c1:
            d = st.date_input("Date", value=date.today())
            merchant = st.text_input("Merchant", placeholder="Amazon, Uber, local shop...")
            amount = st.number_input("Amount (₹)", min_value=0.01, value=100.0, step=10.0)
        with c2:
            category = st.selectbox("Category", [
                "Food","Groceries","Shopping","Transport","Bills","Entertainment",
                "Health","Education","Investment","Travel","Rent","Other"
            ])
            payment = st.selectbox("Payment method", ["Cash","UPI","Debit Card","Credit Card","Bank Transfer","Other"])
            note = st.text_input("Note")
        submitted = st.form_submit_button("Save expense", width="stretch")
        if submitted:
            add_transaction(str(d), merchant or "Unknown", amount, category, payment, note, "manual")
            st.success("Expense added.")
            st.rerun()

with tabs[2]:
    st.subheader("🧾 AI Receipt Scanner")
    st.caption("Upload a receipt image. The app extracts text and attempts to identify merchant, amount, date and category.")
    image = st.file_uploader("Receipt image", type=["png","jpg","jpeg","webp"])
    if image:
        st.image(image, caption="Receipt", width=420)
        if st.button("Scan receipt", type="primary"):
            with st.spinner("Reading receipt..."):
                result = parse_receipt(image.getvalue(), image.name)
            st.session_state["receipt_result"] = result
    result = st.session_state.get("receipt_result")
    if result:
        st.write("### Extracted transaction")
        st.code(result.get("raw_text","")[:3000])
        with st.form("receipt_review"):
            c1,c2 = st.columns(2)
            with c1:
                rmerchant = st.text_input("Merchant", result.get("merchant",""))
                ramount = st.number_input("Amount (₹)", min_value=0.0, value=float(result.get("amount") or 0))
                rdate = st.date_input("Date", value=pd.to_datetime(result.get("date") or date.today()).date())
            with c2:
                cats = ["Food","Groceries","Shopping","Transport","Bills","Entertainment","Health","Education","Investment","Travel","Rent","Other"]
                default_cat = result.get("category","Other")
                rcat = st.selectbox("Category", cats, index=cats.index(default_cat) if default_cat in cats else len(cats)-1)
                rpay = st.selectbox("Payment method", ["Cash","UPI","Debit Card","Credit Card","Bank Transfer","Other"])
                rnote = st.text_input("Note", "Imported from receipt")
            if st.form_submit_button("Save scanned expense", type="primary"):
                add_transaction(str(rdate), rmerchant or "Unknown", ramount, rcat, rpay, rnote, "receipt")
                st.success("Receipt transaction saved.")
                st.session_state.pop("receipt_result", None)
                st.rerun()

with tabs[3]:
    st.subheader("📱 SMS Transaction Analyzer")
    sms = st.text_area("Paste bank/UPI SMS", height=150, placeholder="INR 1,250 debited from A/C XX1234 at AMAZON on 10-AUG-26.")
    if st.button("Analyze SMS", type="primary"):
        st.session_state["sms_result"] = parse_sms(sms)
    sr = st.session_state.get("sms_result")
    if sr:
        st.json(sr)
        with st.form("sms_review"):
            d = st.date_input("Date", value=pd.to_datetime(sr.get("date") or date.today()).date())
            merchant = st.text_input("Merchant", sr.get("merchant","Unknown"))
            amount = st.number_input("Amount (₹)", min_value=0.0, value=float(sr.get("amount") or 0))
            cats = ["Food","Groceries","Shopping","Transport","Bills","Entertainment","Health","Education","Investment","Travel","Rent","Other"]
            cat = st.selectbox("Category", cats, index=cats.index(sr.get("category","Other")) if sr.get("category","Other") in cats else len(cats)-1)
            if st.form_submit_button("Save SMS transaction", type="primary"):
                add_transaction(str(d), merchant, amount, cat, "Bank/UPI", "Imported from SMS", "sms")
                st.success("SMS transaction saved.")
                st.session_state.pop("sms_result", None)
                st.rerun()

with tabs[4]:
    st.subheader("📥 Import bank statement CSV")
    st.caption("Accepted columns are flexible. The importer recognizes common names such as date, amount, merchant/description and category.")
    csv_file = st.file_uploader("CSV file", type=["csv"], key="csv")
    if csv_file:
        try:
            imported = parse_csv(csv_file)
            st.dataframe(imported.head(20), width="stretch", hide_index=True)
            if st.button(f"Import {len(imported)} transactions", type="primary"):
                count = 0
                for _, row in imported.iterrows():
                    add_transaction(str(row["date"]), str(row["merchant"]), float(row["amount"]),
                                    str(row["category"]), str(row.get("payment_method","Other")),
                                    str(row.get("note","CSV import")), "csv")
                    count += 1
                st.success(f"Imported {count} transactions.")
                st.rerun()
        except Exception as e:
            st.error(f"Could not parse CSV: {e}")

with tabs[5]:
    st.subheader("🤖 AI Financial Advisor")
    if df.empty:
        st.info("Add some transactions first.")
    else:
        question = st.text_input("Ask about your spending", "Where can I save money next month?")
        if st.button("Ask FinSight", type="primary"):
            with st.spinner("Analyzing your finances..."):
                answer = generate_advice(question, df, get_budget())
            st.markdown(answer)

with tabs[6]:
    st.subheader("📈 Next-month spending forecast")
    if len(df) < 3:
        st.info("Add at least 3 months of transaction history for a useful forecast.")
    else:
        forecast = forecast_next_month(df)
        st.metric("Predicted next-month spending", f"₹{forecast['prediction']:,.0f}")
        st.caption(f"Estimated range: ₹{forecast['lower']:,.0f} – ₹{forecast['upper']:,.0f}")
        st.write(f"Model confidence: **{forecast['confidence']}**")
        st.line_chart(forecast["history"].set_index("month")["amount"])

        st.subheader("Potential savings")
        savings = savings_opportunities(df, get_budget())
        st.dataframe(pd.DataFrame(savings), width="stretch", hide_index=True)

with tabs[7]:
    st.subheader("🔎 All transactions")
    if df.empty:
        st.info("No transactions.")
    else:
        show = df.sort_values("date", ascending=False).copy()
        st.dataframe(show, width="stretch", hide_index=True)
        selected = st.number_input("Transaction ID to delete", min_value=0, step=1, value=0)
        if selected and st.button("Delete transaction"):
            delete_transaction(int(selected))
            st.success("Deleted.")
            st.rerun()

st.divider()
st.caption("HELFIN provides budgeting and analytics assistance, not regulated financial advice. Verify important decisions independently.")
