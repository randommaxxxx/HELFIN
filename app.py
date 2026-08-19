import streamlit as st
import pandas as pd
from datetime import date

from services.db import (
    init_db,
    add_transaction,
    get_transactions,
    delete_transaction,
    set_budget,
    get_budget,
)

from services.analytics import (
    monthly_summary,
    category_summary,
    financial_health_score,
    detect_anomalies,
    recurring_expenses,
    forecast_next_month,
    savings_opportunities,
)

from services.ai_advisor import generate_advice
from services.importers import parse_sms, parse_csv, parse_receipt


# =========================================================
# HELFIN CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="HELFIN",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()


# =========================================================
# HELFIN SKEUOMORPHIC UI
# =========================================================

st.markdown(
    """
<style>

.stApp {
    background:
        radial-gradient(
            circle at 15% 0%,
            rgba(255,255,255,.9),
            transparent 32%
        ),
        linear-gradient(
            135deg,
            #f7efdf 0%,
            #eadbc1 48%,
            #dcc5a1 100%
        );

    color: #4a3424;
}

[data-testid="stHeader"] {
    background: transparent;
}


/* =====================================================
   HELFIN BRAND
   ===================================================== */

.helfin-brand {
    display: flex;
    align-items: center;
    gap: 16px;
    margin: 8px 0 6px 0;
}

.helfin-coin {
    width: 70px;
    height: 70px;
    min-width: 70px;

    border-radius: 50%;

    display: flex;
    align-items: center;
    justify-content: center;

    background:
        radial-gradient(
            circle at 30% 25%,
            #fff0bd 0%,
            #e4b85d 42%,
            #9c641e 100%
        );

    border: 3px solid #d5a34c;

    box-shadow:
        inset 4px 4px 8px rgba(255,255,255,.75),
        inset -6px -7px 10px rgba(70,40,10,.35),
        7px 8px 15px rgba(70,45,25,.25);
}

.helfin-coin span {
    font-size: 36px;
    font-weight: 950;
    color: #fffaf0;

    text-shadow:
        2px 3px 2px rgba(70,40,10,.4);
}

.helfin-name {
    line-height: 1;
}

.helfin-name-main {
    font-size: 3rem;
    font-weight: 950;
    letter-spacing: -2px;

    color: #4a3424;

    text-shadow:
        2px 2px 0 #fffaf0,
        4px 5px 8px rgba(70,45,25,.25);
}

.helfin-tagline {
    margin-top: 8px;

    color: #765b45;

    font-size: .98rem;
    font-weight: 750;
}


/* =====================================================
   SIDEBAR
   ===================================================== */

[data-testid="stSidebar"] {
    background:
        linear-gradient(
            145deg,
            #624632 0%,
            #3b281d 100%
        );

    border-right: 3px solid #b18449;

    box-shadow:
        8px 0 25px rgba(50,30,15,.25);
}

[data-testid="stSidebar"] * {
    color: #fff7e8 !important;
}

[data-testid="stSidebar"] .stButton > button {
    color: #4a3424 !important;
}


/* =====================================================
   METRIC CARDS
   ===================================================== */

[data-testid="stMetric"] {
    background:
        linear-gradient(
            145deg,
            #fffdf7 0%,
            #e7d9c1 100%
        );

    border: 1px solid #c7a977;

    border-radius: 20px;

    padding: 20px;

    box-shadow:
        8px 8px 16px rgba(70,45,25,.22),
        -5px -5px 12px rgba(255,255,255,.85);
}

[data-testid="stMetricLabel"] {
    color: #795c43 !important;
    font-weight: 800;
}

[data-testid="stMetricValue"] {
    color: #4a3424 !important;
    font-weight: 950;
}


/* =====================================================
   BUTTONS
   ===================================================== */

.stButton > button,
.stFormSubmitButton > button {

    background:
        linear-gradient(
            145deg,
            #fff8ea 0%,
            #d8c19b 100%
        );

    color: #4a3424;

    border: 1px solid #aa8757;

    border-radius: 13px;

    font-weight: 850;

    box-shadow:
        5px 5px 10px rgba(70,45,25,.22),
        -3px -3px 7px rgba(255,255,255,.85);

    transition: all .15s ease;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {

    transform: translateY(-1px);

    box-shadow:
        3px 3px 8px rgba(70,45,25,.28),
        -3px -3px 7px rgba(255,255,255,.9);
}

.stButton > button:active,
.stFormSubmitButton > button:active {

    transform: translateY(2px);

    box-shadow:
        inset 3px 3px 7px rgba(70,45,25,.22);
}


/* =====================================================
   TABS
   ===================================================== */

[data-baseweb="tab-list"] {

    gap: 7px;

    background: #ddcbb0;

    padding: 8px;

    border-radius: 17px;

    box-shadow:
        inset 3px 3px 7px rgba(70,45,25,.18),
        3px 3px 8px rgba(255,255,255,.7);
}

[data-baseweb="tab"] {

    border-radius: 12px;

    color: #674a34 !important;

    font-weight: 850;

    padding: 9px 13px;
}

[data-baseweb="tab"][aria-selected="true"] {

    background:
        linear-gradient(
            145deg,
            #fff8e9,
            #d8c19b
        );

    box-shadow:
        3px 3px 7px rgba(70,45,25,.22),
        -2px -2px 5px rgba(255,255,255,.8);
}


/* =====================================================
   INPUTS
   ===================================================== */

.stTextInput input,
.stNumberInput input,
.stDateInput input,
textarea,
[data-baseweb="select"] > div {

    background: #fffaf0 !important;

    color: #4a3424 !important;

    border: 1px solid #c7a977 !important;

    border-radius: 12px !important;

    box-shadow:
        inset 3px 3px 6px rgba(70,45,25,.12),
        inset -2px -2px 5px rgba(255,255,255,.8);
}


/* =====================================================
   FILE UPLOADER
   ===================================================== */

[data-testid="stFileUploader"] {

    background:
        linear-gradient(
            145deg,
            #fffaf0,
            #e8dcc8
        );

    border: 1px solid #c7a977;

    border-radius: 16px;

    padding: 8px;

    box-shadow:
        5px 5px 12px rgba(70,45,25,.16),
        -3px -3px 7px rgba(255,255,255,.7);
}


/* =====================================================
   DATAFRAME
   ===================================================== */

[data-testid="stDataFrame"] {

    border: 1px solid #c7a977;

    border-radius: 15px;

    overflow: hidden;

    box-shadow:
        6px 6px 14px rgba(70,45,25,.18);
}


/* =====================================================
   EXPANDERS
   ===================================================== */

[data-testid="stExpander"] {

    background:
        linear-gradient(
            145deg,
            #fffaf0,
            #e7d9c1
        );

    border: 1px solid #c7a977;

    border-radius: 17px;

    box-shadow:
        6px 6px 13px rgba(70,45,25,.18),
        -3px -3px 8px rgba(255,255,255,.8);
}


/* =====================================================
   ALERTS
   ===================================================== */

[data-testid="stAlert"] {

    border-radius: 14px;

    box-shadow:
        4px 4px 10px rgba(70,45,25,.15);
}


/* =====================================================
   PROGRESS
   ===================================================== */

.stProgress > div > div {

    background: #d5c2a2;

    border-radius: 20px;

    box-shadow:
        inset 2px 2px 5px rgba(70,45,25,.2);
}

.stProgress > div > div > div {

    background:
        linear-gradient(
            90deg,
            #b17d2e,
            #d6a84e,
            #3d7654
        );

    border-radius: 20px;
}


/* =====================================================
   HEADINGS
   ===================================================== */

h1,
h2,
h3 {

    color: #4a3424 !important;

    text-shadow:
        1px 1px 0 rgba(255,255,255,.65);
}

hr {
    border-color: #c7a977;
}


/* =====================================================
   MOBILE
   ===================================================== */

@media (max-width: 900px) {

    .helfin-name-main {
        font-size: 2.2rem;
    }

    .helfin-coin {

        width: 56px;
        height: 56px;
        min-width: 56px;
    }

    .helfin-coin span {
        font-size: 28px;
    }
}

</style>
""",
    unsafe_allow_html=True,
)


