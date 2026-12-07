
import re
import time
import os
import requests

from urllib.parse import urlsplit
from urlextract import URLExtract
from bs4 import BeautifulSoup

extractor = URLExtract()

URLSCAN_SUBMIT_URL = "https://urlscan.io/api/v1/scan/"


# 1. Extract potential URLs
def extract_url_candidates(message):

    text = re.sub(r'([!?;,])(?=\s|$)', r' \1', message)

    # Detect explicit HTTP and HTTPS URLs
    explicit_urls = re.findall(
        r'https?://[^\s<>"\']+',
        text,
        flags=re.IGNORECASE
    )

    # Detect URLs without an explicit protocol
    extracted_urls = extractor.find_urls(text)

    candidates = explicit_urls + extracted_urls

    cleaned_urls = [
        url.rstrip(".,!?;)")
        for url in candidates
    ]

    return list(dict.fromkeys(cleaned_urls))


# 2. Normalize the URL
def normalize_url(url):

    url = url.strip()

    if not url.lower().startswith(("http://", "https://")):
        url = "https://" + url

    return url


# 3. Configure API authentication
def get_headers(api_key=None):

    key = api_key or os.getenv("URLSCAN_API_KEY")

    if not key:
        raise ValueError("URLSCAN_API_KEY is not configured.")

    return {
        "API-Key": key,
        "Content-Type": "application/json"
    }


# 4. Submit URL for remote investigation
def submit_url(url, api_key=None):

    response = requests.post(
        URLSCAN_SUBMIT_URL,
        headers=get_headers(api_key),
        json={
            "url": normalize_url(url),
            "visibility": "private"
        },
        timeout=30
    )

    response.raise_for_status()

    return response.json()


# 5. Retrieve scan results
def get_scan_result(scan_id, api_key=None, timeout=180):

    endpoint = f"https://urlscan.io/api/v1/result/{scan_id}/"

    start = time.monotonic()

    time.sleep(30)

    while time.monotonic() - start < timeout:

        response = requests.get(
            endpoint,
            headers=get_headers(api_key),
            timeout=15
        )

        if response.status_code == 200:
            return response.json()

        if response.status_code == 404:
            time.sleep(5)
        else:
            response.raise_for_status()

    raise TimeoutError("Scan result unavailable")


# 6. Retrieve rendered HTML
def get_website_html(scan_id, api_key=None):

    response = requests.get(
        f"https://urlscan.io/dom/{scan_id}/",
        headers=get_headers(api_key),
        timeout=30
    )

    response.raise_for_status()

    return response.text


# 7. Extract structured website content
def analyze_html(html):

    soup = BeautifulSoup(html, "html.parser")

    title = soup.title.get_text(strip=True) if soup.title else ""

    description_tag = soup.find(
        "meta", attrs={"name": "description"}
    )

    description = (
        description_tag.get("content", "")
        if description_tag else ""
    )

    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    return {
        "title": title,

        "description": description,

        "headings": [
            tag.get_text(" ", strip=True)
            for tag in soup.find_all(["h1", "h2", "h3"])
        ],

        "paragraphs": [
            tag.get_text(" ", strip=True)
            for tag in soup.find_all("p")
        ],

        "buttons": [
            tag.get_text(" ", strip=True)
            for tag in soup.find_all("button")
        ],

        "input_fields": [
            {
                "name": tag.get("name"),
                "type": tag.get("type", "text"),
                "placeholder": tag.get("placeholder")
            }
            for tag in soup.find_all("input")
        ],

        "form_count": len(soup.find_all("form")),

        "full_text": soup.get_text(" ", strip=True)
    }


# 8. Complete investigation of a single URL
def investigate_url(candidate, api_key=None):

    evidence = {
        "candidate": candidate,
        "normalized_url": normalize_url(candidate),
        "status": "pending",
        "scan_id": None,
        "page": {},
        "network": {},
        "security": {},
        "content": None,
        "error": None
    }

    stage = "submission"

    try:

        scan = submit_url(candidate, api_key)

        evidence["scan_id"] = scan["uuid"]

        stage = "result_retrieval"

        result = get_scan_result(scan["uuid"], api_key)

        page = result.get("page", {})
        data = result.get("data", {})
        stats = result.get("stats", {})
        verdict = result.get("verdicts", {}).get("overall", {})

        evidence["page"] = {
            "final_url": page.get("url"),
            "domain": page.get("domain"),
            "title": page.get("title"),
            "http_status": page.get("status"),
            "domain_age_days": page.get("domainAgeDays"),
            "ip_address": page.get("ip"),
            "mime_type": page.get("mimeType")
        }

        evidence["network"] = {
            "redirects": data.get("redirects"),
            "domains": result.get("lists", {}).get("domains"),
            "secure_percentage": stats.get("securePercentage")
        }

        evidence["security"] = {
            "malicious": verdict.get("malicious"),
            "score": verdict.get("score"),
            "categories": verdict.get("categories"),
            "has_verdicts": verdict.get("hasVerdicts")
        }

        http_status = str(page.get("status", ""))

        if not http_status.startswith("2"):

            evidence["status"] = "page_unavailable"

            return evidence

        stage = "html_retrieval"

        html = get_website_html(scan["uuid"], api_key)

        stage = "html_analysis"

        evidence["content"] = analyze_html(html)

        evidence["status"] = "completed"

    except Exception as error:

        evidence["status"] = "inconclusive"

        evidence["error"] = {
            "stage": stage,
            "type": type(error).__name__,
            "message": str(error)
        }

        if isinstance(error, requests.HTTPError):

            if error.response is not None:

                evidence["error"]["status_code"] = (
                    error.response.status_code
                )

                evidence["error"]["response"] = (
                    error.response.text[:1000]
                )

    return evidence


# 9. Investigate all URLs in an SMS
def investigate_message(message, api_key=None):

    candidates = extract_url_candidates(message)

    return {
        "original_message": message,
        "url_candidates": candidates,
        "url_count": len(candidates),
        "investigations": [
            investigate_url(url, api_key)
            for url in candidates
        ]
    }
