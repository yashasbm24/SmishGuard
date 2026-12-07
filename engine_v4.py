
import re

from engine_v2 import analyze_sms as analyze_v2

from semantic_comparison_v4 import compare_semantics


# ======================================
# POLICY CONSTANTS
# ======================================

# Pages that answered an automated browser with a
# bot wall instead of real content. Comparing an SMS
# against these says nothing about the message.
BLOCKED_PAGE_PATTERN = re.compile(
    r"\b(?:access denied|forbidden|are you a robot|"
    r"verify you are human|captcha|just a moment|"
    r"attention required|request blocked|"
    r"unusual traffic|bot detection)\b",
    re.IGNORECASE
)

# Opt-out wording is legally required for marketing
# texts in many regions and is rare in smishing.
OPT_OUT_PATTERN = re.compile(
    r"\b(?:reply|txt|text)\s+stop\b|"
    r"\bstop\s+to\s+(?:end|opt|quit|unsub\w*|cancel)\b|"
    r"\bunsubscribe\b|\bopt[- ]?out\b|"
    r"\bmsg\s*&\s*data rates\b",
    re.IGNORECASE
)

PROMOTION_PATTERN = re.compile(
    r"\d+\s*%\s*off\b|\bpromo(?:tion)?\s*code\b|"
    # A promo code is an ALL-CAPS token with a letter
    # (SAVE20, GFPLUS), not "code with" or "code 4821"
    r"\bcode\s*:?\s*(?-i:(?=[A-Z0-9]*[A-Z])[A-Z0-9]{4,})\b|"
    r"\bcoupon\b|"
    r"\b(?:sale|clearance|deals?|discount|bogo)\b|"
    r"\bshop\s+(?:now|today|online)\b|\bfree shipping\b",
    re.IGNORECASE
)

SENSITIVE_ACTIONS = {
    "share_code",
    "verify_credentials",
    "make_payment"
}

# Decision thresholds (points, not probabilities).
SMISHING_THRESHOLD = 4
STRONG_SMISHING_THRESHOLD = 6
SPAM_THRESHOLD = 3
LEGITIMACY_THRESHOLD = 4


