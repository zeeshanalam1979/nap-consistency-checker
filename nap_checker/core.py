from typing import Dict, Optional, Any
import re
import json
import requests
from bs4 import BeautifulSoup
from rapidfuzz import fuzz

ABBREVIATIONS = {
    r"\bste?\.?\b": "suite",
    r"\bst\.?\b": "street",
    r"\brd\.?\b": "road",
    r"\bave\.?\b": "avenue",
    r"\bblvd\.?\b": "boulevard",
    r"\bdr\.?\b": "drive",
    r"\bct\.?\b": "court",
    r"\bpl\.?\b": "place",
    r"\bnb\.?\b": "number",
}

def normalize_text(s: Optional[str]) -> str:
    if not s:
        return ""
    s = s.lower().strip()
    s = re.sub(r"[\n\r\t]+", " ", s)
    s = re.sub(r"[\.,;:]", "", s)
    for pat, repl in ABBREVIATIONS.items():
        s = re.sub(pat, repl, s)
    s = re.sub(r"\s+", " ", s)
    return s

def normalize_phone(s: Optional[str]) -> str:
    if not s:
        return ""
    digits = re.sub(r"[^0-9+]", "", s)
    return digits

def extract_jsonld(html: str) -> Optional[Dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    scripts = soup.find_all("script", type="application/ld+json")
    for script in scripts:
        try:
            data = json.loads(script.string or "{}")
        except Exception:
            continue
        # data can be a list or dict
        if isinstance(data, list):
            for item in data:
                if item and isinstance(item, dict) and ("LocalBusiness" in json.dumps(item) or item.get("@type") in ("LocalBusiness", "Organization", "Store")):
                    return item
        elif isinstance(data, dict):
            return data
    return None

def parse_website(url: str, timeout: int = 10) -> Dict[str, str]:
    """Fetch URL and try to extract `name`, `street`, `city`, `state`, `postal_code`, `phone`, `website` from JSON-LD or simple meta tags."""
    result = {"name": "", "street": "", "city": "", "state": "", "postal_code": "", "phone": "", "website": url}
    try:
        resp = requests.get(url, timeout=timeout, headers={"User-Agent": "nap-checker/1.0"})
        html = resp.text
    except Exception:
        return result

    jsonld = extract_jsonld(html)
    if jsonld:
        name = jsonld.get("name") or jsonld.get("@type")
        result["name"] = normalize_text(name)
        addr = jsonld.get("address") or jsonld.get("postalAddress")
        if isinstance(addr, dict):
            result["street"] = normalize_text(addr.get("streetAddress") or addr.get("street"))
            result["city"] = normalize_text(addr.get("addressLocality") or addr.get("city"))
            result["state"] = normalize_text(addr.get("addressRegion") or addr.get("state"))
            result["postal_code"] = normalize_text(addr.get("postalCode") or addr.get("zipCode") or addr.get("postcode"))
        # telephone
        tel = jsonld.get("telephone") or jsonld.get("contactPoint", {}).get("telephone") if isinstance(jsonld.get("contactPoint"), dict) else None
        result["phone"] = normalize_phone(tel)
        return result

    # fallback: try to scrape common meta tags
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.string if soup.title else ""
    result["name"] = normalize_text(title)
    # try to find phone-like strings
    text = soup.get_text(separator=" ")
    phone_match = re.search(r"(\+?\d[\d\s().-]{6,}\d)", text)
    if phone_match:
        result["phone"] = normalize_phone(phone_match.group(1))
    # address heuristics are hard; leave blank if not found
    return result

def compare_values(a: str, b: str) -> int:
    a_n = normalize_text(a)
    b_n = normalize_text(b)
    if not a_n and not b_n:
        return 100
    if not a_n or not b_n:
        return 0
    # token_sort_ratio handles reordering well
    return fuzz.token_sort_ratio(a_n, b_n)

def compare_phone(a: str, b: str) -> int:
    return 100 if normalize_phone(a) and normalize_phone(b) and normalize_phone(a).endswith(normalize_phone(b)) else (0 if (not a and not b) else (50 if (normalize_phone(a) and normalize_phone(b)) else 0))

def compare_records(gbp: Dict[str, str], site: Dict[str, str], thresholds: Dict[str, int] = None) -> Dict[str, Any]:
    if thresholds is None:
        thresholds = {"name": 85, "street": 85, "city": 90, "state": 90, "postal_code": 95, "phone": 90, "website": 95}
    fields = ["name", "street", "city", "state", "postal_code", "phone", "website"]
    report = {}
    pass_all = True
    for f in fields:
        a = gbp.get(f, "")
        b = site.get(f, "")
        if f == "phone":
            score = compare_phone(a, b)
        else:
            score = compare_values(a, b)
        ok = score >= thresholds.get(f, 90)
        report[f] = {"gbp": a, "site": b, "score": int(score), "pass": bool(ok), "threshold": thresholds.get(f, 90)}
        if not ok:
            pass_all = False
    report["overall_pass"] = pass_all
    return report

if __name__ == "__main__":
    # tiny self-check
    gbp = {"name": "Joe's Plumbing", "street": "123 Main St.", "city": "Anytown", "state": "CA", "postal_code": "90210", "phone": "(555) 123-4567", "website": "https://example.com"}
    site = parse_website("https://example.com")
    print(compare_records(gbp, site))
