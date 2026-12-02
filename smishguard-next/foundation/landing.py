"""Interpret supplied reports and HTML without executing scripts or visiting pages."""
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from .url_tools import inspect_url


def _obj(value):
    return value if isinstance(value, dict) else {}


def analyze_report(report):
    report = _obj(report)
    task, page = _obj(report.get("task")), _obj(report.get("page"))
    verdicts = _obj(report.get("verdicts"))
    # Support current urlscan responses and older overall-verdict fixtures.
    verdict = _obj(verdicts.get("overall")) or _obj(verdicts.get("urlscan"))
    score = verdict.get("score")
    numeric = isinstance(score, (int, float)) and not isinstance(score, bool)
    risk = "unknown"
    if verdict.get("malicious") is True:
        risk = "malicious"
    elif numeric and score > 0:
        risk = "suspicious"
    elif verdict.get("malicious") is False or (numeric and score < 0):
        risk = "no_known_threat_detected"
    categories = verdict.get("categories", [])
    return {"original_url": task.get("url"), "final_url": page.get("url"),
            "page_title": page.get("title"), "landing_domain": page.get("domain"),
            "risk": risk, "provider_score": score if numeric else None,
            "categories": categories if isinstance(categories, list) else [],
            "note": "Provider evidence is not a guarantee of safety."}


def analyze_html(html, page_url):
    soup = BeautifulSoup(html, "html.parser")
    inputs = soup.find_all("input")
    password_count = sum(str(i.get("type", "")).lower() == "password" for i in inputs)
    otp_count = sum("one-time-code" in str(i.get("autocomplete", "")).lower() for i in inputs)
    card_count = sum(str(i.get("autocomplete", "")).lower().startswith("cc-") for i in inputs)
    page_domain = inspect_url(page_url).get("registered_domain", "")
    cross = []
    for form in soup.find_all("form"):
        target = urljoin(page_url, form.get("action", ""))
        target_domain = inspect_url(target).get("registered_domain", "")
        if target_domain and page_domain and target_domain != page_domain:
            cross.append(target)
    terms = [t for t in ["verify immediately", "account suspended", "urgent action required",
                         "confirm your identity"] if t in soup.get_text(" ", strip=True).lower()]
    findings = []
    if password_count:
        findings.append("Page contains password input fields")
    if otp_count:
        findings.append("Page contains one-time-code input fields")
    if card_count:
        findings.append("Page contains payment-card input fields")
    if cross:
        findings.append("A form submits to a different registered domain")
    if terms:
        findings.append("Urgency or account-threat language appears in the page")
    return {"page_url": page_url, "page_title": soup.title.get_text(strip=True) if soup.title else "",
            "password_field_count": password_count, "otp_field_count": otp_count,
            "card_field_count": card_count, "form_count": len(soup.find_all("form")),
            "cross_domain_forms": cross, "urgency_terms": terms, "findings": findings,
            "requires_review": bool(findings),
            "note": "These features also occur on legitimate websites."}
