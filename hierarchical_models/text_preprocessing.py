import re


URL_PATTERN = re.compile(
    r"https?://\S+|www\.\S+|"
    r"\b[a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)*"
    r"\.(?:com|net|org|co|uk|us|ly|me|io|info|biz|gl|gd|"
    r"to|cc|ws|app|link|site|online|xyz|top|club|shop)"
    r"\b(?:/\S*)?",
    re.IGNORECASE
)

EMAIL_PATTERN = re.compile(
    r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"
)


def mask_urls(text):
    """
    Lowercase the text and replace links and email
    addresses with placeholder words, so the model
    learns from the wording of a message rather than
    the characters of a particular link.
    """

    text = str(text)
    text = EMAIL_PATTERN.sub(" emailtoken ", text)
    text = URL_PATTERN.sub(" urltoken ", text)

    return text.lower()


def tokenizer(text):
    return re.findall(
        r"\w+(?:['’]\w+)*|[^\w\s]",
        text.lower()
    )
