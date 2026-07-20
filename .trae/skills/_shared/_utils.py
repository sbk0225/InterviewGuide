"""Shared utilities for cli/skills/_shared scripts."""

from __future__ import annotations

import re

_FILENAME_SANITIZE_RE = re.compile(r"[^\w\u4e00-\u9fff.\-]+", flags=re.UNICODE)


def sanitize_filename(name: str) -> str:
    """Normalize a document title or attachment name into a safe filename.

    Replaces whitespace and unsafe characters with `_`, strips leading/trailing
    `.` or `_`, and falls back to "document" if the result is empty.
    """
    cleaned = _FILENAME_SANITIZE_RE.sub("_", name).strip("._")
    return cleaned or "document"