# =========================================================
# HELFIN HEADER
# =========================================================

st.markdown(
    """
<div class="helfin-brand">

    <div class="helfin-coin">
        <span>H</span>
    </div>

    <div class="helfin-name">

        <div class="helfin-name-main">
            HELFIN
        </div>

        <div class="helfin-tagline">
            Your Money. Smarter.
        </div>

    </div>

</div>
""",
    unsafe_allow_html=True,
)

st.caption(
    "AI-powered personal expense tracking, "
    "financial health analysis and spending forecasting."
)


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:

    st.header("⚙️ Settings")

    current_budget = get_budget()

    budget = st.number_input(
        "Monthly budget (₹)",
        min_value=0.0,
        value=float(current_budget or 40000),
        step=500.0,
    )

    if st.button(
        "Save budget",
        width="stretch"
    ):

        set_budget(budget)

        st.success("Budget saved.")

    st.divider()

    st.caption(
        "Your data is stored locally in SQLite. "
        "No bank login is required."
    )


# =========================================================
# NAVIGATION
# =========================================================

tabs = st.tabs(
    [
        "📊 Dashboard",
        "➕ Add Expense",
        "🧾 Receipt AI",
        "📱 SMS AI",
        "📥 Import CSV",
        "🤖 AI Advisor",
        "📈 Forecast",
        "🔎 Transactions",
    ]
)

