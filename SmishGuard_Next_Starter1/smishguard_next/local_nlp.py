"""Transparent local signals alongside the original trained NLP baseline.

These rules are evidence features, not a new trained AI model or calibrated
probabilities. The hosted agent may interpret them but cannot erase red flags.
"""
from functools import lru_cache
import re
import unicodedata
from foundation.classifier import TextClassifier


@lru_cache(maxsize=1)
def _model():
    return TextClassifier.load()


def _signal(identifier, description, severity="medium"):
    return {"id": identifier, "description": description, "severity": severity}


def _awareness_message(text):
    """Recognize simple protective framing, not an authentication decision."""
    return bool(re.search(
        r"^\s*(?:beware of\b|watch out for\b|scam alert\b|phishing alert\b|"
        r"(?:security |fraud )?warning about\b|scammers (?:may |often )?(?:send|say|use)\b)", text))


def _family_impersonation_opener(text):
    # A greeting plus a claimed first-person contact change is a reason to check
    # by a known contact channel, not evidence that the sender is definitely fake.
    if _awareness_message(text) or not re.match(
            r"\s*(?:hi|hey|hello)\s+(?:mom|mum|mommy|mummy|dad|daddy|mother|father)\b", text):
        return False
    changed_number = bool(re.search(
        r"\bmy (?:new|temporary) (?:phone |mobile )?number\b|"
        r"\bthis is (?:my |a )?(?:new|temporary) (?:phone |mobile )?number\b|"
        r"\bi(?:['\u2019]m| am) (?:using|on) (?:a )?(?:new|temporary) (?:phone |mobile )?number\b|"
        r"\bi(?:['\u2019]ve| have) (?:got |changed to )?(?:a )?(?:new|temporary) (?:phone |mobile )?number\b", text))
    lost_phone = bool(re.search(
        r"\bmy (?:mobile |cell )?phone (?:is |was |has been |has )?(?:lost|broken|damaged|broke)\b|"
        r"\bi(?:['\u2019]ve| have)? (?:lost|broken|damaged|broke) my (?:mobile |cell )?phone\b", text))
    return changed_number or lost_phone


def _toll_payment_link(text):
    if _awareness_message(text):
        return False
    toll = re.search(r"\b(?:e[ -]?z[ -]?pass|tolls?|turnpike)\b", text)
    link = re.search(r"(?:https?|hxxps?)://|www\.|\b[a-z0-9-]+(?:\.|\[\.\])[a-z]{2,63}(?:/|\b)", text)
    if not toll or not link:
        return False
    due = re.search(r"\b(?:balance (?:is )?due|amount (?:is )?due|payment (?:is )?due|unpaid|overdue|outstanding (?:balance|tolls?|payment))\b", text)
    request = re.search(r"\b(?:pay|settle|clear|remit)\b", text)
    completed = re.search(r"\b(?:payment (?:was |has been )?(?:received|processed|successful)|paid (?:your |the )?tolls?|receipt)\b", text)
    protective = re.search(r"\b(?:do not|don['\u2019]?t|never|no need to)\s+(?:ever\s+)?(?:pay|settle|clear|remit)\b", text)
    if protective and not due:
        return False
    return bool(due or (request and not completed))


def _asks_to_share_secret(text):
    # Analyze clauses separately so "do not share your code" is not mistaken
    # for a request, while "don't delay; tell us your OTP" still is.
    secrets = r"(?:otp|one[ -]time (?:password|code)|verification code|security code|passcode|password|pin|card (?:number|details)|cvv)"
    verbs = r"(?:share|tell|give|read|send|disclose|provide|reply|forward|text|email)"
    for clause in re.split(r"[.!?;\n]+|\bbut\b", text):
        if not re.search(rf"\b{secrets}\b", clause):
            continue
        for verb in re.finditer(rf"\b{verbs}\b", clause):
            context = clause[max(0, verb.start() - 35):verb.start()]
            if re.search(r"(?:do not|don['’]?t|never|must not|should not|won['’]?t|will not|not to|avoid)\s+(?:ever\s+)?$", context):
                continue
            if re.search(r"(?:will not|won['’]?t|never|do not|don['’]?t)\s+ask\s+(?:\w+\s+){0,3}to\s+$", context):
                continue
            # A disclosed code instruction may precede or follow its object.
            tail = clause[verb.end():verb.end() + 130]
            head = clause[max(0, verb.start() - 70):verb.start()]
            if re.search(rf"\b{secrets}\b", tail) or (re.search(rf"\b{secrets}\s*[, :]\s*$", head) and re.match(r"\s+(?:it|this|that)\b", tail)):
                return True
    return False


