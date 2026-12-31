"""Parsing of ChatGPT notes copied to the clipboard."""
from __future__ import annotations

import re
from dataclasses import dataclass

FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
LIST_PREFIX_RE = re.compile(r"^(?: {0,3}(?:[-*+]|\d{1,9}[.)]) {1,4})+(?=`{3}|~{3})")
MARKER_RE = re.compile(r"^ {0,3}<!--\s*studyflow:(.*?)-->\s*$", re.IGNORECASE)


class IncompleteNotesError(ValueError):
    """The copied response starts a Markdown wrapper that never closes."""


@dataclass(frozen=True)
class ParsedNotes:
    markdown: str
    lecture_ids: tuple[str, ...]


def _opening_fence(line: str) -> tuple[str, str] | None:
    match = FENCE_RE.match(line)
    if not match:
        return None
    fence, info = match.group(1), match.group(2).strip()
    if fence[0] == "`" and "`" in info:
        return None
    return fence, info


def _closes(line: str, fence: str) -> bool:
    match = FENCE_RE.match(line)
    return bool(
        match
        and match.group(1)[0] == fence[0]
        and len(match.group(1)) >= len(fence)
        and not match.group(2).strip()
    )


def unwrap_markdown(text: str) -> str:
    """Remove a Markdown code fence only when it encloses the whole text."""
    lines = text.split("\n")
    opening = _opening_fence(lines[0])
    if opening is None or opening[1].lower() not in ("markdown", "md"):
        return text
    fence = opening[0]
    closing = next((i for i, line in enumerate(lines[1:], start=1) if _closes(line, fence)), None)
    if closing is None:
        raise IncompleteNotesError("The outer Markdown block has no closing fence.")
    if closing != len(lines) - 1:
        return text
    return "\n".join(lines[1:-1]).strip("\n")


def _marker_lines(lines: list[str]) -> list[tuple[int, str]]:
    """Return (line index, ID) for standalone markers outside code fences."""
    markers = []
    fence: str | None = None
    indent = 0  # Width of the list item prefix that contains the open fence.
    for index, line in enumerate(lines):
        if fence is not None:
            if not line.strip():
                continue
            if not line[:indent].strip():
                if _closes(line[indent:], fence):
                    fence = None
                continue
            fence = None  # An outdented line ends the list item and its fence.
        prefix = LIST_PREFIX_RE.match(line)
        indent = prefix.end() if prefix else 0
        opening = _opening_fence(line[indent:])
        if opening:
            fence = opening[0]
            continue
        match = MARKER_RE.match(line)
        if match:
            markers.append((index, match.group(1).strip()))
    return markers


def parse_notes(raw: str) -> ParsedNotes:
    text = raw.replace("\r\n", "\n").lstrip("\ufeff").strip()
    markdown = unwrap_markdown(text)
    ids = dict.fromkeys(lecture_id for _, lecture_id in _marker_lines(markdown.split("\n")))
    return ParsedNotes(markdown, tuple(ids))


def remove_lecture_markers(markdown: str) -> str:
    lines = markdown.split("\n")
    marked = {index for index, _ in _marker_lines(lines)}
    return "\n".join(line for index, line in enumerate(lines) if index not in marked)
