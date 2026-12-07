import re

from action_analyzer import detect_actions


PAGE_ACTION_PATTERNS = {
    "share_code": (
        r"\b(?:otp|verification code|security code|"
        r"one.time password)\b"
    ),

    "verify_credentials": (
        r"\b(?:password|username|sign in|login|"
        r"log in|user id)\b"
    ),

    "make_payment": (
        r"\b(?:card number|cvv|credit card number|"
        r"payment details|pay now|billing details)\b"
    ),

    "confirm_attendance": (
        r"\b(?:rsvp|attendance|attending|"
        r"number of guests|confirm attendance)\b"
    ),

    "track_delivery": (
        r"\b(?:tracking number|track shipment|"
        r"track package|track order)\b"
    ),

    "claim_reward": (
        r"\b(?:claim prize|claim reward|redeem reward)\b"
    )
}


def analyze_website_actions(page):

    if not page or page.get("status") != "completed":
        return {
            "status": "unverified",
            "actions": []
        }

    content = " ".join([
        str(page.get("title", "")),
        str(page.get("headings", [])),
        str(page.get("buttons", [])),
        str(page.get("input_fields", []))
    ])

    actions = [
        action
        for action, pattern in PAGE_ACTION_PATTERNS.items()
        if re.search(pattern, content, re.IGNORECASE)
    ]

    return {
        "status": "completed",
        "actions": actions
    }


def compare_message_website(text, page):

    message_actions = set(detect_actions(text))
    message_actions.discard("no_action_detected")

    page_result = analyze_website_actions(page)
    website_actions = set(page_result["actions"])

    result = {
        "message_actions": sorted(message_actions),
        "website_actions": sorted(website_actions),
        "unexpected_sensitive_actions": [],
        "comparison_status": "unverified"
    }

    if page_result["status"] != "completed":
        return result

    sensitive_actions = {
        "share_code",
        "verify_credentials",
        "make_payment"
    }

    unexpected = (
        website_actions - message_actions
    ) & sensitive_actions

    result["unexpected_sensitive_actions"] = sorted(
        unexpected
    )

    if unexpected:

        result["comparison_status"] = "sensitive_mismatch"

    elif not message_actions or not website_actions:

        result["comparison_status"] = "insufficient_evidence"

    elif message_actions == website_actions:

        result["comparison_status"] = "consistent"

    elif message_actions & website_actions:

        result["comparison_status"] = "partially_consistent"

    else:

        result["comparison_status"] = "mismatch"

    return result