def analyze_text(text):
    if not isinstance(text, str) or not text.strip() or len(text) > 20000:
        raise ValueError("Enter a message of 1 to 20,000 characters")
    normalized = unicodedata.normalize("NFKC", text)
    lower = normalized.lower()
    signals = []
    meaningful = bool(re.search(r"[^\W\d_]", normalized, re.UNICODE))
    if not meaningful:
        signals.append(_signal("insufficient_text", "No meaningful message text to assess", "info"))
    obfuscated = bool(re.search(r"hxxps?\s*:|\[\.\]|\(dot\)|\[dot\]|[\u200b-\u200f\u202a-\u202e\u2066-\u2069]", text, re.I))
    if obfuscated:
        signals.append(_signal("obfuscated_content", "Message contains a disguised URL or invisible/directional characters"))
    sensitive = _asks_to_share_secret(lower)
    if sensitive:
        signals.append(_signal("secret_disclosure_request", "Message asks the recipient to disclose a password, verification code, PIN, or card details", "high"))
    if re.search(r"\b(?:gift cards?|crypto(?:currency)?|bitcoin|wire transfer)\b", lower) and re.search(r"\b(?:pay|send|transfer|buy|purchase|deposit)\b", lower):
        signals.append(_signal("unusual_payment_request", "Message requests payment using gift cards, cryptocurrency, or a wire transfer"))
    if re.search(r"\b(?:guaranteed (?:profit|returns?)|double your money|risk[ -]free investment)\b", lower):
        signals.append(_signal("unrealistic_financial_claim", "Message promises guaranteed or unusually certain investment returns"))
    if _family_impersonation_opener(lower):
        signals.append(_signal("family_impersonation_opener", "Message claims to be a family member using a new number or a lost/broken phone. Verify through a previously known contact method; this pattern alone does not prove a scam."))
    if _toll_payment_link(lower):
        signals.append(_signal("toll_payment_link", "Message requests toll payment or reports a toll balance due and includes a link. Independently check the toll operator's official app or website; the sender and link are not authenticated."))
    urgent = bool(re.search(r"\b(?:urgent|immediately|suspended|locked|act now|within \d+ hours?|final warning)\b", lower))
    if urgent:
        signals.append(_signal("urgency_language", "Message contains urgency or account-threat wording", "info"))
    promotion = bool(re.search(r"\b(?:sale|discount|\d+% off|offer|promotion|cashback|exclusive deal|limited time|unsubscribe|opt out)\b", lower))
    account = bool(re.search(r"\b(?:kyc|account|verification code|otp|transaction|balance|statement|deposit|withdrawal|payment received|appointment|delivery|parcel|security alert)\b", lower))
    personal = bool(re.search(r"\b(?:hello|hey|hi|dinner|meet|see you|on my way|thanks|thank you)\b", lower))
    category = "promotion" if promotion else "account_notification" if account else "personal" if personal else "unknown"
    try:
        baseline = _model().predict(text)
    except (OSError, ValueError, KeyError, TypeError):
        baseline = {"label": "unavailable", "model_scores": {}, "recognized_token_count": 0,
                    "score_note": "Original model could not be loaded; rules remain available."}
    return {"category": category, "signals": signals, "baseline": baseline,
            "obfuscated_text": obfuscated, "sensitive_request": sensitive,
            "meaningful_text": meaningful, "urgency": urgent,
            "note": "Message category and harmfulness are separate. Baseline scores are uncalibrated."}
