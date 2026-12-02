"""Compare supplied HTML with independently curated references, without executing it.

Similarity describes appearance/structure evidence, never a probability of safety.
This module neither fetches pages nor submits forms or credentials.
"""
from __future__ import annotations

import json
import hashlib
import re
from collections import Counter
from datetime import datetime, timezone, timedelta
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
MAX_HTML_BYTES = 2 * 1024 * 1024
MAX_REFERENCE_AGE_DAYS = 90


def _host(url):
    try:
        return (urlsplit(url).hostname or "").lower().rstrip(".").encode("idna").decode("ascii")
    except (ValueError, UnicodeError, TypeError):
        return ""


def _matches(host, domains):
    return bool(host) and any(host == d or host.endswith("." + d) for d in domains)


def _date(value):
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            return None
        return parsed.astimezone(timezone.utc)
    except (ValueError, TypeError):
        return None


class ReferenceStore:
    """Read-only curated references. Message senders cannot add trust automatically."""

    def __init__(self, path=None):
        self.path = Path(path) if path is not None else ROOT / "fixtures/references.json"
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        records = payload.get("references", []) if isinstance(payload, dict) else payload
        if not isinstance(records, list):
            raise ValueError("Reference registry must contain a list")
        self.records = []
        for source in records:
            if not isinstance(source, dict) or not isinstance(source.get("brand"), str):
                raise ValueError("Malformed brand reference")
            record = dict(source)
            domains = record.get("domains", [])
            if not isinstance(domains, list) or not all(isinstance(x, str) for x in domains):
                raise ValueError("Reference domains must be strings")
            record["domains"] = [x.lower().rstrip(".").encode("idna").decode("ascii") for x in domains]
            html_path = record.get("reference_html_path")
            # Only local descendants of the registry directory are permitted.
            if html_path:
                candidate = (self.path.parent / html_path).resolve()
                try:
                    candidate.relative_to(self.path.parent.resolve())
                except ValueError:
                    raise ValueError("Reference HTML must stay inside the registry directory")
                record["reference_html_path"] = str(candidate)
            self.records.append(record)

    def lookup(self, brand):
        if not isinstance(brand, str) or not brand.strip():
            return None
        query = re.sub(r"[^a-z0-9]", "", brand.lower())
        for record in self.records:
            names = [record["brand"], *record.get("aliases", [])]
            if any(re.sub(r"[^a-z0-9]", "", str(n).lower()) == query for n in names):
                return dict(record)
        return None

    def list_brands(self):
        return [record["brand"] for record in self.records]


def reference_status(reference, *, now=None):
    if not reference:
        return "missing"
    if reference.get("synthetic"):
        return "synthetic"
    if reference.get("verified") is not True:
        return "unverified"
    verified_at = _date(reference.get("verified_at"))
    current = now or datetime.now(timezone.utc)
    if verified_at is None or verified_at > current + timedelta(minutes=5):
        return "unverified"
    if current - verified_at > timedelta(days=MAX_REFERENCE_AGE_DAYS):
        return "stale"
    return "verified"


def _features(html, page_url):
    soup = BeautifulSoup(html, "html.parser")
    fields = soup.find_all("input")
    sensitive = []
    for field in fields:
        name = " ".join(str(field.get(k, "")) for k in ("type", "name", "id", "placeholder", "autocomplete")).lower()
        if re.search(r"password|passwd|one-time-code|\botp\b|\bpin\b|cc-number|card.?number|cvv|cvc", name):
            sensitive.append(name[:150])
    forms = []
    for form in soup.find_all("form"):
        forms.append(urljoin(page_url, str(form.get("action", ""))))
    script_sources = [urljoin(page_url, str(s.get("src"))) for s in soup.find_all("script", src=True)]
    inline_scripts = "\n".join(s.get_text() for s in soup.find_all("script") if not s.get("src"))
    inline_hashes = sorted({hashlib.sha256(re.sub(r"\s+", " ", s.get_text()).strip().encode("utf-8")).hexdigest()
                            for s in soup.find_all("script") if not s.get("src") and s.get_text().strip()})
    # Static literals only. Does not claim execution or complete data-flow analysis.
    literal_calls = re.findall(r"(?:fetch|sendBeacon)\s*\(\s*[\"']([^\"']+)[\"']", inline_scripts)
    literal_calls += re.findall(r"\.open\s*\(\s*[\"'](?:GET|POST|PUT|PATCH)[\"']\s*,\s*[\"']([^\"']+)[\"']", inline_scripts, re.I)
    network_literals = [urljoin(page_url, u) for u in literal_calls]
    tag_counts = Counter(tag.name for tag in soup.find_all(True))
    for tag in soup(["script", "style"]):
        tag.decompose()
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True)).lower()
    words = set(re.findall(r"[a-z]{2,}", text))
    return {"text": text, "words": words, "tag_counts": tag_counts,
            "sensitive_fields": sensitive, "forms": forms,
            "script_sources": script_sources, "script_network_literals": network_literals,
            "inline_script_hashes": inline_hashes,
            "title": soup.title.get_text(strip=True) if soup.title else ""}


