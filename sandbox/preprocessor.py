import re

URGENCY_KEYWORDS = {
    "urgent", "immediately", "suspended", "locked", "expire", "action required",
    "unauthorized", "alert", "restricted", "verify", "claim", "overdue", "blocked",
    "warning", "update now", "security notice"
}

def extract_meta_features(text: str) -> dict:
    """Extracts structural and lexical indicators that signal smishing attempts."""
    text_str = str(text) if text is not None else ""
    text_len = max(len(text_str), 1)
    
    url_matches = re.findall(r"(https?://\S+|www\.\S+|bit\.ly/\S+|tinyurl\.com/\S+)", text_str, re.IGNORECASE)
    caps_count = sum(1 for c in text_str if c.isupper())
    caps_ratio = caps_count / text_len
    excl_count = text_str.count("!")
    phone_matches = re.findall(r"(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}", text_str)
    
    lower_text = text_str.lower()
    urgency_hits = sum(1 for kw in URGENCY_KEYWORDS if kw in lower_text)
    
    return {
        "url_count": len(url_matches),
        "caps_ratio": round(caps_ratio, 4),
        "excl_count": excl_count,
        "phone_count": len(phone_matches),
        "urgency_keyword_count": urgency_hits
    }

def clean_text_for_nlp(text: str) -> str:
    """Standard text normalization preserving tokens for URLs and numbers."""
    text = str(text) if text is not None else ""
    text = re.sub(r"(https?://\S+|www\.\S+)", " <URL> ", text, flags=re.IGNORECASE)
    text = re.sub(r"\b\d{10,12}\b", " <PHONE> ", text)
    text = re.sub(r"[^\w\s<>]", " ", text)
    return re.sub(r"\s+", " ", text).strip().lower()