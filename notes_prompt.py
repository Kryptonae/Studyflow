"""Building of the notes-generation prompt that is pasted into ChatGPT."""
from __future__ import annotations

import re

PLACEHOLDER_RE = re.compile(r"\{\{\s*(video_id|video_title|transcript_words|transcript)\s*\}\}")


def build_notes_prompt(template: str, video_id: str, title: str, url: str, transcript: str) -> str:
    """Fill in Prompt 1 for one lecture.

    A template without {{transcript}} gets the lecture details and transcript
    appended, so prompts written before placeholders existed keep working.
    """
    template = template.lstrip("\ufeff").strip()
    values = {
        "video_id": video_id,
        "video_title": " ".join(title.split()) or video_id,
        "transcript_words": f"{len(transcript.split()):,}",
        "transcript": transcript.strip(),
    }
    used = {match.group(1) for match in PLACEHOLDER_RE.finditer(template)}
    # One pass, so placeholder-like text in a title or transcript is left alone.
    prompt = PLACEHOLDER_RE.sub(lambda match: values[match.group(1)], template)
    if "transcript" in used:
        return prompt + "\n"
    return (
        f"{prompt}\n\nVIDEO TITLE: {title}\nVIDEO URL: {url}\n\n"
        f"BEGIN TRANSCRIPT\n{transcript}\nEND TRANSCRIPT\n"
    )