def compare_page(html, page_url, reference):
    status = reference_status(reference)
    result = {"status": "unavailable", "reference_status": status,
              "brand": reference.get("brand") if reference else None,
              "page_url": page_url, "synthetic": bool(reference and reference.get("synthetic")),
              "domain_match": None, "credential_collection": False,
              "content_similarity": None, "structure_similarity": None,
              "form_destinations": [], "script_destinations": [], "script_sources": [],
              "script_comparison": None,
              "findings": [], "risk": "unknown", "limitations": [
                  "Static HTML comparison; scripts are not executed and runtime traffic is not observed.",
                  "Similarity is not proof of legitimacy. Legitimate pages can vary by device, region or release.",
                  "Form actions and literal network calls do not establish complete credential data flow."]}
    if not isinstance(html, str) or len(html.encode("utf-8")) > MAX_HTML_BYTES:
        result["limitations"].append("HTML is missing or exceeds 2 MiB.")
        return result
    if not reference:
        result["limitations"].append("No independently curated reference is available for this brand.")
        return result
    domains = reference.get("domains", [])
    # Unverified/stale references can be inspected but cannot provide trusted-domain approval.
    trusted = status in ("verified", "synthetic")
    page_host = _host(page_url)
    domain_match = _matches(page_host, domains) if trusted else None
    current = _features(html, page_url)
    result.update(status="compared", domain_match=domain_match,
                  credential_collection=bool(current["sensitive_fields"]),
                  form_destinations=current["forms"],
                  script_destinations=current["script_network_literals"],
                  script_sources=current["script_sources"],
                  sensitive_fields=current["sensitive_fields"], page_title=current["title"])
    if status == "synthetic":
        result["limitations"].append("SIMULATED DemoBank reference; findings do not describe a real bank.")
    if not trusted:
        result["limitations"].append("Reference is unverified or stale; its domains cannot establish trust.")
    if trusted and not domain_match:
        result["findings"].append("Destination is outside the curated brand domains.")
    if trusted and current["sensitive_fields"]:
        outside_forms = [u for u in current["forms"] if not _matches(_host(u), domains)]
        outside_calls = [u for u in current["script_network_literals"] if not _matches(_host(u), domains)]
        if outside_forms:
            result["findings"].append("A page containing sensitive fields has a form action outside the curated brand domains.")
        if outside_calls:
            result["findings"].append("A page containing sensitive fields has a literal script request outside the curated brand domains.")
        if not domain_match:
            result["risk"] = "high_risk"
            result["findings"].append("Credential-taking page is hosted outside the claimed brand's curated domains.")
        elif outside_forms or outside_calls:
            result["risk"] = "suspicious"
    elif trusted and not domain_match:
        result["risk"] = "suspicious"
    reference_path = reference.get("reference_html_path")
    if reference_path:
        try:
            path = Path(reference_path)
            # compare_page also validates caller-supplied references. Registry descendants only.
            path.resolve().relative_to((ROOT / "fixtures").resolve())
            if path.stat().st_size > MAX_HTML_BYTES:
                raise ValueError("Reference too large")
            baseline = _features(path.read_text(encoding="utf-8"), reference.get("login_url", ""))
            current_sources, reference_sources = set(current["script_sources"]), set(baseline["script_sources"])
            current_hashes, reference_hashes = set(current["inline_script_hashes"]), set(baseline["inline_script_hashes"])
            hash_union = current_hashes | reference_hashes
            result["script_comparison"] = {
                "reference_sources": sorted(reference_sources),
                "current_sources": sorted(current_sources),
                "added_sources": sorted(current_sources - reference_sources),
                "removed_sources": sorted(reference_sources - current_sources),
                "reference_inline_hashes": sorted(reference_hashes),
                "current_inline_hashes": sorted(current_hashes),
                "inline_hash_overlap": round(len(current_hashes & reference_hashes) / len(hash_union), 4) if hash_union else None,
                "note": "Whitespace-normalized inline-script SHA-256 comparison and external source URL deltas only. Script changes do not imply a scam; identical scripts do not establish safety. External script contents are not fetched."}
            union = current["words"] | baseline["words"]
            result["content_similarity"] = round(len(current["words"] & baseline["words"]) / len(union), 4) if union else 0.0
            tags = set(current["tag_counts"]) | set(baseline["tag_counts"])
            total = sum(max(current["tag_counts"][k], baseline["tag_counts"][k]) for k in tags)
            result["structure_similarity"] = round(sum(min(current["tag_counts"][k], baseline["tag_counts"][k]) for k in tags) / total, 4) if total else 0.0
            if not domain_match and trusted and result["content_similarity"] >= .5:
                result["findings"].append("Page wording resembles the reference while its host is outside the curated brand domains.")
        except (OSError, UnicodeError, ValueError):
            result["limitations"].append("Reference HTML is unavailable or outside the permitted fixture directory.")
    else:
        result["limitations"].append("No reference HTML snapshot exists; only domain and supplied page features were compared.")
    return result


def compare_available_pages(urls, claimed_brand, reference_store=None):
    store = reference_store or ReferenceStore()
    reference = store.lookup(claimed_brand)
    comparisons = []
    for item in urls:
        scan = item.get("scan", {})
        capture = scan.get("capture", {})
        if capture.get("status") == "success" and isinstance(capture.get("html"), str):
            result = compare_page(capture["html"], scan.get("final_url") or item.get("url", ""), reference)
            result["url_id"] = item.get("id")
            comparisons.append(result)
    return comparisons
