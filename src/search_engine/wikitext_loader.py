from __future__ import annotations

from pathlib import Path
from typing import Iterator


def iter_wikitext_documents(path: str | Path) -> Iterator[tuple[str, str]]:
    """Read a local WikiText raw file as one document per non-empty line.

    WikiText section markers such as ``= Article =`` are stripped. This simple
    loader is intended for a small preliminary corpus, not canonical parsing.
    """
    source = Path(path)
    with source.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            text = line.strip()
            if not text:
                continue
            if text.startswith("=") and text.endswith("="):
                text = text.strip("= ").strip()
            if text:
                yield f"{source.stem}:{line_number}", text
