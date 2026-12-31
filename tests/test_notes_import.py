import time

import pytest

from notes_import import IncompleteNotesError, parse_notes, remove_lecture_markers

ID = "Bn56WahG_t0"
MARKER = f"<!-- studyflow:{ID} -->"
BODY = f"# Title\n\n```js\nconsole.log(1)\n```\n\n```text\n1\n```\n\n| a | b |\n| - | - |\n\n{MARKER}"


def test_plain_markdown_is_unchanged():
    assert parse_notes(BODY).markdown == BODY
    assert parse_notes(BODY).lecture_ids == (ID,)


@pytest.mark.parametrize("info", ["markdown", "md", "Markdown"])
def test_only_outer_wrapper_is_removed(info):
    parsed = parse_notes(f"\ufeff````{info}\n{BODY}\n````\n".replace("\n", "\r\n"))
    assert parsed.markdown == BODY
    assert parsed.lecture_ids == (ID,)


def test_non_wrapper_fences_are_kept():
    for text in ("```js\na\n```\n\ntext\n\n```js\nb\n```", "````markdown\nexample\n````\n\nMore notes"):
        assert parse_notes(text).markdown == text


def test_unclosed_wrapper_is_rejected():
    with pytest.raises(IncompleteNotesError):
        parse_notes(f"````markdown\n{BODY}")


def test_marker_examples_in_code_are_ignored():
    text = f"```html\n<!-- studyflow:AAAAAAAAAAA -->\n```\n\nUse `{MARKER}` here.\n\n    {MARKER}\n\nend"
    assert parse_notes(text).lecture_ids == ()
    assert remove_lecture_markers(text) == text


@pytest.mark.parametrize("prefix", ["- ", "* ", "1. ", "10. ", "  - ", "- 1. "])
def test_fence_on_list_item_line(prefix):
    pad = " " * len(prefix)
    example = f"{prefix}```html\n{pad}<!-- studyflow:AAAAAAAAAAA -->\n\n{pad}```"
    assert parse_notes(f"{example}\n\n{MARKER}").lecture_ids == (ID,)
    assert parse_notes(f"````markdown\n{example}\n{MARKER}\n````").lecture_ids == (ID,)


def test_leaving_a_list_item_ends_its_fence():
    assert parse_notes(f"- ```js\n  x\n\n{MARKER}").lecture_ids == (ID,)


@pytest.mark.parametrize("unit", ["-  ", "*    ", "1.   "])
def test_long_dividers_are_parsed_quickly(unit):
    start = time.perf_counter()
    assert parse_notes(f"{unit * 2000}\n{MARKER}").lecture_ids == (ID,)
    assert time.perf_counter() - start < 2


def test_conflicting_and_repeated_ids():
    assert parse_notes(f"a\n{MARKER}\n<!-- studyflow:EH3vGeqeIAo -->").lecture_ids == (ID, "EH3vGeqeIAo")
    assert parse_notes(f"a\n{MARKER}\n{MARKER}").lecture_ids == (ID,)


def test_marker_is_removed_for_handoff():
    assert remove_lecture_markers(BODY) == BODY.removesuffix(f"\n{MARKER}")
