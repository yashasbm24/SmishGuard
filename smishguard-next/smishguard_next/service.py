"""One evidence pipeline for the UI, CLI, baseline, and tool-calling AI agent."""
from __future__ import annotations

import copy
import os
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv

from . import ROOT, __version__
from .ai_agent import run_agent
from .history import Store, normalize_timestamp
from .local_nlp import analyze_text
from .policy import assess
from .references import ReferenceStore, compare_available_pages
from .screening import extract_links, screen_urls

RISKS = {"no_strong_indicators": 0, "insufficient_evidence": 1, "suspicious": 2, "high_risk": 3}
ACTION = {
    "high_risk": "Do not disclose credentials or make a payment through this message. Confirm through the organization's independently verified app or website.",
    "suspicious": "Pause before acting. Independently verify the request through the organization's official app or a known contact method.",
    "insufficient_evidence": "Treat the result as unverified. Use an independently verified app or website to check the request.",
    "no_strong_indicators": "Check that the request is expected. Use a known app or website for sensitive account actions.",
}


def public_evidence(value):
    """Do not persist or send captured HTML or credentials in tool summaries."""
    if isinstance(value, dict):
        return {k: public_evidence(v) for k, v in value.items()
                if k.lower() not in {"html", "raw_html", "api_key", "authorization", "headers"}}
    if isinstance(value, list):
        return [public_evidence(v) for v in value]
    return value


def _domains(text):
    domains = set()
    for link in extract_links(text):
        try:
            host = urlsplit(link['normalized']).hostname
            if host:
                domains.add(host.lower())
        except (ValueError, UnicodeError):
            # Malformed links remain URL evidence; they must not break history lookup.
            continue
    return sorted(domains)


def summarize_history(rows, relationship, text):
    previous_domains = sorted({d for row in rows for d in _domains(row["text"])})
    current_domains = _domains(text)
    return {
        "previous_message_count": len(rows), "count": len(rows),
        "familiar_sender": bool(rows), "relationship": relationship,
        "first_seen": rows[0]["received_at"] if rows else None,
        "last_seen": rows[-1]["received_at"] if rows else None,
        "previous_domains": previous_domains, "current_domains": current_domains,
        "new_domains": [d for d in current_domains if d not in previous_domains] if rows else [],
        "category_counts": dict(Counter(row.get("category") or "unknown" for row in rows)),
        "note": "Sender identifiers and old messages do not authenticate this message. "
                "A message trail is not proof of subscription or consent.",
    }


def infer_claimed_brand(text, references):
    """Recognize an explicit brand mention, without treating that mention as verified identity."""
    matches = []
    for record in references.records:
        names = [record['brand'], *record.get('aliases', [])]
        if any(re.search(r'(?<!\w)' + re.escape(name) + r'(?!\w)', text, re.I) for name in names):
            matches.append(record['brand'])
    return matches[0] if len(matches) == 1 else None


