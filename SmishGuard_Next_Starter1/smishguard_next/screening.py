"""Bounded URL extraction and consent-controlled remote destination evidence.

Network requests are sent exclusively to the fixed urlscan.io API origin.
No target links are visited on this computer. Offline and demo modes are local.
"""
from __future__ import annotations

import json
import os
import re
import time
import uuid
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import urlsplit

import requests

from foundation.landing import analyze_html, analyze_report
from foundation.url_tools import inspect_url, validate_submission_url, is_likely_bare_url
from .references import ReferenceStore, reference_status

ROOT = Path(__file__).resolve().parents[1]
API = "https://urlscan.io"
MAX_LINKS = 5
MAX_REMOTE_SCANS = 3
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
MAX_MESSAGE_LENGTH = 20000
# Match spans before deobfuscation to preserve the original message evidence.
_DOT = r"(?:\.|\[\.\]|\(\.\))"
_LINK = re.compile(
    r"(?:https?|hxxps?)://[^\s<>]+|(?<![\w@.-])www" + _DOT + r"[^\s<>]+|"
    r"(?<![\w@.-])(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?" + _DOT + r")+[a-z]{2,63}(?:[/?#][^\s<>]*)?", re.I)
_ZERO_WIDTH = {"\u200b", "\u200c", "\u200d", "\ufeff", "\u2060"}
DEMO_OFFICIAL = "demo-bank.example.invalid"
DEMO_PHISH = "bank-verify.example.invalid"


def extract_links(text, *, _limit=MAX_LINKS):
    if not isinstance(text, str) or len(text) > MAX_MESSAGE_LENGTH:
        raise ValueError("Message must be a string of at most 20,000 characters")
    stripped, positions = [], []
    for i, c in enumerate(text):
        if c not in _ZERO_WIDTH:
            stripped.append(c)
            positions.append(i)
    searchable = "".join(stripped)
    found, seen = [], set()
    for match in _LINK.finditer(searchable):
        cleaned = match.group(0).rstrip(".,!?;:)\"'")
        end = match.start() + len(cleaned)
        original = text[positions[match.start()]:positions[end - 1] + 1]
        normalized = cleaned.replace("[.]", ".").replace("(.)", ".")
        normalized = re.sub(r"^hxxp", "http", normalized, flags=re.I)
        if not normalized.lower().startswith(("http://", "https://")):
            # Do not salvage a domain suffix from inside an obfuscated email.
            preceding_token = re.search(r"[^\s<>]*$", searchable[:match.start()]).group(0)
            if "@" in preceding_token:
                continue
            if not is_likely_bare_url(normalized):
                continue
            normalized = "http://" + normalized
        if len(normalized) > 2048 or normalized in seen:
            continue
        seen.add(normalized)
        found.append({"original": original, "normalized": normalized,
                      "obfuscated": cleaned != original or bool(re.search(r"hxxp|\[\.\]|\(\.\)", cleaned, re.I))})
        if _limit is not None and len(found) >= _limit:
            break
    return found


def _unknown(status, message, **extra):
    return {"status": status, "risk": "unknown", "message": message, **extra}


def _bounded(response, deadline):
    data = bytearray()
    for chunk in response.iter_content(65536):
        if time.monotonic() >= deadline:
            raise TimeoutError("Scan deadline reached")
        data.extend(chunk)
        if len(data) > MAX_RESPONSE_BYTES:
            raise ValueError("Provider response exceeds 2 MiB")
    return bytes(data)


