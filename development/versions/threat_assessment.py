
def assess_threat(report):

    text = report["text_analysis"]
    urls = report["url_analysis"]["investigations"]

    prediction = text["prediction"]

    malicious_urls = []
    unresolved_urls = []
    observations = []

    for item in urls:

        security = item.get("security", {})
        comparison = item.get("comparison", {})

        if (
            security.get("has_verdicts") is True
            and security.get("malicious") is True
        ):
            malicious_urls.append(item["candidate"])

        if (
            item["status"] != "completed"
            or security.get("has_verdicts") is not True
        ):
            unresolved_urls.append(item["candidate"])

        observations.append({
            "url": item["candidate"],
            "status": item["status"],
            "malicious": security.get("malicious"),
            "similarity": comparison.get("highest_similarity"),
            "best_match": comparison.get("best_match")
        })

    if malicious_urls:

        assessment = "high_risk"
        policy = "P1"
        reason = "Malicious URL verdict detected."

    elif unresolved_urls:

        assessment = "inconclusive"
        policy = "P2"
        reason = "One or more URLs could not be fully assessed."

    elif prediction == "smishing":

        if urls:
            assessment = "inconclusive"
            policy = "P3"
            reason = (
                "Suspicious message classification, but no "
                "malicious URL verdict was reported."
            )
        else:
            assessment = "high_risk"
            policy = "P4"
            reason = "Message classified as potential smishing."

    elif prediction == "spam":

        assessment = "likely_spam"
        policy = "P5"
        reason = "Message classified as spam."

    else:

        assessment = "low_risk"
        policy = "P6"
        reason = "No significant suspicious evidence detected."

    return {
        "assessment": assessment,
        "policy": policy,
        "reason": reason,
        "text_prediction": prediction,
        "malicious_urls": malicious_urls,
        "unresolved_urls": unresolved_urls,
        "url_observations": observations
    }



def explain_context(report, expected_message="Not sure"):

    # Validate user context
    if expected_message not in ["Yes", "No", "Not sure"]:
        raise ValueError("Invalid user context.")

    prediction = report["text_analysis"]["prediction"]

    urls = report["url_analysis"]["investigations"]

    url_results = []

    # Evaluate URL evidence independently
    for item in urls:

        security = item.get("security", {})

        if (
            security.get("has_verdicts") is True
            and security.get("malicious") is True
        ):
            status = "flagged"

        elif (
            item.get("status") != "completed"
            or security.get("has_verdicts") is not True
            or security.get("malicious") is not False
        ):
            status = "unverified"

        else:
            status = "no_threat_detected"

        url_results.append({
            "url": item["candidate"],
            "status": status
        })

    # Summarize URL investigation
    statuses = [item["status"] for item in url_results]

    if not urls:
        url_status = "no_link"

    elif "flagged" in statuses:
        url_status = "flagged"

    elif "unverified" in statuses:
        url_status = "unverified"

    else:
        url_status = "no_threat_detected"

    # Explain the text model's prediction
    text_explanations = {
        "ham": (
            "The text model classified this message as ham. "
            "This does not establish its authenticity."
        ),

        "spam": (
            "The text contains characteristics associated "
            "with spam or promotional messages."
        ),

        "smishing": (
            "The text contains characteristics associated "
            "with potential phishing or fraudulent messages."
        )
    }

    # Explain the user's context
    context_explanations = {
        "Yes": (
            "You were expecting this message. However, "
            "this does not verify the sender or the link."
        ),

        "No": (
            "You were not expecting this message. "
            "Additional caution is appropriate, but this "
            "does not automatically make it fraudulent."
        ),

        "Not sure": (
            "There is insufficient recipient context "
            "to determine whether the message was expected."
        )
    }

    # Explain URL evidence
    url_explanations = {
        "flagged": (
            "At least one link was flagged as malicious. "
            "Do not follow the flagged link."
        ),

        "unverified": (
            "One or more links could not be verified. "
            "The available URL evidence is inconclusive."
        ),

        "no_threat_detected": (
            "No malicious threat was reported by the "
            "URL investigator. This does not guarantee safety."
        ),

        "no_link": (
            "No link was detected. URL-based evidence "
            "is unavailable."
        )
    }

    explanations = [
        text_explanations[prediction],
        context_explanations[expected_message],
        url_explanations[url_status]
    ]

    # Retain uncertainty when multiple links have mixed results
    if url_status == "flagged" and "unverified" in statuses:

        explanations.append(
            "Other links also remain unverified."
        )

    return {
        "text_prediction": prediction,
        "expected_message": expected_message,
        "url_status": url_status,
        "url_results": url_results,
        "explanations": explanations
    }
