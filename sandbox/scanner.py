
# sandbox/scanner.py

import os
import time
import ipaddress
from urllib.parse import urlsplit

import requests
from dotenv import load_dotenv

from sandbox.page_evidence import inspect_markup
from sandbox.report_analyzer import analyze_scan_report


load_dotenv()

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

URLSCAN_API_KEY = os.getenv("URLSCAN_API_KEY", "")

URLSCAN_SUBMIT_URL = "https://urlscan.io/api/v1/scan/"
URLSCAN_RESULT_URL = "https://urlscan.io/api/v1/result/{scan_id}/"

MAX_POLL_ATTEMPTS = 24
POLL_INTERVAL = 5
REQUEST_TIMEOUT = 15

SUSPICIOUS_TLDS = {
    "xyz", "top", "live", "site", "online",
    "ru", "cn", "vip", "club", "buzz", "work"
}

SUSPICIOUS_KEYWORDS = {
    "verify", "login", "secure", "update",
    "account", "banking", "wallet", "support"
}

BRAND_KEYWORDS = {
    "usps", "fedex", "ups", "chase",
    "wellsfargo", "bofa", "paypal",
    "apple", "netflix"
}


# --------------------------------------------------
# 1. STATIC DOMAIN ANALYSIS
# --------------------------------------------------

def analyze_domain_heuristics(hostname: str) -> dict:
    labels = hostname.lower().rstrip(".").split(".")
    tld = labels[-1]
    domain = ".".join(labels[:-1])
    subdomain = ".".join(labels[:-2])
    red_flags = []

    # Check potentially suspicious TLDs
    if tld in SUSPICIOUS_TLDS:
        red_flags.append(
            f"Potentially suspicious TLD: .{tld}"
        )

    # Check for brand names appearing in subdomains
    registered_name = labels[-2] if len(labels) >= 2 else ""

    for brand in BRAND_KEYWORDS:
        if (
            brand in subdomain
            and brand not in registered_name
        ):
            red_flags.append(
                f"Possible brand impersonation: {brand}"
            )

    # Check security-related keywords
    for keyword in SUSPICIOUS_KEYWORDS:
        if keyword in domain:
            red_flags.append(
                f"Security-related domain keyword: {keyword}"
            )

    if len(red_flags) >= 2:
        risk_level = "High"
    elif len(red_flags) == 1:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    return {
        "risk_level": risk_level,
        "flags": red_flags,
        "flag_count": len(red_flags),
        "method": "static_heuristics"
    }


# --------------------------------------------------
# 2. PRE-SUBMISSION URL CHECKS
# --------------------------------------------------

def check_submission_url(target_url: str) -> dict:
    """
    Perform preliminary checks before sharing a
    URL with a remote scanning provider.

    No request is made to the target website.
    """

    if not isinstance(target_url, str):
        return {
            "allowed": False,
            "reason": "URL must be a string"
        }

    target_url = target_url.strip()

    if not target_url or len(target_url) > 2048:
        return {
            "allowed": False,
            "reason": "Invalid URL length"
        }

    try:
        parsed = urlsplit(target_url)

        if parsed.scheme.lower() not in {
            "http", "https"
        }:
            return {
                "allowed": False,
                "reason": "Only HTTP/HTTPS URLs allowed"
            }

        hostname = parsed.hostname

        if not hostname:
            return {
                "allowed": False,
                "reason": "Missing hostname"
            }

        if parsed.username or parsed.password:
            return {
                "allowed": False,
                "reason": "Embedded credentials blocked"
            }

        if parsed.port not in (None, 80, 443):
            return {
                "allowed": False,
                "reason": "Unsupported port"
            }

        hostname = hostname.lower().rstrip(".")

        if hostname == "localhost" or hostname.endswith(
            ".localhost"
        ):
            return {
                "allowed": False,
                "reason": "Local destinations blocked"
            }

        try:
            address = ipaddress.ip_address(hostname)

            if not address.is_global:
                return {
                    "allowed": False,
                    "reason": "Non-public IP blocked"
                }

        except ValueError:
            # The hostname is a DNS name, not an IP.
            # Reject internal-style hostnames.
            if (
                "." not in hostname
                or hostname.endswith(
                    (".local", ".internal", ".test")
                )
            ):
                return {
                    "allowed": False,
                    "reason": "Internal hostname blocked"
                }

        return {
            "allowed": True,
            "reason": "Preliminary checks passed"
        }

    except (ValueError, UnicodeError) as exc:
        return {
            "allowed": False,
            "reason": f"Invalid URL: {exc}"
        }


# --------------------------------------------------
# 3. REMOTE SANDBOX SCANNING
# --------------------------------------------------

