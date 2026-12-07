import re

def tokenizer(text):
    return re.findall(
        r"\w+(?:['’]\w+)*|[^\w\s]",
        text.lower()
    )