df = get_transactions()


# =========================================================
# DASHBOARD
# =========================================================

with tabs[0]:

    st.subheader("Financial Dashboard")

    if df.empty:

        st.info(
            "No transactions yet. Add an expense, "
            "scan a receipt, paste an SMS, "
            "or import a CSV."
        )

    else:

        this_month = date.today().strftime("%Y-%m")

        mdf = df[
            df["date"]
            .astype(str)
            .str[:7]
            == this_month
        ]

        spent = float(
            mdf["amount"].sum()
        )

        budget_val = float(
            get_budget() or 0
        )

        remaining = (
            budget_val - spent
            if budget_val
            else 0
        )

        score, score_reasons = financial_health_score(
            df,
            budget_val
        )

        recurring = recurring_expenses(df)

        anomalies = detect_anomalies(df)

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "This month",
            f"₹{spent:,.0f}"
        )

        c2.metric(
            "Budget",
            f"₹{budget_val:,.0f}"
            if budget_val
            else "Not set"
        )

        c3.metric(
            "Remaining",
            f"₹{remaining:,.0f}"
            if budget_val
            else "—"
        )

        c4.metric(
            "Health score",
            f"{score}/100"
        )

        if budget_val:

            ratio = max(
                0.0,
                min(
                    spent / budget_val,
                    1.0
                )
            )

            st.caption(
                f"Budget used: "
                f"{(spent / budget_val) * 100:.1f}%"
            )

            st.progress(ratio)

        st.subheader(
            "Spending by category"
        )

        cats = category_summary(mdf)

        if not cats.empty:

            st.bar_chart(
                cats.set_index(
                    "category"
                )["amount"],
                width="stretch",
            )

        left, right = st.columns(2)

        with left:

            st.subheader(
                "Recent transactions"
            )

            st.dataframe(
                mdf.sort_values(
                    "date",
                    ascending=False
                ).head(10),
                width="stretch",
                hide_index=True,
            )

        with right:

            st.subheader(
                "Recurring expenses"
            )

            if recurring:

                st.dataframe(
                    pd.DataFrame(
                        recurring
                    ),
                    width="stretch",
                    hide_index=True,
                )

            else:

                st.caption(
                    "Recurring expenses will appear "
                    "after enough history is available."
                )

        if anomalies:

            st.warning(
                f"⚠️ {len(anomalies)} "
                "unusual transaction(s) detected."
            )

            st.dataframe(
                pd.DataFrame(anomalies),
                width="stretch",
                hide_index=True,
            )

        st.subheader(
            "Monthly trend"
        )

        trend = monthly_summary(df)

        if not trend.empty:

            st.line_chart(
                trend.set_index(
                    "month"
                )["amount"],
                width="stretch",
            )

        if score_reasons:

            with st.expander(
                "Why is my health score this way?"
            ):

                for reason in score_reasons:
                    st.write(
                        "•",
                        reason
                    )


