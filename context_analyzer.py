


def assess_context(
    prediction,
    actions,
    signals,
    sender="unsure",
    expected="unsure"
):

    evidence = []

    # OTP sharing request
    if "share_code" in actions:
        evidence.append("Requests a verification code")

        return "high_risk", evidence

    # Possible family impersonation
    if (
        "make_payment" in actions
        and "new_number" in signals
        and "family_reference" in signals
    ):
        evidence.append(
            "Family reference combined with a "
            "new number and request for money"
        )

        return "high_risk", evidence

    # Sensitive requested actions
    sensitive_action = any(
        action in actions
        for action in [
            "make_payment",
            "verify_credentials"
        ]
    )

    if sensitive_action:

        evidence.append("Sensitive requested action")

        if sender == "unknown":
            evidence.append("Unfamiliar sender")

        if expected == "no":
            evidence.append("Unexpected message")

        if "urgency" in signals:
            evidence.append("Urgent language")

        if (
            prediction == "smishing"
            and "urgency" in signals
            and expected == "no"
        ):
            return "high_risk", evidence

        return "inconclusive", evidence

    # Suspicious text prediction
    if prediction == "smishing":

        evidence.append("NLP predicts smishing")

        if "confirm_attendance" in actions:
            evidence.append("Event confirmation request")

        if "contains_url" in signals:
            evidence.append("Link requires verification")

        if sender == "known":
            evidence.append("Recognized sender")

        if expected == "yes":
            evidence.append("Expected communication")

        return "inconclusive", evidence

    # Spam prediction
    if prediction == "spam":

        evidence.append("NLP predicts spam")

        return "likely_spam", evidence

    # Ham prediction
    if "contains_url" in signals:

        evidence.append("Link requires verification")

        return "inconclusive", evidence

    if sender == "unknown":

        evidence.append("Unfamiliar sender")

        return "inconclusive", evidence

    if sender == "known" and expected == "yes":

        evidence.append("Recognized and expected message")

        return "low_risk", evidence

    evidence.append("Insufficient contextual evidence")

    return "inconclusive", evidence