def page_is_blocked(content):

    text = " ".join([
        str(content.get("title") or ""),
        " ".join(content.get("headings") or []),
        str(content.get("full_text") or "")[:600]
    ])

    return bool(BLOCKED_PAGE_PATTERN.search(text))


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
    # 1. COLLECT EXISTING EVIDENCE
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

    text_analysis = report["text_analysis"]

    prediction = text_analysis["final_prediction"]

    context = report["context_analysis"]
    behavior = report["behavior_analysis"]

    actions = set(context["requested_actions"])
    signals = set(context["signals"])

    previous_threat = dict(
        report["threat_assessment"]
    )

    url_verdict = previous_threat["url_verdict"]

    url_report = report["url_analysis"]

    url_count = url_report["url_count"]

    evidence = []

    point_distribution = []

    # ======================================
    # 2. WEBSITE CONTENT INVESTIGATION
    # ======================================

    semantic_reports = []

    unavailable_destination = False

    for investigation in url_report["investigations"]:

        content = investigation.get("content")

        page = investigation.get("page") or {}

        http_status = str(
            page.get("http_status") or ""
        )

        if http_status in {"404", "410"}:

            unavailable_destination = True

        if (
            investigation.get("status") == "completed"
            and content
            and page_is_blocked(content)
        ):

            result = {
                "status": "blocked",
                "semantic_points": None,
                "matches": []
            }

        elif (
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
                    "semantic_points": None,
                    "error": type(error).__name__,
                    "matches": []
                }

        else:

            result = {
                "status": "unavailable",
                "semantic_points": None,
                "matches": []
            }

        result["candidate"] = investigation.get(
            "candidate"
        )

        result["http_status"] = http_status

        semantic_reports.append(result)

    completed = [
        item for item in semantic_reports
        if item["status"] == "completed"
    ]

    all_compared = (
        url_count > 0
        and len(completed) == url_count
    )

    no_agreement = any(
        item["semantic_points"] == 0
        for item in completed
    )

    blocked_pages = any(
        item["status"] == "blocked"
        for item in semantic_reports
    )

    # For multiple links, use the weakest result
    semantic_points = (
        min(
            item["semantic_points"]
            for item in completed
        )
        if all_compared else 0
    )

    sensitive_page = any(
        item.get("comparison_status") == "sensitive_mismatch"
        for item in report.get("website_comparison", [])
    )

    # ======================================
    # 3. POINT HELPERS
    # ======================================

    scores = {
        "legitimacy": 0,
        "spam": 0,
        "smishing": 0
    }

    def add_points(policy, category, points, note=None):

        scores[category] += points

        point_distribution.append({
            "policy": policy,
            "category": category,
            "points": points
        })

        if points and note:
            evidence.append(note)

    # ======================================
    # 4. LEGITIMACY POINTS
    # ======================================

    add_points(
        "Recognized sender",
        "legitimacy",
        2 if sender == "known" else 0,
        "Recognized sender"
    )

    add_points(
        "Expected communication",
        "legitimacy",
        2 if expected == "yes" else 0,
        "Expected communication"
    )

    add_points(
        "Semantic agreement",
        "legitimacy",
        semantic_points
    )

    if all_compared:

        evidence.append(
            f"Website semantic agreement: "
            f"{semantic_points}/3 points"
        )

    add_points(
        "Consistent with sender history",
        "legitimacy",
        1 if behavior["behavior_status"] == "consistent"
        else 0,
        "Message resembles reviewed sender history"
    )

    # ======================================
    # 5. SPAM POINTS
    # ======================================

    add_points(
        "Repeating message",
        "spam",
        2 if repeating_message else 0,
        "Similar messages recur"
    )

    add_points(
        "Frequent sender",
        "spam",
        2 if frequent_sender else 0,
        "Frequent sender"
    )

    preference_points = {
        "yes": -4,
        "no": 4,
        "unsure": 0
    }.get(wanted_message, 0)

    add_points(
        "Communication preference",
        "spam",
        preference_points,
        "User does not want these messages"
        if preference_points > 0
        else "User wants these messages"
    )

    add_points(
        "Marketing opt-out language",
        "spam",
        2 if OPT_OUT_PATTERN.search(message) else 0,
        "Contains marketing opt-out language"
    )

    add_points(
        "Promotional language",
        "spam",
        1 if PROMOTION_PATTERN.search(message) else 0,
        "Contains promotional language"
    )

    add_points(
        "NLP predicts spam",
        "spam",
        2 if prediction == "spam" else 0,
        "NLP predicts spam"
    )

    # ======================================
    # 6. SMISHING POINTS
    # ======================================

    smishing_probability = float(
        (text_analysis.get("stage2_scores") or {})
        .get("smishing", 0.0)
    )

    if prediction == "smishing":
        nlp_smishing_points = (
            2 if smishing_probability >= 0.7 else 1
        )
    else:
        nlp_smishing_points = 0

    add_points(
        "NLP predicts smishing",
        "smishing",
        nlp_smishing_points,
        f"NLP predicts smishing "
        f"({smishing_probability:.0%})"
    )

    # A bank telling you "never share this code"
    # is a security notice, not a code request.
    code_request = (
        "share_code" in actions
        and "security_warning" not in signals
    )

    add_points(
        "Requests a verification code",
        "smishing",
        3 if code_request else 0,
        "Requests a verification code"
    )

    add_points(
        "Requests login or payment",
        "smishing",
        2 if actions & {"verify_credentials", "make_payment"}
        else 0,
        "Requests login, verification or payment"
    )

    add_points(
        "Urgent language",
        "smishing",
        1 if "urgency" in signals else 0,
        "Urgent language"
    )

    family_impersonation = (
        "make_payment" in actions
        and "new_number" in signals
        and "family_reference" in signals
    )

    add_points(
        "Family impersonation pattern",
        "smishing",
        3 if family_impersonation else 0,
        "Family reference combined with a new "
        "number and request for money"
    )

    add_points(
        "Unfamiliar sender",
        "smishing",
        1 if sender == "unknown" else 0,
        "Unfamiliar sender"
    )

    add_points(
        "Unexpected message",
        "smishing",
        1 if expected == "no" else 0,
        "Unexpected message"
    )

    new_sensitive_behavior = (
        behavior["behavior_status"] == "new_behavior"
        and bool(
            set(behavior.get("unfamiliar_actions") or [])
            & SENSITIVE_ACTIONS
        )
    )

    add_points(
        "New sensitive request from sender",
        "smishing",
        2 if new_sensitive_behavior else 0,
        "Sensitive request is new for this sender"
    )

    add_points(
        "Website asks for unmentioned credentials",
        "smishing",
        3 if sensitive_page else 0,
        "Landing page requests login, payment or "
        "codes the message did not mention"
    )

    add_points(
        "Unavailable destination",
        "smishing",
        1 if unavailable_destination else 0,
        "A destination returned HTTP 404 or 410"
    )

    # Marketing links often land on a generic home
    # page, so a mismatch alone is weak evidence.
    add_points(
        "No semantic agreement with website",
        "smishing",
        1 if no_agreement else 0,
        "No meaningful semantic agreement "
        "for at least one landing page"
    )

    # Say why a link went unchecked
    if url_count > 0 and not url_report["investigations"]:

        if not scan_urls:
            evidence.append(
                "Link not checked: live URL "
                "investigation is switched off"
            )

        else:
            evidence.append(
                "URL investigation could not be completed"
            )

    if blocked_pages:

        evidence.append(
            "A website blocked the automated browser; "
            "its content was not compared"
        )

    evidence.append(
        "Sender behavior: "
        + behavior["behavior_status"]
    )

    legitimacy = scores["legitimacy"]
    spam_score = scores["spam"]
    smishing_score = scores["smishing"]

    # ======================================
    # 7. FINAL CONTENT CLASSIFICATION
    # ======================================

    # Policies are evaluated in order.

    hard_indicator = (
        code_request
        or family_impersonation
        or sensitive_page
    )

    if url_verdict == "malicious":

        # P1: independent scanner flagged a link
        classification = "likely_smishing"
        decision = "P1_malicious_url"

    elif hard_indicator:

        # P2: patterns that legitimate senders
        # do not use, even from a known number
        # (sender IDs can be spoofed)
        classification = "likely_smishing"
        decision = "P2_hard_indicator"

    elif (
        smishing_score >= SMISHING_THRESHOLD
        and smishing_score > legitimacy
        and smishing_score >= spam_score
    ):

        # P3: accumulated smishing evidence
        classification = (
            "likely_smishing"
            if smishing_score >= STRONG_SMISHING_THRESHOLD
            else "possible_smishing"
        )
        decision = "P3_smishing_evidence"

    elif (
        spam_score >= SPAM_THRESHOLD
        and spam_score > smishing_score
        and not actions & SENSITIVE_ACTIONS
    ):

        # P4: unwanted but non-deceptive marketing
        classification = "likely_spam"
        decision = "P4_spam_evidence"

    elif (
        legitimacy >= LEGITIMACY_THRESHOLD
        and smishing_score <= 2
    ):

        # P5: known, expected and unremarkable
        classification = (
            "likely_spam"
            if spam_score >= SPAM_THRESHOLD
            else "likely_ham"
        )
        decision = "P5_legitimate_context"

    elif url_count > 0 and not all_compared:

        # P6: link present but not verified.
        # Lean on the text model for spam or smishing;
        # a ham-looking message with an unchecked link
        # stays inconclusive, because the link itself
        # is the unknown part.
        classification = (
            "inconclusive"
            if prediction == "ham"
            else f"possible_{prediction}"
        )
        decision = "P6_unverified_link"

    else:

        # P7: fall back to the text model
        classification = f"possible_{prediction}"
        decision = "P7_nlp_fallback"

    if url_count == 0:
        verification = "no_link"
    elif blocked_pages and not all_compared:
        verification = "blocked"
    elif unavailable_destination:
        verification = "destination_unavailable"
    elif no_agreement:
        verification = "content_mismatch"
    elif not all_compared:
        verification = "unverified"
    elif semantic_points >= 2:
        verification = "content_compared"
    else:
        verification = "limited_agreement"

    # ======================================
    # 8. INDEPENDENT SECURITY INFORMATION
    # ======================================

    # Security is not included in content points.

    if url_verdict == "malicious":

        risk = "high_risk"

        evidence.append(
            "WARNING: Independent URL scanner "
            "reported malicious content"
        )

    elif previous_threat["final_risk"] == "high_risk":

        risk = "inconclusive"

        evidence.append(
            "Previous risk policies detected "
            "signals requiring separate review"
        )

    elif url_count > 0:

        risk = "inconclusive"

    else:

        risk = previous_threat["final_risk"]

    # ======================================
    # 9. FINAL REPORT
    # ======================================

    context.update({
        "repeating_message": repeating_message,
        "frequent_sender": frequent_sender,
        "wanted_message": wanted_message
    })

    report["semantic_comparison"] = semantic_reports

    report["classification_analysis"] = {
        "initial_prediction": prediction,
        "final_classification": classification,
        "decision_policy": decision,
        "legitimacy_score": legitimacy,
        "spam_score": spam_score,
        "smishing_score": smishing_score,
        "semantic_points": semantic_points,
        "content_verification": verification,
        "point_distribution": point_distribution,
        "strong_semantic_agreement":
            semantic_points == 3
    }

    report["previous_threat_assessment"] = (
        previous_threat
    )

    report["threat_assessment"] = {
        "final_risk": risk,
        "url_verdict": url_verdict,
        "final_classification": classification,
        "evidence": list(dict.fromkeys(evidence))
    }

    return report