# =========================================================
# ADD EXPENSE
# =========================================================

with tabs[1]:

    st.subheader(
        "➕ Add an Expense"
    )

    categories = [
        "Food",
        "Groceries",
        "Shopping",
        "Transport",
        "Bills",
        "Entertainment",
        "Health",
        "Education",
        "Investment",
        "Travel",
        "Rent",
        "Other",
    ]

    payments = [
        "Cash",
        "UPI",
        "Debit Card",
        "Credit Card",
        "Bank Transfer",
        "Other",
    ]

    with st.form(
        "expense_form"
    ):

        c1, c2 = st.columns(2)

        with c1:

            d = st.date_input(
                "Date",
                value=date.today()
            )

            merchant = st.text_input(
                "Merchant",
                placeholder=(
                    "Amazon, Uber, local shop..."
                )
            )

            amount = st.number_input(
                "Amount (₹)",
                min_value=0.01,
                value=100.0,
                step=10.0,
            )

        with c2:

            category = st.selectbox(
                "Category",
                categories
            )

            payment = st.selectbox(
                "Payment method",
                payments
            )

            note = st.text_input(
                "Note"
            )

        submitted = st.form_submit_button(
            "Save Expense",
            width="stretch"
        )

        if submitted:

            add_transaction(
                str(d),
                merchant or "Unknown",
                amount,
                category,
                payment,
                note,
                "manual",
            )

            st.success(
                "Expense added successfully."
            )

            st.rerun()


# =========================================================
# RECEIPT AI
# =========================================================

with tabs[2]:

    st.subheader(
        "🧾 AI Receipt Scanner"
    )

    st.caption(
        "Upload a receipt image. HELFIN extracts "
        "transaction information for review."
    )

    image = st.file_uploader(
        "Upload receipt",
        type=[
            "png",
            "jpg",
            "jpeg",
            "webp",
        ],
    )

    if image:

        st.image(
            image,
            caption="Receipt",
            width=420,
        )

        if st.button(
            "Scan Receipt",
            type="primary"
        ):

            with st.spinner(
                "Reading receipt..."
            ):

                result = parse_receipt(
                    image.getvalue(),
                    image.name,
                )

            st.session_state[
                "receipt_result"
            ] = result

    result = st.session_state.get(
        "receipt_result"
    )

    if result:

        st.write(
            "### Extracted transaction"
        )

        raw_text = result.get(
            "raw_text",
            ""
        )

        if raw_text:

            with st.expander(
                "View OCR text"
            ):

                st.code(
                    raw_text[:5000]
                )

        with st.form(
            "receipt_review"
        ):

            c1, c2 = st.columns(2)

            with c1:

                rmerchant = st.text_input(
                    "Merchant",
                    result.get(
                        "merchant",
                        ""
                    ),
                )

                ramount = st.number_input(
                    "Amount (₹)",
                    min_value=0.0,
                    value=float(
                        result.get(
                            "amount"
                        ) or 0
                    ),
                )

                try:

                    receipt_date = (
                        pd.to_datetime(
                            result.get(
                                "date"
                            ) or date.today()
                        ).date()
                    )

                except Exception:

                    receipt_date = date.today()

                rdate = st.date_input(
                    "Date",
                    value=receipt_date,
                )

            with c2:

                cats = [
                    "Food",
                    "Groceries",
                    "Shopping",
                    "Transport",
                    "Bills",
                    "Entertainment",
                    "Health",
                    "Education",
                    "Investment",
                    "Travel",
                    "Rent",
                    "Other",
                ]

                default_cat = result.get(
                    "category",
                    "Other"
                )

                rcat = st.selectbox(
                    "Category",
                    cats,
                    index=(
                        cats.index(
                            default_cat
                        )
                        if default_cat in cats
                        else len(cats) - 1
                    ),
                )

                rpay = st.selectbox(
                    "Payment method",
                    [
                        "Cash",
                        "UPI",
                        "Debit Card",
                        "Credit Card",
                        "Bank Transfer",
                        "Other",
                    ],
                )

                rnote = st.text_input(
                    "Note",
                    "Imported from receipt"
                )

            if st.form_submit_button(
                "Save Receipt Transaction",
                type="primary"
            ):

                add_transaction(
                    str(rdate),
                    rmerchant or "Unknown",
                    ramount,
                    rcat,
                    rpay,
                    rnote,
                    "receipt",
                )

                st.success(
                    "Receipt transaction saved."
                )

                st.session_state.pop(
                    "receipt_result",
                    None
                )

                st.rerun()


