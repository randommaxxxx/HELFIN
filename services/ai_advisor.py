import os
import json
import pandas as pd
from dotenv import load_dotenv

from .analytics import (
    category_summary,
    monthly_summary,
    financial_health_score,
    recurring_expenses,
    detect_anomalies,
    forecast_next_month,
    savings_opportunities,
)

load_dotenv()


def _rule_based(question, df, budget):
    score, reasons = financial_health_score(df, budget)
    cats = category_summary(df)
    monthly = monthly_summary(df)
    forecast = forecast_next_month(df) if len(monthly) >= 3 else None

    q = question.lower()

    lines = [
        f"### FinSight analysis\n\n**Financial health score: {score}/100**"
    ]

    if reasons:
        lines += [f"- {x}" for x in reasons]

    if not cats.empty:
        top = cats.iloc[0]
        lines.append(
            f"\nYour largest spending category is "
            f"**{top['category']}** at **₹{top['amount']:,.0f}**."
        )

    if forecast:
        lines.append(
            f"Next-month spending is estimated around "
            f"**₹{forecast['prediction']:,.0f}** "
            f"({forecast['confidence']} confidence)."
        )

    savings = savings_opportunities(df, budget)

    if savings:
        lines.append("\n**Potential savings ideas:**")
        for s in savings[:4]:
            lines.append(
                f"- {s['tip']} Potential saving: "
                f"**₹{s['possible_10pct_saving']:,.0f}**."
            )

    an = detect_anomalies(df)

    if an:
        lines.append(
            f"\n⚠️ I found **{len(an)} unusual transaction(s)** "
            "worth reviewing."
        )

    rec = recurring_expenses(df)

    if rec:
        lines.append(
            f"\nYou have **{len(rec)} possible recurring expenses** detected."
        )

    if "why" in q and "month" in q and len(monthly) >= 2:
        diff = monthly.iloc[-1]["amount"] - monthly.iloc[-2]["amount"]

        lines.append(
            f"\nThe latest month changed by **₹{diff:,.0f}** "
            "compared with the previous month."
        )

    return "\n".join(lines)


def generate_advice(question, df, budget):
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        return _rule_based(question, df, budget)

    try:
        from google import genai

        client = genai.Client(api_key=api_key)

        payload = {
            "question": question,
            "budget": budget,
            "transactions": df[
                [
                    "date",
                    "merchant",
                    "amount",
                    "category",
                    "payment_method",
                ]
            ].tail(500).to_dict("records"),
        }

        prompt = f"""
You are HELFIN, a careful personal finance analytics assistant.

Use ONLY the financial data supplied below.

Rules:
- Never invent transactions or numbers.
- Give clear, practical budgeting advice.
- Explain important spending patterns.
- Identify potential savings opportunities.
- Mention unusual spending when relevant.
- Do not claim to be a licensed financial adviser.
- Keep the answer concise and easy to understand.
- All monetary values are in Indian Rupees (₹).
- Always use ₹ for currency. Never use $, €, or other currency symbols.

Financial data:

{json.dumps(payload, default=str)}
"""

        response = client.models.generate_content(
            model="gemini-3.6-flash",
            contents=prompt,
        )

        return response.text

    except Exception as e:
        return (
            _rule_based(question, df, budget)
            + f"\n\n*Gemini unavailable; used local analytics fallback. "
              f"({type(e).__name__})*"
        )