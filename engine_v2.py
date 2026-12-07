
from hierarchical_nlp import analyze_text

from action_analyzer import (
    detect_actions,
    detect_context_signals
)

from context_analyzer import assess_context
from behavior_analyzer import analyze_sender_behavior
from website_comparison import compare_message_website
from url_investigator import extract_url_candidates
from comparison import analyze_message_urls


def analyze_sms(
    message,
    sender_id="",
    sender="unsure",
    expected="unsure",
    model_version="B",
    api_key=None,
    scan_urls=False
):

    if not isinstance(message, str) or not message.strip():
        raise ValueError("Please enter a valid message.")

    # ======================================
    # 1. NLP CLASSIFICATION
    # ======================================

    text_analysis = analyze_text(
        message, model_version
    )

    prediction = text_analysis["final_prediction"]

    # ======================================
    # 2. ACTION AND CONTEXT ANALYSIS
    # ======================================

    actions = detect_actions(message)
    signals = detect_context_signals(message)

    candidates = extract_url_candidates(message)

    if candidates and "contains_url" not in signals:
        signals.append("contains_url")

    risk, evidence = assess_context(
        prediction=prediction,
        actions=actions,
        signals=signals,
        sender=sender,
        expected=expected
    )

    evidence = list(evidence)

    # ======================================
    # 3. SENDER BEHAVIOR
    # ======================================

    behavior = analyze_sender_behavior(
        sender_id.strip(), message
    )

    new_sensitive_actions = set(
        behavior["unfamiliar_actions"]
    ) & {
        "make_payment",
        "verify_credentials",
        "share_code"
    }

    status = behavior["behavior_status"]

    if status == "new_behavior":

        evidence.append(
            "Message deviates from reviewed sender history"
        )

        if behavior["unfamiliar_actions"]:
            evidence.append(
                "New actions: " +
                ", ".join(behavior["unfamiliar_actions"])
            )

        if behavior["unusual_signals"]:
            evidence.append(
                "New signals: " +
                ", ".join(behavior["unusual_signals"])
            )

        if new_sensitive_actions and "urgency" in signals:

            risk = "high_risk"

            evidence.append(
                "Unfamiliar sensitive request with urgency"
            )

        elif new_sensitive_actions and risk != "high_risk":

            risk = "inconclusive"

    elif status == "consistent":

        evidence.append(
            "Message resembles reviewed sender history"
        )

    elif status == "low_similarity":

        evidence.append(
            "Message differs from reviewed sender history"
        )

    else:

        evidence.append(
            "Insufficient reviewed sender history"
        )

    # ======================================
    # 4. LIVE URL INVESTIGATION
    # ======================================

    url_report = {
        "url_candidates": candidates,
        "url_count": len(candidates),
        "investigations": []
    }

    url_verdict = "no_link"

    if candidates:

        url_verdict = "unverified"

        if scan_urls:

            try:

                url_report = analyze_message_urls(
                    message,
                    api_key=api_key
                )

            except Exception as error:

                url_report["error"] = type(error).__name__

                evidence.append(
                    "URL investigation could not be completed"
                )

        else:

            evidence.append(
                "External URL scanning was not enabled"
            )

    # ======================================
    # 5. WEBSITE ACTION COMPARISON
    # ======================================

    website_results = []
    verdicts = []

    for investigation in url_report["investigations"]:

        security = investigation.get("security") or {}

        # Malicious evidence takes priority,
        # even when HTML retrieval fails.

        if security.get("malicious") is True:

            verdict = "malicious"
            risk = "high_risk"

            evidence.append(
                "URL security investigation flagged a link"
            )

        elif (
            security.get("has_verdicts") is True
            and security.get("malicious") is False
        ):

            verdict = "no_threat_detected"

        else:

            verdict = "unverified"

        verdicts.append(verdict)

        content = investigation.get("content")

        if (
            investigation.get("status") == "completed"
            and content
        ):

            page = dict(content)
            page["status"] = "completed"

        else:

            page = {"status": "unverified"}

        comparison = compare_message_website(
            message, page
        )

        comparison["candidate"] = investigation.get(
            "candidate"
        )

        comparison["url_verdict"] = verdict

        website_results.append(comparison)

        comparison_status = comparison["comparison_status"]

        if comparison_status == "sensitive_mismatch":

            risk = "high_risk"

            evidence.append(
                "Unexpected sensitive website requests: " +
                ", ".join(
                    comparison["unexpected_sensitive_actions"]
                )
            )

        elif comparison_status == "consistent":

            evidence.append(
                "Website action matches message intention"
            )

        elif comparison_status == "partially_consistent":

            evidence.append(
                "Website action partially matches message intention"
            )

        else:

            evidence.append(
                "Website purpose could not be fully verified"
            )

            if risk != "high_risk":
                risk = "inconclusive"

    # ======================================
    # 6. AGGREGATE URL VERDICTS
    # ======================================

    if candidates:

        if "malicious" in verdicts:

            url_verdict = "malicious"
            risk = "high_risk"

        elif (
            len(verdicts) == len(candidates)
            and all(
                v == "no_threat_detected"
                for v in verdicts
            )
        ):

            url_verdict = "no_threat_detected"

            evidence.append(
                "URL investigation did not detect a threat"
            )

        else:

            url_verdict = "unverified"

            if risk != "high_risk":
                risk = "inconclusive"

            evidence.append(
                "One or more URLs could not be verified"
            )

    # ======================================
    # 7. FINAL REPORT
    # ======================================

    return {
        "message": message,
        "model_version": model_version,

        "text_analysis": text_analysis,

        "context_analysis": {
            "sender": sender,
            "expected": expected,
            "requested_actions": actions,
            "signals": signals
        },

        "behavior_analysis": behavior,

        "url_analysis": url_report,

        "website_comparison": website_results,

        "threat_assessment": {
            "final_risk": risk,
            "url_verdict": url_verdict,
            "evidence": list(dict.fromkeys(evidence))
        }
    }