# =========================================================
# SMS AI
# =========================================================

with tabs[3]:

    st.subheader(
        "📱 SMS Transaction Analyzer"
    )

    sms = st.text_area(
        "Paste your bank/UPI SMS",
        height=150,
        placeholder=(
            "INR 1,250 debited from A/C XX1234 "
            "at AMAZON on 10-AUG-26."
        ),
    )

    if st.button(
        "Analyze SMS",
        type="primary"
    ):

        if not sms.strip():

            st.warning(
                "Please paste an SMS first."
            )

        else:

            st.session_state[
                "sms_result"
            ] = parse_sms(sms)

    sr = st.session_state.get(
        "sms_result"
    )

    if sr:

        with st.expander(
            "Detected information"
        ):

            st.json(sr)

        with st.form(
            "sms_review"
        ):

            try:

                sms_date = (
                    pd.to_datetime(
                        sr.get(
                            "date"
                        ) or date.today()
                    ).date()
                )

            except Exception:

                sms_date = date.today()

            d = st.date_input(
                "Date",
                value=sms_date
            )

            merchant = st.text_input(
                "Merchant",
                sr.get(
                    "merchant",
                    "Unknown"
                )
            )

            amount = st.number_input(
                "Amount (₹)",
                min_value=0.0,
                value=float(
                    sr.get(
                        "amount"
                    ) or 0
                )
            )

            cats = [
                "Food",
                "Groceries",
                "Shopping",
                "Transport",
                "Bills",
                "Entertainment",
                "Health",
                "Education",
                "Investment",
                "Travel",
                "Rent",
                "Other",
            ]

            suggested_category = sr.get(
                "category",
                "Other"
            )

            cat = st.selectbox(
                "Category",
                cats,
                index=(
                    cats.index(
                        suggested_category
                    )
                    if suggested_category in cats
                    else len(cats) - 1
                ),
            )

            if st.form_submit_button(
                "Save SMS Transaction",
                type="primary"
            ):

                add_transaction(
                    str(d),
                    merchant,
                    amount,
                    cat,
                    "Bank/UPI",
                    "Imported from SMS",
                    "sms",
                )

                st.success(
                    "SMS transaction saved."
                )

                st.session_state.pop(
                    "sms_result",
                    None
                )

                st.rerun()


# =========================================================
# CSV IMPORT
# =========================================================

