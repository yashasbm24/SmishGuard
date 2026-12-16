
from message_analyzer import analyze_message_text
from comparison import analyze_message_urls
from threat_assessment import assess_threat


def analyze_sms(message, api_key=None):

    if not isinstance(message, str) or not message.strip():
        raise ValueError("Please enter a valid SMS message.")

    report = {
        "message": message,

        "text_analysis": analyze_message_text(message),

        "url_analysis": analyze_message_urls(
            message,
            api_key=api_key
        )
    }

    report["threat_assessment"] = assess_threat(report)

    return report
