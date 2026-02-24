# NAP Consistency Checker for GBP

This project helps compare NAP (Name, Address, Phone) data between a Google Business Profile (GBP) export and website data to ensure consistency.

Quick start

1. Create a Python environment and install dependencies:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r "F:/Work History/Python-SEO-Projects/NAP Consistency Checker/requirements.txt"
```

2. Run the Streamlit app:

```bash
streamlit run "F:/Work History/Python-SEO-Projects/NAP Consistency Checker/app.py"
```

Usage

- Upload a GBP CSV (suggested columns: `place_id,name,street,city,state,postal_code,phone,website`).
- Optionally upload a Website CSV (matching rows by `place_id` or `name`) or enter a single website `URL` to fetch and compare.
- Adjust threshold and download results.

Notes and next steps

- The app extracts structured data (JSON-LD) where available and falls back to simple heuristics.
- You can extend `nap_checker/core.py` to integrate the Google Business Profile API if you have credentials.
