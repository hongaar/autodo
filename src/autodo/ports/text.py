"""Reading the text of a file, for document extraction (documents/archive, design D1)."""

from __future__ import annotations

from typing import Protocol


class TextExtractor(Protocol):
    def text(self, data: bytes, mime: str) -> str | None:
        """The file's text, or ``None`` when it has none this extractor can read."""
        ...