with tabs[4]:

    st.subheader(
        "📥 Import Bank Statement CSV"
    )

    st.caption(
        "Upload your transaction CSV and preview "
        "the detected transactions before importing."
    )

    csv_file = st.file_uploader(
        "CSV file",
        type=["csv"],
        key="csv",
    )

    if csv_file:

        try:

            imported = parse_csv(
                csv_file
            )

            st.dataframe(
                imported.head(50),
                width="stretch",
                hide_index=True,
            )

            if st.button(
                f"Import {len(imported)} transactions",
                type="primary"
            ):

                count = 0

                for _, row in imported.iterrows():

                    add_transaction(
                        str(row["date"]),
                        str(row["merchant"]),
                        float(row["amount"]),
                        str(row["category"]),
                        str(
                            row.get(
                                "payment_method",
                                "Other"
                            )
                        ),
                        str(
                            row.get(
                                "note",
                                "CSV import"
                            )
                        ),
                        "csv",
                    )

                    count += 1

                st.success(
                    f"Successfully imported {count} transactions."
                )

                st.rerun()

        except Exception as e:

            st.error(
                f"Could not parse CSV: {e}"
            )


# =========================================================
# AI ADVISOR
# =========================================================

with tabs[5]:

    st.subheader(
        "🤖 HELFIN AI Financial Advisor"
    )

    if df.empty:

        st.info(
            "Add some transactions before asking HELFIN for advice."
        )

    else:

        question = st.text_input(
            "Ask about your spending",
            "Where can I save money next month?",
        )

        if st.button(
            "Ask HELFIN",
            type="primary"
        ):

            with st.spinner(
                "HELFIN is analyzing your finances..."
            ):

                answer = generate_advice(
                    question,
                    df,
                    get_budget(),
                )

            st.markdown(
                answer
            )


# =========================================================
# FORECAST
# =========================================================

with tabs[6]:

    st.subheader(
        "📈 Next-Month Spending Forecast"
    )

    if len(df) < 3:

        st.info(
            "Add at least 3 months of transaction history "
            "for a useful forecast."
        )

    else:

        try:

            forecast = forecast_next_month(
                df
            )

            st.metric(
                "Predicted next-month spending",
                f"₹{forecast['prediction']:,.0f}",
            )

            st.caption(
                f"Estimated range: "
                f"₹{forecast['lower']:,.0f} – "
                f"₹{forecast['upper']:,.0f}"
            )

            st.write(
                "Model confidence: "
                f"**{forecast['confidence']}**"
            )

            history = forecast.get(
                "history"
            )

            if (
                history is not None
                and not history.empty
            ):

                st.line_chart(
                    history.set_index(
                        "month"
                    )["amount"],
                    width="stretch",
                )

            st.subheader(
                "Potential Savings"
            )

            savings = savings_opportunities(
                df,
                get_budget(),
            )

            if savings:

                st.dataframe(
                    pd.DataFrame(
                        savings
                    ),
                    width="stretch",
                    hide_index=True,
                )

            else:

                st.info(
                    "No savings opportunities detected yet."
                )

        except Exception as e:

            st.error(
                f"Forecast could not be generated: {e}"
            )


# =========================================================
# TRANSACTIONS
# =========================================================

with tabs[7]:

    st.subheader(
        "🔎 All Transactions"
    )

    if df.empty:

        st.info(
            "No transactions available."
        )

    else:

        show = df.sort_values(
            "date",
            ascending=False
        ).copy()

        st.dataframe(
            show,
            width="stretch",
            hide_index=True,
        )

        st.divider()

        selected = st.number_input(
            "Transaction ID to delete",
            min_value=0,
            step=1,
            value=0,
        )

        if selected > 0:

            if st.button(
                "Delete Transaction"
            ):

                delete_transaction(
                    int(selected)
                )

                st.success(
                    "Transaction deleted."
                )

                st.rerun()


# =========================================================
# FOOTER
# =========================================================

st.divider()

st.caption(
    "HELFIN provides budgeting and analytics assistance, "
    "not regulated financial advice. Verify important "
    "financial decisions independently."
)