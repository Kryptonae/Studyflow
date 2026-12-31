import json

import pytest

import studyflow as sf

VIDEO = {"id": "Bn56WahG_t0", "title": "Old title"}


def test_file_is_found_after_retitle():
    path = sf.path_for(sf.NOTES_DIR, VIDEO, "md")
    path.write_text("notes")
    renamed = {**VIDEO, "title": "नया title"}
    assert sf.find_artifact(sf.NOTES_DIR, renamed, "md") == path
    assert sf.artifact_target(sf.NOTES_DIR, renamed, "md") == path


def test_ids_match_whole_and_case_sensitively():
    for name in ("Bn56WahG_t1_x.md", "bn56wahg_t0_x.md", "Bn56WahG_t0x.md", "Bn56WahG_t0_x.txt", "Bn56WahG_t0_x.md.bak", "readme.md"):
        (sf.NOTES_DIR / name).write_text("x")
    assert sf.find_artifact(sf.NOTES_DIR, VIDEO, "md") is None


def test_ids_with_leading_and_repeated_separators():
    ids = ["-a_b__c-d_e", "_a-b--c_d-e"]
    for video_id in ids:
        (sf.NOTES_DIR / f"{video_id}_same-title.md").write_text("x")
    found = sf.index_artifacts(sf.NOTES_DIR, "md", ids)
    assert [[p.name for p in found[i]] for i in ids] == [[f"{i}_same-title.md"] for i in ids]


def test_ambiguous_files_are_not_chosen_silently():
    for title in ("old", "new"):
        (sf.NOTES_DIR / f"{VIDEO['id']}_{title}.md").write_text(title)
    with pytest.raises(sf.ArtifactConflictError, match="_new.md"):
        sf.find_artifact(sf.NOTES_DIR, VIDEO, "md")


def test_new_file_never_reuses_another_lectures_path(monkeypatch):
    # Simulates a case-insensitive file system.
    monkeypatch.setattr(sf.Path, "exists", lambda self: True)
    with pytest.raises(sf.ArtifactConflictError):
        sf.artifact_target(sf.NOTES_DIR, VIDEO, "md")


def test_missing_playlist_is_not_damage():
    assert sf.load_playlist() is None


@pytest.mark.parametrize("content", [
    b'{"title": "P", "vid', b"", b"\xff\xfe\x00", b"[]", b'{"videos": {}}', b'{"videos": [1]}',
    b'{"videos": [{"id": ""}]}', b'{"videos": [{"id": "../x"}]}', b'{"videos": [{"id": "a", "title": 1}]}',
    b'{"videos": [{"id": "a"}, {"id": "a"}]}',
])
def test_damaged_playlist_is_reported_and_untouched(content):
    sf.DATA_FILE.write_bytes(content)
    with pytest.raises(sf.PlaylistDataError):
        sf.load_playlist()
    assert sf.DATA_FILE.read_bytes() == content


def test_unreadable_playlist_is_reported():
    sf.DATA_FILE.mkdir()
    with pytest.raises(sf.PlaylistDataError, match="could not be read"):
        sf.load_playlist()


def test_failed_save_keeps_previous_file(monkeypatch, workspace):
    sf.save_playlist({"videos": [VIDEO]})
    before = sf.DATA_FILE.read_bytes()

    def fail(*_args):
        raise OSError("disk full")

    monkeypatch.setattr(sf.os, "replace", fail)
    with pytest.raises(OSError):
        sf.save_playlist({"videos": []})
    assert sf.DATA_FILE.read_bytes() == before
    assert not list(workspace.glob("*.tmp"))


def test_backups_never_overwrite_each_other(monkeypatch):
    monkeypatch.setattr(sf.time, "strftime", lambda _format: "20260101-000000")
    sf.DATA_FILE.write_bytes(b"one")
    first = sf.back_up_playlist()
    sf.DATA_FILE.write_bytes(b"two")
    second = sf.back_up_playlist()
    assert (first.read_bytes(), second.read_bytes()) == (b"one", b"two")


def test_playlist_round_trip():
    data = {"title": "हिन्दी", "url": "u", "videos": [VIDEO]}
    sf.save_playlist(data)
    assert sf.load_playlist() == data
    assert "हिन्दी" in json.dumps(sf.load_playlist(), ensure_ascii=False)
