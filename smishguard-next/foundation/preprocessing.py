"""Shared normalization, adapted from the original Team 5 preprocessor."""
import re

URGENCY = ("urgent", "immediately", "suspended", "locked", "expire", "action required",
           "unauthorized", "alert", "verify", "claim", "overdue", "warning", "update now")


def clean_text_for_nlp(text):
    """Keep this transformation identical during training and prediction."""
    text = str(text) if text is not None else ""
    text = re.sub(r"(https?://\S+|www\.\S+)", " <URL> ", text, flags=re.I)
    text = re.sub(r"\b\d{10,12}\b", " <PHONE> ", text)
    text = re.sub(r"[^\w\s<>]", " ", text)
    return re.sub(r"\s+", " ", text).strip().lower()


def extract_ngrams(text):
    words = text.split()
    return words + [f"{a}_{b}" for a, b in zip(words, words[1:])]


def meta_features(text):
    return {"urgency_keyword_count": sum(k in text.lower() for k in URGENCY),
            "caps_ratio": round(sum(c.isupper() for c in text) / max(len(text), 1), 4)}
