"""One orchestration path shared by the command line, GUI and integration tests."""
import json
from . import ROOT
from .classifier import TextClassifier
from .landing import analyze_html, analyze_report
from .preprocessing import meta_features
from .scanner import scan_url
from .url_tools import extract_urls, inspect_url

DEMO_URL = "https://demo.example.invalid/start"


def demo_evidence():
    report = json.loads((ROOT / "fixtures" / "demo_report.json").read_text(encoding="utf-8"))
    html = (ROOT / "fixtures" / "demo_landing.html").read_text(encoding="utf-8")
    return {"status": "success", "synthetic": True,
            "message": "SIMULATED fixture, not a live website scan.", **analyze_report(report),
            "capture": {"status": "success", "html": html,
                        "analysis": analyze_html(html, report["page"]["url"])}}


def analyze_message(text, *, mode="offline", consent=False, visibility="unlisted", classifier=None):
    if mode not in ("offline", "demo", "remote"):
        raise ValueError("Mode must be offline, demo or remote")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Enter a nonempty SMS message")
    if len(text) > 20000:
        raise ValueError("Limit SMS input to 20,000 characters")
    classifier = classifier or TextClassifier.load()
    urls = extract_urls(text)
    inspections = []
    for url in urls:
        item = inspect_url(url)
        if mode == "remote":
            item["scan"] = scan_url(url, consent=consent, visibility=visibility)
        elif mode == "demo" and url == DEMO_URL:
            item["scan"] = demo_evidence()
        else:
            item["scan"] = {"status": "skipped", "risk": "unknown", "message": (
                "No fixture exists for this URL." if mode == "demo" else "Offline mode: destination not visited.")}
        inspections.append(item)
    return {"mode": mode, "text": text, "classification": classifier.predict(text),
            "meta": {**meta_features(text), "url_count": len(urls)}, "urls": inspections,
            "note": "Text classification and URL evidence are separate. No fused accuracy claim is made."}