def read_snapshot(scan_id: str) -> dict:
    endpoint = f"https://urlscan.io/dom/{scan_id}/"
    limit = 2 * 1024 * 1024
    try:
        with requests.get(endpoint, headers={"API-Key": URLSCAN_API_KEY},
                          timeout=REQUEST_TIMEOUT, stream=True, allow_redirects=False) as response:
            if response.status_code != 200:
                return {"message": f"Page capture unavailable (HTTP {response.status_code})."}
            content = bytearray()
            for chunk in response.iter_content(65536):
                content.extend(chunk)
                if len(content) > limit:
                    return {"message": "Page capture exceeded the 2 MiB inspection limit."}
            markup = content.decode("utf-8-sig", errors="replace")
            if not markup.strip():
                return {"message": "The sandbox returned an empty page capture."}
            return {"markup": markup, "findings": inspect_markup(markup)}
    except requests.RequestException:
        return {"message": "The page capture could not be retrieved."}


def scan_url_cloud(
    target_url: str,
    allow_submission: bool = False,
    visibility: str = "unlisted"
) -> dict:
    """
    Submit a URL to urlscan.io and retrieve its
    remote landing-page analysis.

    Live submission must be explicitly enabled.

    This function does not open the target URL
    on the user's computer.
    """

    # Require explicit permission for submission
    if not allow_submission:
        return {
            "status": "skipped",
            "risk": "unknown",
            "message": (
                "Remote submission disabled. "
                "Set allow_submission=True only "
                "for URLs approved for scanning."
            )
        }

    if not URLSCAN_API_KEY:
        return {
            "status": "skipped",
            "risk": "unknown",
            "message": "URLSCAN_API_KEY is not configured."
        }

    if visibility not in {"unlisted", "private"}:
        return {
            "status": "error",
            "risk": "unknown",
            "message": "Unsupported scan visibility."
        }

    validation = check_submission_url(target_url)

    if not validation["allowed"]:
        return {
            "status": "blocked",
            "risk": "unknown",
            "message": validation["reason"]
        }

    headers = {
        "API-Key": URLSCAN_API_KEY,
        "Content-Type": "application/json"
    }

    payload = {
        "url": target_url,
        "visibility": visibility
    }

    try:
        # Submit to remote scanning provider
        response = requests.post(
            URLSCAN_SUBMIT_URL,
            json=payload,
            headers=headers,
            timeout=REQUEST_TIMEOUT
        )

        if response.status_code not in (200, 201):
            return {
                "status": "error",
                "risk": "unknown",
                "message": (
                    "Sandbox submission failed "
                    f"(HTTP {response.status_code})"
                )
            }

        submission_data = response.json()
        scan_id = submission_data.get("uuid")

        if not scan_id:
            return {
                "status": "error",
                "risk": "unknown",
                "message": "Missing scan ID in response"
            }

        result_endpoint = URLSCAN_RESULT_URL.format(
            scan_id=scan_id
        )

        # Poll for completed scan
        for attempt in range(MAX_POLL_ATTEMPTS):

            time.sleep(POLL_INTERVAL)

            result_response = requests.get(
                result_endpoint,
                headers={"API-Key": URLSCAN_API_KEY},
                timeout=REQUEST_TIMEOUT
            )

            # Scan is still running
            if result_response.status_code == 404:
                continue

            if result_response.status_code != 200:
                return {
                    "status": "error",
                    "risk": "unknown",
                    "scan_id": scan_id,
                    "message": (
                        "Could not retrieve report "
                        f"(HTTP {result_response.status_code})"
                    )
                }

            report = result_response.json()

            # Use our dedicated landing-page analyzer
            analysis = analyze_scan_report(report)

            task = report.get("task") or {}

            return {
                "status": "success",
                "snapshot": read_snapshot(scan_id),
                "scan_id": scan_id,
                "original_url": analysis["original_url"],
                "final_url": analysis["final_url"],
                "landing_domain": analysis["landing_domain"],
                "page_title": analysis["page_title"],
                "risk": analysis["risk"],
                "score": analysis["sandbox_score"],
                "categories": analysis["categories"],
                "evidence": analysis["evidence"],
                "screenshot_url": task.get("screenshotURL"),
                "report_url": (
                    task.get("reportURL")
                    or submission_data.get("result")
                )
            }

        return {
            "status": "timeout",
            "risk": "unknown",
            "scan_id": scan_id,
            "message": "Scan not completed within polling window"
        }

    except requests.RequestException as exc:
        return {
            "status": "error",
            "risk": "unknown",
            "message": f"Network error: {exc}"
        }

    except (ValueError, KeyError, TypeError) as exc:
        return {
            "status": "error",
            "risk": "unknown",
            "message": f"Invalid scan response: {exc}"
        }


def inspect_link(url: str, *, allow_submission: bool = False) -> dict:
    """Coordinate static inspection and optional remote sandbox analysis."""
    validation = check_submission_url(url)
    if not validation["allowed"]:
        return {"flags": [], "scan": {"status": "blocked", "message": validation["reason"]}}
    hostname = urlsplit(url).hostname
    findings = analyze_domain_heuristics(hostname)
    return {"flags": findings["flags"], "scan": scan_url_cloud(url, allow_submission)}
