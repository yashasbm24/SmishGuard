"""Optional remote scanning. Requests go only to urlscan.io, never the target."""
import os
import time
import uuid
import requests
from .landing import analyze_html, analyze_report
from .url_tools import validate_submission_url

API = "https://urlscan.io"


def _unknown(status, message, **extra):
    return {"status": status, "risk": "unknown", "message": message, **extra}


def _read_capture(scan_id, headers):
    """Limit supplied HTML to 2 MiB and render it only as source text in the UI."""
    try:
        with requests.get(f"{API}/dom/{scan_id}/", headers=headers, timeout=15,
                          stream=True, allow_redirects=False) as response:
            if response.status_code != 200:
                return {"status": "unavailable", "message": f"DOM capture HTTP {response.status_code}"}
            data = bytearray()
            for chunk in response.iter_content(65536):
                data.extend(chunk)
                if len(data) > 2 * 1024 * 1024:
                    return {"status": "unavailable", "message": "DOM capture exceeds 2 MiB"}
            return {"status": "success", "html": data.decode("utf-8-sig", errors="replace")}
    except requests.RequestException:
        return {"status": "unavailable", "message": "DOM capture could not be retrieved"}


def scan_url(url, *, consent=False, visibility="unlisted", attempts=12, interval=5):
    """The caller must obtain consent to share the entire URL, including tokens.

    Provider quotas, network failure and unavailable captures return explicit
    statuses. Unlisted visibility is not private. Never assume a missed scan is safe.
    """
    if not consent:
        return _unknown("skipped", "Remote submission disabled. No URL was shared.")
    validation = validate_submission_url(url)
    if not validation["allowed"]:
        return _unknown("blocked", validation["reason"])
    if visibility not in ("unlisted", "private"):
        return _unknown("blocked", "Choose unlisted or private scan visibility")
    key = os.getenv("URLSCAN_API_KEY", "")
    if not key:
        return _unknown("skipped", "URLSCAN_API_KEY is not configured")
    headers = {"API-Key": key}
    scan_id = None
    try:
        response = requests.post(f"{API}/api/v1/scan/", headers=headers,
                                 json={"url": url, "visibility": visibility},
                                 timeout=15, allow_redirects=False)
        if response.status_code not in (200, 201):
            return _unknown("error", f"Provider submission HTTP {response.status_code}")
        submission = response.json()
        if not isinstance(submission, dict):
            return _unknown("error", "Provider returned a malformed submission")
        # Validate the ID rather than following a provider-supplied arbitrary URL.
        scan_id = str(uuid.UUID(str(submission.get("uuid"))))
        report_url = f"{API}/result/{scan_id}/"
        for _ in range(attempts):
            time.sleep(interval)
            response = requests.get(f"{API}/api/v1/result/{scan_id}/", headers=headers,
                                    timeout=15, allow_redirects=False)
            if response.status_code == 404:
                continue
            if response.status_code != 200:
                return _unknown("error", f"Provider result HTTP {response.status_code}",
                                scan_id=scan_id, report_url=report_url)
            report = response.json()
            if not isinstance(report, dict):
                return _unknown("error", "Provider returned a malformed report", scan_id=scan_id)
            result = {"status": "success", "synthetic": False, "scan_id": scan_id,
                      "report_url": report_url, **analyze_report(report)}
            capture = _read_capture(scan_id, headers)
            if capture["status"] == "success":
                capture["analysis"] = analyze_html(capture["html"], result.get("final_url") or url)
            result["capture"] = capture
            return result
        return _unknown("timeout", "Scan is still pending. Open the provider report later.",
                        scan_id=scan_id, report_url=report_url)
    except requests.RequestException:
        return _unknown("error", "Provider network request failed", scan_id=scan_id)
    except (ValueError, TypeError, KeyError):
        return _unknown("error", "Provider returned an invalid scan response", scan_id=scan_id)
