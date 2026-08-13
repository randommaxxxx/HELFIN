# HELFIN 💰

A working AI-powered personal finance dashboard built with Python + Streamlit.

## Features

- Local SQLite transaction database
- Manual expense entry
- Receipt OCR (PaddleOCR when installed, otherwise Tesseract)
- SMS transaction extraction
- CSV bank statement import
- Automatic expense categorization
- Monthly spending dashboard
- Budget tracking
- Financial health score
- Anomaly detection
- Recurring expense detection
- Next-month spending forecast
- Savings opportunities
- AI financial advisor with optional OpenAI API
- Transaction deletion and local persistence

## 1. Install

Create a virtual environment:

### Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### macOS/Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 2. Run

```bash
streamlit run app.py
```

The browser will open the app.

## 3. Optional AI advisor

Copy `.env.example` to `.env` and set:

```text
OPENAI_API_KEY=your_key
OPENAI_MODEL=gpt-4.1-mini
```

If no key is supplied, the app still works using local analytics.

## 4. Receipt OCR

The app first tries PaddleOCR. Current PaddleOCR documentation supports local Python OCR integration, while its official hosted API is a separate option. If PaddleOCR is not installed, the app falls back to pytesseract.

For a simple local setup, install Tesseract separately and make sure its executable is on PATH.

For PaddleOCR, follow the current official installation instructions for your operating system and hardware.

## CSV format

The importer recognizes common column names. A simple file can look like:

```csv
date,merchant,amount,category,payment_method
2026-08-01,Amazon,1250,Shopping,UPI
2026-08-02,Uber,350,Transport,UPI
2026-08-03,Restaurant,850,Food,Card
```

## Privacy

The default app stores transactions locally in `data/finsight.db`. It does not connect to a bank.

If you enable the OpenAI integration, transaction data sent for an advisor request is sent to the configured API provider. Review your provider's terms and privacy settings before using real financial data.

## Important

This project is a budgeting/analytics tool, not regulated financial advice. Always verify important financial decisions.
