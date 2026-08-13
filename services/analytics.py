import pandas as pd
import numpy as np
from datetime import date

def monthly_summary(df):
    if df.empty: return pd.DataFrame(columns=["month","amount"])
    x = df.copy()
    x["date"] = pd.to_datetime(x["date"], errors="coerce")
    x = x.dropna(subset=["date"])
    out = x.assign(month=x["date"].dt.to_period("M").astype(str)).groupby("month", as_index=False)["amount"].sum()
    return out.sort_values("month")

def category_summary(df):
    if df.empty: return pd.DataFrame(columns=["category","amount"])
    return df.groupby("category", as_index=False)["amount"].sum().sort_values("amount", ascending=False)

def financial_health_score(df, budget):
    if df.empty: return 50, ["Add transactions to calculate your score."]
    score = 70
    reasons = []
    m = df.copy()
    m["date"] = pd.to_datetime(m["date"], errors="coerce")
    current = m[m["date"].dt.strftime("%Y-%m") == date.today().strftime("%Y-%m")]
    spent = current["amount"].sum()
    if budget > 0:
        ratio = spent / budget
        if ratio <= .7: score += 15; reasons.append("You are comfortably below your budget.")
        elif ratio <= 1: score += 5; reasons.append("You are within your monthly budget.")
        elif ratio <= 1.15: score -= 10; reasons.append("You are slightly above budget.")
        else: score -= 20; reasons.append("Spending is significantly above budget.")
    else:
        reasons.append("Set a monthly budget for a more accurate score.")
    monthly = monthly_summary(m)
    if len(monthly) >= 3:
        vals = monthly["amount"].tail(3).values
        if vals[-1] <= vals.mean(): score += 5; reasons.append("Recent spending is stable or improving.")
        else: score -= 5; reasons.append("Recent spending is trending upward.")
    cats = category_summary(current)
    if not cats.empty and cats.iloc[0]["amount"] > spent * .45:
        score -= 5; reasons.append(f"{cats.iloc[0]['category']} makes up a large share of spending.")
    return int(max(0, min(100, score))), reasons

def detect_anomalies(df):
    if len(df) < 5: return []
    x = df.copy()
    bycat = x.groupby("category")["amount"].agg(["mean","std","count"]).reset_index()
    x = x.merge(bycat, on="category", how="left")
    x["z"] = (x["amount"] - x["mean"]) / x["std"].replace(0, np.nan)
    out = x[x["z"].abs() >= 2].copy()
    return out[["id","date","merchant","amount","category","z"]].round({"z":2}).to_dict("records")

def recurring_expenses(df):
    if df.empty: return []
    x = df.copy()
    x["date"] = pd.to_datetime(x["date"], errors="coerce")
    x["month"] = x["date"].dt.to_period("M").astype(str)
    groups = x.groupby(["merchant","amount"], dropna=False)["month"].nunique().reset_index(name="months")
    groups = groups[groups["months"] >= 2].sort_values(["months","amount"], ascending=False)
    return [{"merchant": r.merchant, "amount": float(r.amount), "months_seen": int(r.months)} for r in groups.itertuples()]

def forecast_next_month(df):
    hist = monthly_summary(df)
    y = hist["amount"].astype(float).values
    n = len(y)
    if n == 1:
        pred = y[-1]
    else:
        # Lightweight linear time-series regression; no heavyweight ML dependency required.
        x = np.arange(n, dtype=float)
        deg = 1 if n >= 3 else 0
        coef = np.polyfit(x, y, deg)
        pred = float(np.polyval(coef, n))
    recent_std = float(np.std(y[-min(6,n):])) if n else 0
    margin = max(recent_std * 1.5, pred * .08, 500)
    confidence = "High" if n >= 6 else ("Medium" if n >= 3 else "Low")
    return {
        "prediction": max(0, pred),
        "lower": max(0, pred-margin),
        "upper": max(0, pred+margin),
        "confidence": confidence,
        "history": hist
    }

def savings_opportunities(df, budget):
    if df.empty: return []
    cats = category_summary(df).head(5)
    rows = []
    for r in cats.itertuples():
        target = float(r.amount) * 0.10
        rows.append({"category": r.category, "current_spend": round(float(r.amount),2),
                     "possible_10pct_saving": round(target,2),
                     "tip": f"Try reducing {r.category.lower()} spending by 10%."})
    if budget:
        total = float(df[df["date"].str[:7] == date.today().strftime("%Y-%m")]["amount"].sum())
        if total > budget:
            rows.insert(0, {"category":"Budget","current_spend":round(total,2),
                            "possible_10pct_saving":round(total-budget,2),
                            "tip":"Bring this month's spending back under your budget."})
    return rows
