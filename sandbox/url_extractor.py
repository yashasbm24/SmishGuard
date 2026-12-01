# sandbox/url_extractor.py
import re
# Standard regex covering full schemas, www, and bare domains
URL_REGEX = re.compile(
    r"(?:https?://|www\.)[^\s/$.?#].[^\s]*|"
    r"\b[a-zA-Z0-9.-]+\.(?:com|org|net|xyz|top|info|live|site|ru|cn|link|online|app|vip)(?:[/?#][^\s]*)?",
    re.IGNORECASE
)

def extract_urls(text: str) -> list[str]:
    """Finds all potential links in the text."""
    if not text:
        return []
    matches = URL_REGEX.findall(text)
    cleaned = []
    for url in matches:
        url = url.rstrip(".,!?;:)\"'")
        if not url.lower().startswith(("http://", "https://")):
            url = "http://" + url
        cleaned.append(url)
    return list(dict.fromkeys(cleaned))  # Deduplicate preserving order

