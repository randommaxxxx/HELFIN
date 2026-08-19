import io
import os
import re
import tempfile
from datetime import date

import pandas as pd


CATEGORIES = [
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


def categorize(text):
    """Guess an expense category from merchant/receipt/SMS text."""

    t = str(text).lower()

    rules = {
        "Food": [
            "restaurant",
            "swiggy",
            "zomato",
            "cafe",
            "pizza",
            "food",
            "bakery",
        ],
        "Groceries": [
            "grocery",
            "supermarket",
            "reliance fresh",
            "dmart",
            "more",
        ],
        "Shopping": [
            "amazon",
            "flipkart",
            "myntra",
            "shopping",
            "ajio",
        ],
        "Transport": [
            "uber",
            "ola",
            "metro",
            "fuel",
            "petrol",
            "diesel",
            "bus",
            "taxi",
        ],
        "Bills": [
            "electricity",
            "water bill",
            "internet",
            "airtel",
            "jio",
            "vi ",
            "recharge",
            "bill",
        ],
        "Entertainment": [
            "netflix",
            "spotify",
            "movie",
            "cinema",
            "prime video",
            "youtube",
        ],
        "Health": [
            "pharmacy",
            "medical",
            "hospital",
            "apollo",
            "health",
        ],
        "Education": [
            "course",
            "college",
            "school",
            "book",
            "udemy",
            "coursera",
        ],
        "Investment": [
            "sip",
            "mutual fund",
            "zerodha",
            "groww",
            "investment",
        ],
        "Travel": [
            "hotel",
            "flight",
            "airbnb",
            "booking.com",
            "travel",
        ],
        "Rent": [
            "rent",
        ],
    }

    for category, keywords in rules.items():
        if any(keyword in t for keyword in keywords):
            return category

    return "Other"


def extract_amount(text):
    """
    Extract the most likely transaction amount.

    Priority:
    1. Grand total / total / amount payable
    2. INR / Rs / ₹ amounts
    3. Amount / amt / paid
    4. Numeric fallback
    """

    text = str(text)

    # Normalize common OCR mistakes and currency symbols.
    normalized = (
        text.replace("₹", " INR ")
        .replace("Γé╣", " INR ")
        .replace("Rs.", " Rs ")
        .replace("RS.", " Rs ")
    )

    # ---------------------------------------------------------
    # 1. Strong receipt-total patterns
    # ---------------------------------------------------------

    total_patterns = [
        r"(?:grand\s*total|total\s*amount|amount\s*payable|"
        r"net\s*amount|bill\s*total|total)"
        r"\s*[:=\-]?\s*(?:INR|Rs)?\s*"
        r"([0-9][0-9,]*(?:\.[0-9]{1,2})?)",

        r"(?:INR|Rs)\s*"
        r"([0-9][0-9,]*(?:\.[0-9]{1,2})?)",
    ]

    candidates = []

    for pattern in total_patterns:
        matches = re.findall(pattern, normalized, re.IGNORECASE)

        for value in matches:
            try:
                amount = float(value.replace(",", ""))

                if 1 <= amount <= 10_000_000:
                    candidates.append(amount)

            except ValueError:
                continue

    if candidates:
        return max(candidates)

    # ---------------------------------------------------------
    # 2. Generic amount patterns
    # ---------------------------------------------------------

    amount_patterns = [
        r"(?:amount|amt|payable|paid)"
        r"\s*[:=\-]?\s*(?:INR|Rs)?\s*"
        r"([0-9][0-9,]*(?:\.[0-9]{1,2})?)",

        r"(?:INR|Rs)\s*"
        r"([0-9][0-9,]*(?:\.[0-9]{1,2})?)",
    ]

    for pattern in amount_patterns:

        matches = re.findall(
            pattern,
            normalized,
            re.IGNORECASE,
        )

        for value in matches:
            try:
                amount = float(value.replace(",", ""))

                if 1 <= amount <= 10_000_000:
                    return amount

            except ValueError:
                continue

    # ---------------------------------------------------------
    # 3. Last-resort numeric extraction
    # ---------------------------------------------------------

    numbers = re.findall(
        r"\b\d{1,7}(?:,\d{3})*(?:\.\d{1,2})?\b",
        normalized,
    )

    values = []

    for value in numbers:
        try:
            amount = float(value.replace(",", ""))

            # Ignore extremely large numbers such as phone numbers
            # and many invoice/reference IDs.
            if 1 <= amount <= 100_000:
                values.append(amount)

        except ValueError:
            continue

    return max(values) if values else None


def extract_date(text):
    """Extract a date from receipt/SMS text."""

    patterns = [
        r"\b(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})\b",

        r"\b(\d{1,2}[- ]"
        r"(?:JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)"
        r"[A-Z]*[- ]\d{2,4})\b",
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE,
        )

        if match:

            raw = match.group(1).replace(" ", "-")

            formats = [
                "%d-%m-%Y",
                "%d/%m/%Y",
                "%d-%m-%y",
                "%d/%m/%y",
                "%d-%b-%Y",
                "%d-%b-%y",
            ]

            for fmt in formats:

                try:
                    parsed = pd.to_datetime(
                        raw,
                        format=fmt,
                    )

                    return str(parsed.date())

                except (ValueError, TypeError):
                    continue

    return str(date.today())


def guess_merchant(text):
    """Try to identify the merchant from OCR text."""

    lines = [
        re.sub(r"\s+", " ", line).strip()
        for line in str(text).splitlines()
        if line.strip()
    ]

    bad_words = [
        "invoice",
        "receipt",
        "tax",
        "total",
        "amount",
        "date",
        "thank",
        "gst",
        "phone",
        "address",
        "cashier",
        "customer",
        "bill",
    ]

    for line in lines[:15]:

        low = line.lower()

        if (
            len(line) >= 3
            and not any(word in low for word in bad_words)
            and not re.search(r"\d{4,}", line)
        ):
            return line[:80]

    return "Unknown"


def parse_sms(text):
    """Parse a bank/UPI transaction SMS."""

    text = str(text)

    amount = extract_amount(text)

    transaction_date = extract_date(text)

    merchant = "Unknown"

    # Common bank SMS patterns:
    # "at AMAZON"
    # "to AMAZON"
    # "merchant: AMAZON"

    match = re.search(
        r"\b(?:at|to|merchant[:\-])\s*"
        r"([A-Za-z0-9&._ -]{2,60})",
        text,
        re.IGNORECASE,
    )

    if match:

        merchant = match.group(1).strip(
            " .,-"
        )

    category = categorize(
        text + " " + merchant
    )

    return {
        "merchant": merchant,
        "amount": amount,
        "date": transaction_date,
        "category": category,
        "raw_text": text,
    }


def parse_csv(file):
    """Import transactions from a CSV file."""

    raw = pd.read_csv(file)

    columns = {
        column.lower().strip(): column
        for column in raw.columns
    }

    def find(names):

        for name in names:

            for low, original in columns.items():

                if name in low:
                    return original

        return None

    date_col = find(
        [
            "date",
            "transaction date",
            "txn date",
        ]
    )

    amount_col = find(
        [
            "amount",
            "debit",
            "withdrawal",
            "spent",
            "value",
        ]
    )

    merchant_col = find(
        [
            "merchant",
            "description",
            "narration",
            "details",
            "particular",
        ]
    )

    category_col = find(
        [
            "category",
            "type",
        ]
    )

    payment_col = find(
        [
            "payment",
            "mode",
            "method",
        ]
    )

    if not date_col or not amount_col:

        raise ValueError(
            "CSV needs at least a date column "
            "and an amount/debit/spent column."
        )

    out = pd.DataFrame()

    out["date"] = (
        pd.to_datetime(
            raw[date_col],
            errors="coerce",
        )
        .dt.date
        .astype(str)
    )

    out["amount"] = (
        pd.to_numeric(
            raw[amount_col]
            .astype(str)
            .str.replace(",", ""),
            errors="coerce",
        )
        .abs()
    )

    if merchant_col:
        out["merchant"] = (
            raw[merchant_col]
            .fillna("Unknown")
            .astype(str)
        )
    else:
        out["merchant"] = "Unknown"

    if category_col:

        out["category"] = (
            raw[category_col]
            .fillna("")
            .astype(str)
        )

    else:

        out["category"] = (
            out["merchant"]
            .map(categorize)
        )

    out["category"] = out.apply(
        lambda row:
            row["category"]
            if row["category"] in CATEGORIES
            else categorize(row["merchant"]),
        axis=1,
    )

    if payment_col:

        out["payment_method"] = (
            raw[payment_col]
            .fillna("Other")
            .astype(str)
        )

    else:

        out["payment_method"] = "Other"

    out["note"] = "CSV import"

    return out.dropna(
        subset=[
            "amount",
            "date",
        ]
    )


def _run_paddleocr(image_path):
    """Run PaddleOCR and return extracted text."""

    from paddleocr import PaddleOCR

    ocr = PaddleOCR(
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
    )

    results = ocr.predict(image_path)

    parts = []

    for result in results:

        data = getattr(
            result,
            "json",
            None,
        )

        if callable(data):

            try:

                payload = data()

                if isinstance(payload, dict):

                    result_data = payload.get(
                        "res",
                        payload,
                    )

                    if isinstance(result_data, dict):

                        texts = result_data.get(
                            "rec_texts",
                            [],
                        )

                        parts.extend(
                            str(x)
                            for x in texts
                        )

            except Exception:
                pass

        if not parts:

            text = getattr(
                result,
                "text",
                None,
            )

            if text:
                parts.append(str(text))

    return "\n".join(parts)


def _run_tesseract(image_bytes):
    """Fallback OCR using Tesseract."""

    from PIL import Image
    import pytesseract

    image = Image.open(
        io.BytesIO(image_bytes)
    )

    return pytesseract.image_to_string(
        image
    )


def parse_receipt(
    image_bytes,
    filename="receipt.jpg",
):
    """
    Complete receipt processing pipeline.

    1. OCR
    2. Merchant extraction
    3. Amount extraction
    4. Date extraction
    5. Category prediction
    """

    raw = ""

    # ---------------------------------------------------------
    # Try PaddleOCR first
    # ---------------------------------------------------------

    try:

        extension = (
            os.path.splitext(filename)[1]
            or ".jpg"
        )

        with tempfile.NamedTemporaryFile(
            suffix=extension,
            delete=False,
        ) as temp:

            temp.write(image_bytes)

            image_path = temp.name

        try:

            raw = _run_paddleocr(
                image_path
            )

        finally:

            if os.path.exists(image_path):
                os.unlink(image_path)

    except Exception:

        # -----------------------------------------------------
        # Fallback to Tesseract
        # -----------------------------------------------------

        try:

            raw = _run_tesseract(
                image_bytes
            )

        except Exception as error:

            raw = (
                "OCR unavailable.\n"
                "Install PaddleOCR or Tesseract.\n\n"
                f"Error: {error}"
            )

    # ---------------------------------------------------------
    # Extract transaction information
    # ---------------------------------------------------------

    amount = extract_amount(raw)

    transaction_date = extract_date(raw)

    merchant = guess_merchant(raw)

    category = categorize(
        raw + " " + merchant
    )

    return {
        "merchant": merchant,
        "amount": amount,
        "date": transaction_date,
        "category": category,
        "raw_text": raw,
    }