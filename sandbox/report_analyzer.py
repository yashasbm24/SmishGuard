
def analyze_scan_report(report: dict) -> dict:
    """
    Extract security findings from a urlscan.io result.
    This function does not make network requests.
    """

    task = report.get("task") or {}
    page = report.get("page") or {}
    verdicts = report.get("verdicts") or {}
    overall = verdicts.get("overall") or {}

    original_url = task.get("url")
    final_url = page.get("url")

    malicious = overall.get("malicious")
    score = overall.get("score")
    categories = overall.get("categories") or []

    if malicious is True:
        risk = "malicious"
    elif isinstance(score, (int, float)) and score > 0:
        risk = "suspicious"
    elif malicious is False:
        risk = "no_known_threat_detected"
    else:
        risk = "unknown"

    return {
        "original_url": original_url,
        "final_url": final_url,
        "landing_domain": page.get("domain"),
        "page_title": page.get("title"),
        "risk": risk,
        "sandbox_score": score,
        "categories": categories,
        "evidence": {
            "sandbox_malicious": malicious,
            "sandbox_categories": categories,
        }
    }