def _remaining(deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("Scan deadline reached")
    return (min(5.0, remaining), min(10.0, remaining))


def remote_scan(url, *, consent=False, visibility="private", api_key=None,
                budget_seconds=45.0, poll_interval=3.0):
    """Bounded provider-only scan. Receives complete URLs, including tokens.

    The key is passed per request and is never copied into process environment.
    A valid scan ID produces a reusable report URL if capture is still pending.
    """
    if not consent:
        return _unknown("skipped", "URL sharing consent was not given; nothing was submitted.")
    validation = validate_submission_url(url)
    if not validation["allowed"]:
        return _unknown("blocked", validation["reason"])
    if visibility not in ("private", "unlisted"):
        return _unknown("blocked", "Use private or unlisted visibility; unlisted is not private.")
    key = api_key or os.getenv("URLSCAN_API_KEY", "")
    if not key:
        return _unknown("unavailable", "URLSCAN_API_KEY is not configured; destination remains unknown.")
    deadline = time.monotonic() + max(.1, min(float(budget_seconds), 60.0))
    headers = {"API-Key": key, "Accept": "application/json"}
    scan_id = None
    report_url = None
    try:
        with requests.post(f"{API}/api/v1/scan/", headers=headers,
                           json={"url": url, "visibility": visibility},
                           timeout=_remaining(deadline), stream=True, allow_redirects=False) as response:
            if response.status_code == 429:
                return _unknown("quota_exceeded", "Provider quota reached; retry later.")
            if response.status_code not in (200, 201):
                return _unknown("error", f"Provider submission HTTP {response.status_code}.")
            submission = json.loads(_bounded(response, deadline).decode("utf-8-sig"))
        if not isinstance(submission, dict):
            raise ValueError("Malformed submission")
        scan_id = str(uuid.UUID(str(submission.get("uuid"))))
        report_url = f"{API}/result/{scan_id}/"
        while time.monotonic() < deadline:
            wait = min(max(0, poll_interval), max(0, deadline - time.monotonic()))
            if wait:
                time.sleep(wait)
            with requests.get(f"{API}/api/v1/result/{scan_id}/", headers=headers,
                              timeout=_remaining(deadline), stream=True, allow_redirects=False) as response:
                if response.status_code == 404:
                    continue
                if response.status_code == 429:
                    return _unknown("quota_exceeded", "Provider quota reached while polling.", scan_id=scan_id, report_url=report_url)
                if response.status_code != 200:
                    return _unknown("error", f"Provider result HTTP {response.status_code}.", scan_id=scan_id, report_url=report_url)
                report = json.loads(_bounded(response, deadline).decode("utf-8-sig"))
            if not isinstance(report, dict):
                raise ValueError("Malformed report")
            result = {"status": "success", "synthetic": False,
                      "scan_id": scan_id, "report_url": report_url,
                      **analyze_report(report)}
            if result["risk"] == "malicious":
                result["risk"] = "high_risk"
            # Extract redirect evidence only from provider data, never follow it.
            result["redirects"] = _redirect_evidence(report)
            result["capture"] = _capture(scan_id, headers, deadline, result.get("final_url") or url)
            return result
    except TimeoutError:
        return _unknown("pending" if scan_id else "timeout", "Scan deadline reached; destination remains unverified.", scan_id=scan_id, report_url=report_url)
    except requests.RequestException:
        return _unknown("error", "Provider network request failed; destination remains unverified.", scan_id=scan_id, report_url=report_url)
    except (ValueError, TypeError, KeyError, UnicodeError):
        return _unknown("error", "Provider returned an invalid or oversized response.", scan_id=scan_id, report_url=report_url)
    return _unknown("pending", "Scan is pending; inspect the provider report later.", scan_id=scan_id, report_url=report_url)


def _capture(scan_id, headers, deadline, page_url):
    try:
        with requests.get(f"{API}/dom/{scan_id}/", headers=headers, timeout=_remaining(deadline),
                          stream=True, allow_redirects=False) as response:
            if response.status_code != 200:
                return {"status": "unavailable", "message": f"DOM capture HTTP {response.status_code}."}
            html = _bounded(response, deadline).decode("utf-8-sig", errors="replace")
        return {"status": "success", "html": html, "analysis": analyze_html(html, page_url)}
    except (requests.RequestException, ValueError, TimeoutError):
        return {"status": "unavailable", "message": "DOM capture unavailable, oversized or beyond deadline."}


def _redirect_evidence(report):
    chains = []
    requests_data = report.get("data", {}).get("requests", []) if isinstance(report.get("data"), dict) else []
    if isinstance(requests_data, list):
        for item in requests_data[:200]:
            if not isinstance(item, dict):
                continue
            response = item.get("response", {})
            response = response if isinstance(response, dict) else {}
            nested = response.get("response", {})
            nested = nested if isinstance(nested, dict) else {}
            if response.get("type") == "Document" or item.get("type") == "Document":
                url = nested.get("url") or response.get("url")
                if isinstance(url, str) and url not in chains:
                    chains.append(url[:2048])
    return chains[:20]


def _demo_scan(url):
    host = (urlsplit(url).hostname or "").lower()
    if host not in (DEMO_OFFICIAL, DEMO_PHISH):
        return _unknown("skipped", "No synthetic fixture exists for this URL; no website was visited.")
    file = "reference_bank.html" if host == DEMO_OFFICIAL else "suspicious_bank.html"
    html = (ROOT / "fixtures" / file).read_text(encoding="utf-8")
    final_url = f"https://{host}/login"
    return {"status": "success", "risk": "no_known_threat_detected" if host == DEMO_OFFICIAL else "high_risk",
            "synthetic": True, "message": "SIMULATED fixture; not a real website scan.",
            "original_url": url, "final_url": final_url, "redirects": [url, final_url],
            "categories": [] if host == DEMO_OFFICIAL else ["SIMULATED credential phishing"],
            "capture": {"status": "success", "html": html, "analysis": analyze_html(html, final_url)}}


def screen_urls(text, *, mode="offline", consent=False, visibility="private", api_key=None,
                claimed_brand=None, reference_store=None):
    if mode not in ("offline", "demo", "remote"):
        raise ValueError("URL mode must be offline, demo or remote")
    store = reference_store or ReferenceStore()
    reference = store.lookup(claimed_brand)
    results = []
    scan_deadline = time.monotonic() + 45.0
    all_links = extract_links(text, _limit=None)
    truncated = len(all_links) > MAX_LINKS
    for i, link in enumerate(all_links[:MAX_LINKS]):
        url = link["normalized"]
        inspection = inspect_url(url)
        host = inspection.get("hostname", "")
        flags = list(inspection.get("flags", []))
        if truncated:
            flags.append(f"Only the first {MAX_LINKS} of {len(all_links)} detected links were screened; additional destinations remain uninspected.")
        brand_match = None
        if reference:
            status = reference_status(reference)
            if status in ("verified", "synthetic"):
                brand_match = any(host == d or host.endswith("." + d) for d in reference["domains"])
                if not brand_match:
                    flags.append("Destination is outside the curated domains for the claimed brand.")
        # Lookalike hints are lexical evidence, not trust decisions or proof of phishing.
        lookalike = _lookalike(host, claimed_brand, store)
        if lookalike:
            flags.append(lookalike)
        if link["obfuscated"]:
            flags.append("Link spelling is obfuscated; normalized for inspection without opening it.")
        if "xn--" in host:
            flags.append("Internationalized hostname uses punycode; review the displayed brand carefully.")
        if mode == "demo":
            scan = _demo_scan(url)
        elif mode == "remote" and i < MAX_REMOTE_SCANS and time.monotonic() < scan_deadline:
            scan = remote_scan(url, consent=consent, visibility=visibility, api_key=api_key, budget_seconds=max(.1, scan_deadline - time.monotonic()))
        elif mode == "remote":
            scan = _unknown("limit_reached", "Scan budget exhausted or maximum three remote URLs reached; this destination remains unknown.")
        else:
            scan = _unknown("offline", "Offline mode: destination was not visited or submitted.")
        risk = "suspicious" if flags else "unknown"
        if scan.get("risk") in ("high_risk", "suspicious"):
            risk = scan["risk"]
        elif not flags and scan.get("risk") == "no_known_threat_detected":
            risk = "no_known_threat_detected"
        results.append({"id": f"url_{i+1}", "url": url, "original": link["original"],
                        "obfuscated": link["obfuscated"], "domain": inspection.get("registered_domain", host),
                        "hostname": host, "flags": flags, "risk": risk,
                        "status": scan["status"], "scan": scan, "brand_match": brand_match,
                        "extraction_truncated": truncated, "detected_link_count": len(all_links),
                        "reference_status": reference_status(reference),
                        "note": "Sender history and lexical features do not establish destination safety."})
    return results


def _lookalike(host, claimed_brand, store):
    # Explicit common numeral substitutions. Keep this narrow to avoid generic fuzzy matches.
    labels = host.split(".")
    translated = labels[0].translate(str.maketrans({"0": "o", "1": "l", "3": "e", "5": "s"})) if labels else ""
    records = [store.lookup(claimed_brand)] if claimed_brand else store.records
    for record in records:
        if not record:
            continue
        for domain in record.get("domains", []):
            official_label = domain.split(".")[0]
            if host == domain or host.endswith("." + domain):
                continue
            if translated == official_label and labels[0] != official_label:
                return f"Possible lookalike spelling of {record['brand']}; this is a lexical hint."
            if claimed_brand and len(official_label) >= 5 and len(labels[0]) >= 5 and SequenceMatcher(None, labels[0], official_label).ratio() >= .85:
                return f"Hostname resembles {record['brand']} but differs from its configured domain; verify independently."
    return None
