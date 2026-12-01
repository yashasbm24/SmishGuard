from bs4 import BeautifulSoup


def inspect_markup(markup: str) -> list[str]:
    """Read captured markup without executing scripts or loading resources."""
    page = BeautifulSoup(markup, "html.parser")
    evidence = []
    for field in page.find_all("input"):
        field_type = str(field.get("type", "")).lower()
        tokens = str(field.get("autocomplete", "")).lower().split()
        if field_type == "password":
            evidence.append("The page contains a password field.")
        if "one-time-code" in tokens:
            evidence.append("The page requests a one-time code.")
        if {"cc-number", "cc-csc"}.intersection(tokens):
            evidence.append("The page requests payment card details.")
    return list(dict.fromkeys(evidence))
