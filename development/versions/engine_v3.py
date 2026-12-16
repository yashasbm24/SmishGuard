
from engine_v2 import analyze_sms as analyze_v2
from semantic_comparison import compare_semantics
from context_analyzer import assess_context


def analyze_sms(
    message,
    sender_id="",
    sender="unsure",
    expected="unsure",
    model_version="B",
    api_key=None,
    scan_urls=False,
    repeating_message=False,
    frequent_sender=False,
    wanted_message="unsure"
):

    # ======================================
    # 1. EXISTING BACKEND ANALYSIS
    # ======================================

    report = analyze_v2(
        message=message,
        sender_id=sender_id,
        sender=sender,
        expected=expected,
        model_version=model_version,
        api_key=api_key,
        scan_urls=scan_urls
    )

    threat = report["threat_assessment"]
    context = report["context_analysis"]
    behavior = report["behavior_analysis"]

    prediction = report["text_analysis"][
        "final_prediction"
    ]

    url_verdict = threat["url_verdict"]

    investigations = report["url_analysis"][
        "investigations"
    ]

    # ======================================
    # 2. SEMANTIC COMPARISON
    # ======================================

    semantic_reports = []

    for investigation in investigations:

        content = investigation.get("content")

        if (
            investigation.get("status") == "completed"
            and content
        ):

            try:

                result = compare_semantics(
                    message, content
                )

            except Exception as error:

                result = {
                    "status": "unavailable",
                    "strong_agreement": False,
                    "error": type(error).__name__
                }

        else:

            result = {
                "status": "unavailable",
                "strong_agreement": False
            }

        result["candidate"] = investigation.get(
            "candidate"
        )

        semantic_reports.append(result)

    url_count = report["url_analysis"]["url_count"]

    strong_agreement = (
        url_count > 0
        and len(semantic_reports) == url_count
        and all(
            item.get("strong_agreement", False)
            for item in semantic_reports
        )
    )

    # ======================================
    # 3. ACTION COMPATIBILITY
    # ======================================

    message_actions = set(
        context["requested_actions"]
    )

    authentication_intents = {
        "confirm_attendance",
        "track_delivery",
        "claim_reward",
        "verify_credentials"
    }

    compatible_authentication = False
    suspicious_requests = []

    for comparison in report["website_comparison"]:

        unexpected = set(
            comparison.get(
                "unexpected_sensitive_actions", []
            )
        )

        compatible = set()

        if message_actions & authentication_intents:

            if "verify_credentials" in unexpected:

                compatible.add("verify_credentials")

                compatible_authentication = True

        unexplained = unexpected - compatible

        comparison["compatible_prerequisites"] = sorted(
            compatible
        )

        comparison["unexplained_sensitive_actions"] = sorted(
            unexplained
        )

        if unexplained:

            suspicious_requests.extend(unexplained)

    # ======================================
    # 4. LEGITIMACY SCORE
    # ======================================

    legitimacy = 0
    evidence = []

    if sender == "known":

        legitimacy += 2
        evidence.append("Recipient recognizes sender")

    if expected == "yes":

        legitimacy += 2
        evidence.append("Expected communication")

    if strong_agreement:

        legitimacy += 3

        evidence.append(
            "Strong semantic agreement across scanned links"
        )

    if url_verdict == "no_threat_detected":

        legitimacy += 1

        evidence.append(
            "Independent URL scan detected no threat"
        )

    if compatible_authentication:

        evidence.append(
            "Authentication may be a compatible prerequisite"
        )

    # ======================================
    # 5. SPAM SCORE
    # ======================================

    spam_score = 0

    if repeating_message:

        spam_score += 2
        evidence.append("Similar messages recur")

    if frequent_sender:

        spam_score += 2
        evidence.append("Sender communicates frequently")

    if wanted_message == "no":

        spam_score += 4
        evidence.append("Communication is unwanted")

    elif wanted_message == "yes":

        spam_score -= 4
        evidence.append("Communication is wanted")

    if prediction == "spam":

        spam_score += 1

    # ======================================
    # 6. PRESERVE INDEPENDENT THREAT EVIDENCE
    # ======================================

    base_risk, base_evidence = assess_context(
        prediction=prediction,
        actions=context["requested_actions"],
        signals=context["signals"],
        sender=sender,
        expected=expected
    )

    new_sensitive_actions = set(
        behavior["unfamiliar_actions"]
    ) & {
        "make_payment",
        "verify_credentials",
        "share_code"
    }

    behavior_warning = (
        bool(new_sensitive_actions)
        and "urgency" in context["signals"]
    )

    # ======================================
    # 7. FINAL CLASSIFICATION
    # ======================================

    if url_verdict == "malicious":

        classification = "likely_smishing"
        risk = "high_risk"

        evidence.append(
            "Independent malicious URL verdict"
        )

    elif base_risk == "high_risk" or behavior_warning:

        classification = "possible_smishing"
        risk = "high_risk"

        evidence.extend(base_evidence)

        if behavior_warning:

            evidence.append(
                "Unfamiliar sensitive request with urgency"
            )

    elif suspicious_requests:

        classification = "possible_smishing"
        risk = "inconclusive"

        evidence.append(
            "Unexplained sensitive website actions: "
            + ", ".join(sorted(set(suspicious_requests)))
        )

    elif legitimacy >= 5:

        classification = (
            "likely_spam"
            if spam_score >= 4
            else "likely_ham"
        )

        # Keep security separate from message preference.
        # Content agreement does not authenticate a site.

        risk = (
            "low_risk"
            if url_count == 0
            else "inconclusive"
        )

    else:

        classification = (
            "likely_spam"
            if prediction == "spam"
            else f"possible_{prediction}"
        )

        risk = threat["final_risk"]

    # ======================================
    # 8. UPDATED REPORT
    # ======================================

    report["semantic_comparison"] = semantic_reports

    context.update({
        "repeating_message": repeating_message,
        "frequent_sender": frequent_sender,
        "wanted_message": wanted_message
    })

    report["classification_analysis"] = {
        "initial_prediction": prediction,
        "final_classification": classification,
        "legitimacy_score": legitimacy,
        "spam_score": spam_score,
        "strong_semantic_agreement": strong_agreement
    }

    report["previous_threat_assessment"] = dict(threat)

    report["threat_assessment"] = {
        "final_risk": risk,
        "url_verdict": url_verdict,
        "final_classification": classification,
        "evidence": list(dict.fromkeys(evidence))
    }

    return report