class AnalysisService:
    def __init__(self, db_path=None, reference_path=None):
        self.store = Store(db_path or os.getenv("SMISHGUARD_DB") or ROOT / "data/messages.sqlite3")
        self.references = ReferenceStore(reference_path)

    def load_demo_history(self):
        """Seed only invented messages and a reserved domain; never overwrite user history."""
        sender = "DEMO-BANK"
        if self.store.history(sender):
            return
        for date, text, category in [
            ("2026-01-03T12:00:00Z", "DemoBank: Your account statement is available in the app.", "account_notification"),
            ("2026-02-03T12:00:00Z", "DemoBank: A purchase of $24.50 was recorded. Check your app for details.", "account_notification"),
            ("2026-03-03T12:00:00Z", "DemoBank: View our savings offer at https://demo-bank.example.invalid/offers", "promotion"),
        ]:
            self.store.add_message(sender, text, received_at=date, claimed_brand="DemoBank", category=category)
        self.store.set_relationship(sender, "recognized")

    def analyze(self, sender, text, received_at=None, claimed_brand=None, mode="offline",
                relationship=None, ai_consent=False, scan_consent=False, live_scan=False,
                visibility="private", openai_api_key=None, urlscan_api_key=None, model=None):
        if mode not in {"offline", "ai", "demo"}:
            raise ValueError("Choose offline, ai, or demo mode")
        if not isinstance(sender, str) or not sender.strip() or len(sender) > 200:
            raise ValueError("Enter a sender identifier of 1 to 200 characters")
        if not isinstance(text, str) or not text.strip() or len(text) > 20000:
            raise ValueError("Enter a message of 1 to 20,000 characters")
        if claimed_brand is not None and (not isinstance(claimed_brand, str) or len(claimed_brand) > 100):
            raise ValueError("Claimed brand must be at most 100 characters")
        brand_source = 'user' if claimed_brand else 'message_mention'
        claimed_brand = claimed_brand or infer_claimed_brand(text, self.references)
        if not claimed_brand:
            brand_source = 'unknown'
        if visibility not in {"private", "unlisted"}:
            raise ValueError("Scan visibility must be private or unlisted")
        received_at = normalize_timestamp(received_at)
        # Snapshot prior context BEFORE this message is written, including timestamp filtering.
        prior = self.store.history(sender, before=received_at, limit=30)
        if relationship is not None:
            self.store.set_relationship(sender, relationship)
        relationship = self.store.get_relationship(sender)
        history = summarize_history(prior, relationship, text)
        text_analysis = analyze_text(text)
        evidence = {"text_analysis": text_analysis, "history": history, "history_summary": history,
                    "relationship": relationship, "urls": [], "page_comparisons": [],
                    "claimed_brand": claimed_brand}
        cache = {}

        def inspect_message():
            return copy.deepcopy(text_analysis)

        def review_history():
            return {**history, "previous_messages": [
                {"received_at": row["received_at"], "text": row["text"][:1500],
                 "category": row.get("category")}
                for row in prior[-10:]]}

        def screen():
            if "urls" not in cache:
                scan_mode = "demo" if mode == "demo" else "remote" if live_scan else "offline"
                cache["urls"] = screen_urls(text, mode=scan_mode,
                    consent=scan_consent if mode != "demo" else False,
                    visibility=visibility, api_key=urlscan_api_key, claimed_brand=claimed_brand,
                    reference_store=self.references)
                evidence["urls"] = cache["urls"]
            return public_evidence(cache["urls"])

        def compare():
            screen()
            if "comparisons" not in cache:
                cache["comparisons"] = compare_available_pages(cache["urls"], claimed_brand, self.references)
                evidence["page_comparisons"] = cache["comparisons"]
            return public_evidence(cache["comparisons"])

        tools = {"inspect_message": inspect_message, "review_history": review_history,
                 "screen_urls": screen, "compare_reference_page": compare}
        agent = {"status": "not_requested", "assessment": None, "trace": [], "limitations": [], "usage": {}}
        if mode == "ai":
            # Callbacks cannot accept arbitrary URLs or change the user's consent policy.
            agent = run_agent({"message": text, "sender": sender, "claimed_brand": claimed_brand,
                               "received_at": received_at, "scan_enabled": bool(live_scan and scan_consent)},
                              tools, api_key=openai_api_key, model=model, consent=ai_consent)
        # Complete the same pipeline for baseline/demo or if an AI provider is unavailable.
        screen()
        compare()
        assessment = assess(evidence)
        if claimed_brand and cache['urls']:
            reference = self.references.lookup(claimed_brand)
            if not reference or not reference.get('reference_html_path'):
                assessment['limitations'].append('No reference HTML snapshot is configured for this claimed organization; a full page-to-page comparison was not performed.')
            if not cache['comparisons']:
                assessment['limitations'].append('No captured destination page was available for reference comparison.')
        for comparison in cache['comparisons']:
            assessment['limitations'].extend(comparison.get('limitations', []))
        assessment['limitations'] = list(dict.fromkeys(assessment['limitations']))
        local_assessment = copy.deepcopy(assessment)
        decision_source = "local_baseline"
        if agent.get("status") == "completed" and isinstance(agent.get("assessment"), dict):
            ai = agent["assessment"]
            # AI may raise risk, but never erase observed red flags or claim an unchecked URL is clear.
            local_risk, ai_risk = assessment["risk"], ai["risk"]
            may_replace = RISKS.get(ai_risk, -1) >= RISKS.get(local_risk, 0)
            if local_risk == "insufficient_evidence" and ai_risk == "no_strong_indicators":
                may_replace = False
            if may_replace:
                assessment = copy.deepcopy(ai)
                # An AI-proposed action must not contradict the retained risk.
                assessment["recommended_action"] = ACTION[assessment["risk"]]
                assessment["limitations"] = list(dict.fromkeys(
                    assessment.get("limitations", []) + local_assessment.get("limitations", [])))
                if local_risk in {"suspicious", "high_risk"}:
                    assessment["reasons"] = list(dict.fromkeys(
                        assessment.get("reasons", []) + local_assessment.get("reasons", [])))
                decision_source = "ai_with_evidence_guard"
            else:
                assessment["limitations"].append("The AI assessment was retained separately; evidence guards prevented a lower-risk final verdict.")
                decision_source = "local_evidence_guard"
        elif mode == "ai":
            assessment["limitations"].append("AI analysis did not complete; this result comes from the local baseline.")
        result = public_evidence({
            "version": __version__, "sender": sender.strip(), "text": text,
            "received_at": received_at, "claimed_brand": claimed_brand, "mode": mode,
            "claimed_brand_source": brand_source,
            "synthetic": mode == "demo", "assessment": assessment,
            "local_assessment": local_assessment, "decision_source": decision_source,
            "baseline": text_analysis.get("baseline", {}), "text_analysis": text_analysis,
            "history_summary": history, "urls": cache["urls"],
            "page_comparisons": cache["comparisons"], "agent": agent,
        })
        message_id = self.store.add_message(sender, text, received_at=received_at,
            claimed_brand=claimed_brand, category=assessment["category"],
            assessment=assessment["risk"])
        result["id"] = message_id
        self.store.save_analysis(message_id, result)
        return result


def create_service(db_path=None, reference_path=None):
    load_dotenv(ROOT / ".env", override=False)
    return AnalysisService(db_path=db_path, reference_path=reference_path)
