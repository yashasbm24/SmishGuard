import re


# Words for a one-time code.
CODE_WORDS = (
    r"(?:otp|passcode|pin|"
    r"(?:verification|security|confirmation|"
    r"login|access|one[- ]time|6[- ]digit)\s+"
    r"(?:code|pin|number|passcode)|"
    # A bare "code", but not a promo code such as
    # "promo code", "code SAVE20" or "code GFPLUS"
    r"(?<!promo )(?<!coupon )(?<!discount )(?<!gift )"
    r"code(?!\s*:?\s*(?-i:(?=[A-Z0-9]*[A-Z])[A-Z0-9]{3,}\b)))"
)

# Verbs that hand a code over to someone.
HAND_OVER = (
    r"(?:share|send|forward|provide|give|tell|"
    r"read|reply with|text back)"
)

ACTION_PATTERNS = {
    "share_code": [
        # "send me the verification code"
        r"\b(?:share|send|provide|tell me|give me|"
        r"forward|read me|reply with)\b"
        r".{0,60}\b(?:otp|passcode|"
        r"(?:verification|security|confirmation|"
        r"login|access|one[- ]time)\s+(?:code|pin))\b",

        # "we sent you a verification code. Please
        # share the code with me" (code named first)
        r"\b" + CODE_WORDS + r"\b.{0,120}?\b"
        + HAND_OVER
        + r"\b(?:\s+\w+){0,3}?\s+"
        r"(?:it|that|the code|this code|code|"
        r"otp|pin|number|digits)\b",

        # "what is the code you just received"
        r"\bwhat(?:'s| is| was)\s+the\s+"
        r"(?:\w+\s+)?(?:code|otp|pin)\b"
        r".{0,40}\b(?:received|got|sent)\b"
    ],

    "make_payment": [
        r"\bpay\b",
        r"\bsend.{0,30}money\b",
        r"\btransfer.{0,30}(?:money|funds)\b"
    ],

    "verify_credentials": [
        r"\bverify.{0,40}(?:account|credentials|identity)\b",
        r"\b(?:log in|login|sign in)\b"
    ],

    "confirm_attendance": [
        r"\brsvp\b",
        r"\bconfirm.{0,30}attendance\b",
        r"\bregister.{0,30}event\b"
    ],

    "claim_reward": [
        r"\bclaim.{0,30}(?:reward|prize)\b",
        r"\byou have won\b"
    ],

    "contact": [
        r"\bcall\b",
        r"\breply\b",
        r"\bcontact us\b"
    ],

    "track_delivery": [
        r"\btrack.{0,30}(?:package|shipment|order)\b"
    ]
}


# "Do not share this code" is a safety notice, not a
# request. Remove negated hand-over phrases before
# looking for a code request.
NEGATED_HAND_OVER = re.compile(
    r"\b(?:do not|don't|dont|never|not to|no one will)"
    r"\s+(?:ever\s+)?(?:ask\s+(?:you\s+)?(?:to\s+|for\s+)?)?"
    + HAND_OVER + r"\b",
    re.IGNORECASE
)


def detect_actions(text):

    actions = []

    for action, patterns in ACTION_PATTERNS.items():

        checked = (
            NEGATED_HAND_OVER.sub(" ", text)
            if action == "share_code"
            else text
        )

        if any(
            re.search(pattern, checked, re.IGNORECASE)
            for pattern in patterns
        ):
            actions.append(action)

    return actions if actions else ["no_action_detected"]


def detect_context_signals(text):

    patterns = {
        "urgency": (
            r"\b(?:urgent|urgently|immediately|"
            r"act now|suspended|penalties)\b"
        ),

        "new_number": (
            r"\b(?:new number|changed my number)\b"
        ),

        "family_reference": (
            r"\b(?:mom|mum|dad|son|daughter)\b"
        ),

        "contains_url": (
            r"https?://\S+|www\.\S+"
        ),

        "security_warning": (
            r"\b(?:do not|never|don't)\s+share\b"
        )
    }

    return [
        signal
        for signal, pattern in patterns.items()
        if re.search(pattern, text, re.IGNORECASE)
    ]
