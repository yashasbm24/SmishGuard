
from message_analyzer import analyze_message_text
from comparison import analyze_message_urls
from threat_assessment import assess_threat, explain_context


def analyze_sms(message, api_key=None, expected_message="Not sure"):

    if not isinstance(message, str) or not message.strip():
        raise ValueError("Please enter a valid SMS message.")

    if expected_message not in ["Yes", "No", "Not sure"]:
        raise ValueError("Invalid user context.")

    report = {
        "message": message,

        "text_analysis": analyze_message_text(message),

        "url_analysis": analyze_message_urls(
            message,
            api_key=api_key
        )
    }

    # Existing threat assessment
    report["threat_assessment"] = assess_threat(report)

    # New context-aware explanation
    report["context_analysis"] = explain_context(
        report,
        expected_message=expected_message
    )

    return report
