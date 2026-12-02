"""Conservative evidence policy. History never authenticates a sender or URL."""

CATEGORIES = {"personal", "account_notification", "promotion", "unknown"}
RISKS = {"high_risk", "suspicious", "no_strong_indicators", "insufficient_evidence"}


def _unique(values):
    return list(dict.fromkeys(str(value) for value in values if value))


def assess(evidence):
    text = evidence.get("text_analysis", {})
    category = text.get("category", "unknown")
    if category not in CATEGORIES:
        category = "unknown"
    signals = text.get("signals", [])
    high, medium = [], []
    limitations = ["Sender identifiers and message history do not prove sender authenticity."]
    for signal in signals:
        if not isinstance(signal, dict):
            continue
        if signal.get("severity") == "high":
            high.append(signal.get("description"))
        elif signal.get("severity") == "medium":
            medium.append(signal.get("description"))
    baseline = text.get("baseline", {})
    urls = evidence.get("urls", [])
    incomplete_url = False
    for item in urls:
        if not isinstance(item, dict):
            continue
        scan = item.get("scan", {})
        if not isinstance(scan, dict):
            scan = {}
        provider_risk = scan.get("risk", scan.get("provider_risk", item.get("provider_risk")))
        if provider_risk in ("malicious", "high_risk"):
            high.append("The URL screening provider reported malicious content.")
        elif provider_risk == "suspicious":
            medium.append("The URL screening provider reported suspicious content.")
        for flag in item.get("flags", []):
            medium.append(flag.get("description", str(flag)) if isinstance(flag, dict) else str(flag))
        for signal in item.get("signals", []):
            if isinstance(signal, dict):
                (high if signal.get("severity") == "high" else medium).append(signal.get("description"))
            else:
                medium.append(str(signal))
        if scan.get("status") != "success" or provider_risk in (None, "unknown"):
            incomplete_url = True
        capture = scan.get("capture", {})
        analysis = capture.get("analysis", {}) if isinstance(capture, dict) else {}
        if analysis.get("cross_domain_forms") and (analysis.get("password_field_count") or analysis.get("otp_field_count") or analysis.get("card_field_count")):
            medium.append("A page requests sensitive information and its form submits to a different registered domain; ownership requires verification.")
    comparisons = evidence.get("page_comparisons", [])
    if isinstance(comparisons, dict):
        comparisons = [comparisons]
    for comparison in comparisons:
        if not isinstance(comparison, dict):
            continue
        for signal in comparison.get("signals", []):
            if isinstance(signal, dict):
                (high if signal.get("severity") == "high" else medium).append(signal.get("description"))
        if comparison.get("risk") == "high_risk" or comparison.get("likely_impersonation") is True:
            high.append("Page comparison found likely brand impersonation on an unapproved destination.")
            high.extend(comparison.get("findings", []))
        elif comparison.get("risk") == "suspicious":
            medium.append("Page comparison found a mismatch requiring independent verification.")
            medium.extend(comparison.get("findings", []))
    history = evidence.get("history_summary", evidence.get("history", []))
    if isinstance(history, dict) and history.get("previous_message_count", history.get("count", 0)):
        if category == "account_notification" and history.get("new_domains"):
            medium.append("This account-related message introduces a domain not seen in the available prior messages; verify ownership independently.")
    if incomplete_url:
        limitations.append("At least one URL destination is unverified or has incomplete screening evidence.")
    if text.get("obfuscated_text"):
        limitations.append("Disguised content may prevent complete URL extraction or inspection.")
    # The inherited scorer overflags some ordinary account notices. It can
    # corroborate an independently observed warning, but cannot create that
    # warning by itself or turn an unverified destination into a scam verdict.
    if (high or medium) and baseline.get("label") == "smishing" and baseline.get("recognized_token_count", 0) > 0:
        medium.append("The original trained NLP baseline also predicts smishing; its uncalibrated score is corroborating evidence, not proof.")
    if high:
        risk, reasons = "high_risk", high + medium
    elif medium:
        risk, reasons = "suspicious", medium
    elif not text.get("meaningful_text", True) or incomplete_url or text.get("baseline", {}).get("recognized_token_count") == 0:
        risk, reasons = "insufficient_evidence", ["There is not enough verified evidence to assess this message's destination or content."]
    else:
        risk, reasons = "no_strong_indicators", ["Available local checks found no strong threat indicators; this does not establish safety."]
    relationship = evidence.get("relationship", "unknown")
    count = history.get("previous_message_count", history.get("count", 0)) if isinstance(history, dict) else len(history)
    if count:
        limitations.append(f"{count} earlier messages provide context, but repeated messages alone do not establish trust or subscription.")
    if relationship == "subscribed" and category == "promotion":
        reasons.append("You explicitly marked this sender as subscribed; that preference does not authenticate this message.")
    actions = {
        "high_risk": "Do not disclose credentials or make a payment through this message. Confirm through the organization's independently verified app or website.",
        "suspicious": "Pause before acting. Independently verify the request through the organization's official app or a known contact method.",
        "insufficient_evidence": "Treat the result as unverified. Use an independently verified app or website to check the request.",
        "no_strong_indicators": "Check that the request is expected. Use a known app or website for sensitive account actions.",
    }
    return {"category": category, "risk": risk, "reasons": _unique(reasons),
            "limitations": _unique(limitations), "recommended_action": actions[risk],
            "source": "local_evidence_policy"}


def guard_ai_assessment(local, ai, evidence=None):
    """Combine an AI interpretation with non-overridable evidence constraints."""
    if not isinstance(ai, dict) or ai.get("risk") not in RISKS:
        return dict(local)
    result = dict(local)
    ai_category = ai.get("category")
    if ai_category in CATEGORIES:
        result["category"] = ai_category
    ranks = {"no_strong_indicators": 0, "insufficient_evidence": 1, "suspicious": 2, "high_risk": 3}
    selected = ai["risk"] if ranks[ai["risk"]] > ranks[local["risk"]] else local["risk"]
    result["risk"] = selected
    # Keep the local action when the AI attempted to lower the evidence risk.
    if selected == ai["risk"] and isinstance(ai.get("recommended_action"), str):
        result["recommended_action"] = ai["recommended_action"][:2000]
    result["reasons"] = _unique(local.get("reasons", []) + [r for r in ai.get("reasons", []) if isinstance(r, str)])
    result["limitations"] = _unique(local.get("limitations", []) + [r for r in ai.get("limitations", []) if isinstance(r, str)])
    result["source"] = "ai_with_evidence_guardrails"
    if selected != ai["risk"]:
        result["limitations"].append("The local evidence policy retained a more cautious assessment than the AI proposed.")
    return result
