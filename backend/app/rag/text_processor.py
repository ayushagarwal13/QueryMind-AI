import re


def tokenize_text(text: str) -> list[str]:

    text = text.lower()

    text = text.replace("_", " ")

    tokens = re.findall(
        r"[a-z0-9]+",
        text
    )

    return tokens
