from __future__ import annotations

import re

TOKEN_PATTERN = re.compile(r"[\w]+", flags=re.UNICODE)


def tokenize(text: str) -> list[str]:
    """Lowercase text and return simple alphanumeric/Unicode word tokens."""
    return TOKEN_PATTERN.findall(text.lower())
