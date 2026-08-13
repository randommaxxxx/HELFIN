import io, re
from datetime import date
import pandas as pd

CATEGORIES = ["Food","Groceries","Shopping","Transport","Bills","Entertainment","Health","Education","Investment","Travel","Rent","Other"]

def categorize(text):
    t = str(text).lower()
    rules = {
        "Food":["restaurant","swiggy","zomato","cafe","pizza","food","bakery"],
        "Groceries":["grocery","supermarket","reliance fresh","dmart","more"],
        "Shopping":["amazon","flipkart","myntra","shopping","ajio"],
        "Transport":["uber","ola","metro","fuel","petrol","diesel","bus","taxi"],
        "Bills":["electricity","water bill","internet","airtel","jio","vi ","recharge","bill"],
        "Entertainment":["netflix","spotify","movie","cinema","prime video","youtube"],
        "Health":["pharmacy","medical","hospital","apollo","health"],
        "Education":["course","college","school","book","udemy","coursera"],
        "Investment":["sip","mutual fund","zerodha","groww","investment"],
        "Travel":["hotel","flight","airbnb","booking.com","travel"],
        "Rent":["rent"]
    }
    for cat, keys in rules.items():
        if any(k in t for k in keys): return cat
    return "Other"

def extract_amount(text):
    patterns = [
        r'(?:INR|Rs\.?|₹)\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)',
        r'(?:amount|amt|total)[\s:=₹]*(?:INR|Rs\.?)?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)'
    ]
    vals = []
    for p in patterns:
        vals += re.findall(p, text, re.I)
    if not vals:
        nums = re.findall(r'\b\d{2,}(?:,\d{3})*(?:\.\d{1,2})?\b', text)
        vals = nums
    if not vals: return None
    return max(float(v.replace(",","")) for v in vals)

def extract_date(text):
    patterns = [
        r'\b(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})\b',
        r'\b(\d{1,2}[- ](?:JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[A-Z]*[- ]\d{2,4})\b'
    ]
    for p in patterns:
        m = re.search(p, text, re.I)
        if m:
            raw = m.group(1).replace(" ","-")
            for fmt in ["%d-%m-%Y","%d/%m/%Y","%d-%m-%y","%d/%m/%y","%d-%b-%Y","%d-%b-%y"]:
                try: return str(pd.to_datetime(raw, format=fmt).date())
                except: pass
    return str(date.today())

def guess_merchant(text):
    lines = [re.sub(r'\s+',' ',x).strip() for x in text.splitlines() if x.strip()]
    bad = ["invoice","receipt","tax","total","amount","date","thank","gst","phone","address"]
    for line in lines[:10]:
        low=line.lower()
        if len(line) >= 3 and not any(b in low for b in bad) and not re.search(r'\d{4,}', line):
            return line[:80]
    return "Unknown"

def parse_sms(text):
    amount = extract_amount(text)
    d = extract_date(text)
    merchant = "Unknown"
    # Common bank SMS patterns: "at MERCHANT", "to MERCHANT", "merchant: X"
    m = re.search(r'\b(?:at|to|merchant[:\-])\s*([A-Za-z0-9&._ -]{2,60})', text, re.I)
    if m: merchant = m.group(1).strip(" .,-")
    category = categorize(text + " " + merchant)
    return {"merchant": merchant, "amount": amount, "date": d, "category": category, "raw_text": text}

def parse_csv(file):
    raw = pd.read_csv(file)
    cols = {c.lower().strip(): c for c in raw.columns}
    def find(names):
        for n in names:
            for low, orig in cols.items():
                if n in low: return orig
        return None
    date_col = find(["date","transaction date","txn date"])
    amount_col = find(["amount","debit","withdrawal","spent","value"])
    merchant_col = find(["merchant","description","narration","details","particular"])
    category_col = find(["category","type"])
    payment_col = find(["payment","mode","method"])
    if not date_col or not amount_col:
        raise ValueError("CSV needs at least a date column and an amount/debit/spent column.")
    out = pd.DataFrame()
    out["date"] = pd.to_datetime(raw[date_col], errors="coerce").dt.date.astype(str)
    out["amount"] = pd.to_numeric(raw[amount_col].astype(str).str.replace(",",""), errors="coerce").abs()
    out["merchant"] = raw[merchant_col].fillna("Unknown").astype(str) if merchant_col else "Unknown"
    out["category"] = raw[category_col].fillna("").astype(str) if category_col else out["merchant"].map(categorize)
    out["category"] = out.apply(lambda r: r["category"] if r["category"] in CATEGORIES else categorize(r["merchant"]), axis=1)
    out["payment_method"] = raw[payment_col].fillna("Other").astype(str) if payment_col else "Other"
    out["note"] = "CSV import"
    return out.dropna(subset=["amount","date"])

def parse_receipt(image_bytes, filename="receipt.jpg"):
    raw = ""
    # Prefer local PaddleOCR when installed. Falls back to pytesseract.
    try:
        import tempfile, os
        with tempfile.NamedTemporaryFile(suffix=os.path.splitext(filename)[1] or ".jpg", delete=False) as f:
            f.write(image_bytes); path=f.name
        try:
            from paddleocr import PaddleOCR
            ocr = PaddleOCR(use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False)
            results = ocr.predict(path)
            parts=[]
            for res in results:
                # PaddleOCR result objects can expose rec_texts in different versions.
                data = getattr(res, "json", None)
                if callable(data):
                    j=data()
                    if isinstance(j, dict):
                        rr=j.get("res", j)
                        parts += rr.get("rec_texts", []) if isinstance(rr, dict) else []
                if not parts:
                    txt=getattr(res, "text", None)
                    if txt: parts.append(str(txt))
            raw="\n".join(map(str,parts))
        finally:
            os.unlink(path)
    except Exception:
        try:
            from PIL import Image
            import pytesseract
            raw = pytesseract.image_to_string(Image.open(io.BytesIO(image_bytes)))
        except Exception as e:
            raw = f"OCR unavailable. Install PaddleOCR or Tesseract.\nError: {e}"
    amount = extract_amount(raw)
    d = extract_date(raw)
    merchant = guess_merchant(raw)
    return {"merchant":merchant, "amount":amount, "date":d, "category":categorize(raw), "raw_text":raw}

