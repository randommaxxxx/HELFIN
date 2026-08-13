import os, json
import pandas as pd
from .analytics import category_summary, monthly_summary, financial_health_score, recurring_expenses, detect_anomalies, forecast_next_month, savings_opportunities

def _rule_based(question, df, budget):
    score, reasons = financial_health_score(df, budget)
    cats = category_summary(df)
    monthly = monthly_summary(df)
    forecast = forecast_next_month(df) if len(monthly) >= 3 else None
    q = question.lower()
    total = df["amount"].sum()
    lines = [f"### FinSight analysis\n\n**Financial health score: {score}/100**"]
    if reasons: lines += [f"- {x}" for x in reasons]
    if not cats.empty:
        top = cats.iloc[0]
        lines.append(f"\nYour largest spending category is **{top['category']}** at **₹{top['amount']:,.0f}**.")
    if forecast:
        lines.append(f"Next-month spending is estimated around **₹{forecast['prediction']:,.0f}** ({forecast['confidence']} confidence).")
    savings = savings_opportunities(df, budget)
    if savings:
        lines.append("\n**Potential savings ideas:**")
        for s in savings[:4]:
            lines.append(f"- {s['tip']} Potential saving: **₹{s['possible_10pct_saving']:,.0f}**.")
    an = detect_anomalies(df)
    if an:
        lines.append(f"\n⚠️ I found **{len(an)} unusual transaction(s)** worth reviewing.")
    rec = recurring_expenses(df)
    if rec:
        lines.append(f"\nYou have **{len(rec)} possible recurring expenses** detected.")
    if "why" in q and "month" in q and len(monthly) >= 2:
        diff = monthly.iloc[-1]["amount"] - monthly.iloc[-2]["amount"]
        lines.append(f"\nThe latest month changed by **₹{diff:,.0f}** compared with the previous month.")
    return "\n".join(lines)

def generate_advice(question, df, budget):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return _rule_based(question, df, budget)
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        payload = {
            "question": question,
            "budget": budget,
            "transactions": df[["date","merchant","amount","category","payment_method"]].tail(500).to_dict("records")
        }
        response = client.responses.create(
            model=os.getenv("OPENAI_MODEL","gpt-4.1-mini"),
            input=[
                {"role":"system","content":"You are a careful personal finance analytics assistant. Use only the supplied transaction data. Do not claim to be a licensed financial adviser. Give concise, actionable budgeting insights. Never invent transactions."},
                {"role":"user","content":json.dumps(payload, default=str)}
            ]
        )
        return response.output_text
    except Exception as e:
        return _rule_based(question, df, budget) + f"\n\n*LLM unavailable; used local analytics fallback. ({type(e).__name__})*"
