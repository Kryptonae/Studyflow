import pytest

import studyflow as sf

A = {"id": "Bn56WahG_t0", "title": "Closures", "url": "https://example.com/a"}
B = {"id": "EH3vGeqeIAo", "title": "Closures", "url": "https://example.com/b"}
TEXT = "# Notes\n\n" + "Important point. " * 10
COMPLETE = ("Cached", "Saved", "Saved", "Exported")


def marked(video_id):
    return f"````markdown\n{TEXT}\n\n<!-- studyflow:{video_id} -->\n````"


def notes_files():
    return {p.name[:11]: p.read_text(encoding="utf-8") for p in sf.NOTES_DIR.iterdir()}


@pytest.fixture
def app(make_app):
    sf.save_playlist({"title": "P", "url": "u", "videos": [dict(A), dict(B)]})
    return make_app()


def import_notes(app, monkeypatch, clipboard, selected=None):
    monkeypatch.setattr(sf, "clipboard_paste", lambda: clipboard)
    if selected:
        app.tree.selection_set(selected["id"])
    app.capture_notes()


def test_matching_id_saves_without_extra_confirmation(app, monkeypatch, dialogs):
    import_notes(app, monkeypatch, marked(A["id"]), A)
    assert list(notes_files()) == [A["id"]]
    assert notes_files()[A["id"]].startswith("# Notes")
    dialogs.askyesno.assert_not_called()


@pytest.mark.parametrize("selected", [B, None])
def test_mismatch_switches_only_after_confirmation(app, monkeypatch, dialogs, selected):
    dialogs.askyesno.return_value = False
    import_notes(app, monkeypatch, marked(A["id"]), selected)
    assert notes_files() == {}
    dialogs.askyesno.return_value = True
    import_notes(app, monkeypatch, marked(A["id"]), selected)
    assert list(notes_files()) == [A["id"]]
    assert app.tree.selection() == (A["id"],)


def test_untagged_notes_need_manual_assignment(app, monkeypatch, dialogs):
    import_notes(app, monkeypatch, TEXT)
    dialogs.askyesno.return_value = False
    import_notes(app, monkeypatch, TEXT, B)
    assert notes_files() == {}
    dialogs.askyesno.return_value = True
    import_notes(app, monkeypatch, TEXT, B)
    assert list(notes_files()) == [B["id"]]


@pytest.mark.parametrize("clipboard", [
    marked("AAAAAAAAAAA"),
    marked(""),
    marked(A["id"]).replace("\n````", f"\n<!-- studyflow:{B['id']} -->\n````"),
    marked(A["id"]).removesuffix("````"),
    "",
])
def test_unsafe_clipboard_is_blocked(app, monkeypatch, clipboard):
    import_notes(app, monkeypatch, clipboard, A)
    assert notes_files() == {}


def test_declined_overwrite_keeps_notes(app, monkeypatch, dialogs):
    path = sf.path_for(sf.NOTES_DIR, A, "md")
    path.write_text("mine")
    dialogs.askyesno.return_value = False
    import_notes(app, monkeypatch, marked(A["id"]), A)
    assert path.read_text() == "mine"


def test_progress_and_files_survive_retitle_and_restart(app, make_app, monkeypatch, workspace):
    for folder, ext in ((sf.TRANSCRIPTS_DIR, "txt"), (sf.NOTES_DIR, "md"), (sf.HTML_DIR, "html"), (sf.PDF_DIR, "pdf")):
        sf.path_for(folder, A, ext).write_text(f"original {ext}")
    files = sorted(workspace.rglob("*.*"))
    app.events.put(("loaded", {"title": "P", "url": "u", "videos": [{**A, "title": "Renamed"}, dict(B)]}))
    app._poll_events()
    restarted = make_app()
    for current in (app, restarted):
        assert current.tree.item(A["id"], "text") == "Renamed"
        assert current.tree.item(A["id"], "values") == COMPLETE
        assert current.tree.item(B["id"], "values") == ("Missing",) * 4
    assert sorted(workspace.rglob("*.*")) == files

    copied = []
    monkeypatch.setattr(sf, "clipboard_copy", copied.append)
    monkeypatch.setattr(sf.webbrowser, "open", lambda _url: True)
    started = []
    monkeypatch.setattr(restarted, "start_worker", lambda *args: started.append(args))
    restarted.tree.selection_set(A["id"])
    restarted.prepare_chatgpt()
    restarted.prepare_gemini()
    restarted.export_pdf_click()
    assert "original txt" in copied[0] and "original md" in copied[1]
    assert started[0][1:3] == (sf.path_for(sf.HTML_DIR, A, "html"), sf.path_for(sf.PDF_DIR, A, "pdf"))


def test_retitled_transcript_is_not_fetched_again(app, monkeypatch):
    sf.path_for(sf.TRANSCRIPTS_DIR, A, "txt").write_text("cached")
    app.data["videos"][0]["title"] = "Renamed"
    fetched = []
    monkeypatch.setattr(sf, "fetch_transcript_text", lambda video_id: fetched.append(video_id) or "text")
    monkeypatch.setattr(sf.time, "sleep", lambda _seconds: None)
    app._fetch_transcripts_worker()
    assert fetched == [B["id"]]


def test_ambiguous_files_show_conflict(app, monkeypatch, dialogs):
    for title in ("old", "new"):
        (sf.NOTES_DIR / f"{A['id']}_{title}.md").write_text(title)
    app.refresh_table()
    assert app.tree.item(A["id"], "values")[1] == "Conflict"
    import_notes(app, monkeypatch, marked(A["id"]), A)
    dialogs.showerror.assert_called_once()
    assert sorted(p.read_text() for p in sf.NOTES_DIR.iterdir()) == ["new", "old"]


def test_gemini_handoff_hides_the_marker(app, monkeypatch):
    import_notes(app, monkeypatch, marked(A["id"]), A)
    copied = []
    monkeypatch.setattr(sf, "clipboard_copy", copied.append)
    monkeypatch.setattr(sf.webbrowser, "open", lambda _url: True)
    app.prepare_gemini()
    assert "studyflow:" not in copied[0]
    assert "Important point." in copied[0]


def test_damaged_playlist_is_backed_up_before_replacement(make_app, monkeypatch, dialogs, workspace):
    damaged = b'{"title": "P", "vid'
    sf.DATA_FILE.write_bytes(damaged)
    app = make_app()
    dialogs.showwarning.assert_called_once()

    started = []
    monkeypatch.setattr(app, "start_worker", lambda *args: started.append(args))
    app.url_var.set("https://example.com/list")
    dialogs.askyesno.return_value = False
    app.load_playlist_click()
    assert not started and sf.DATA_FILE.read_bytes() == damaged

    dialogs.askyesno.return_value = True
    app.load_playlist_click()
    assert started
    app.events.put(("loaded", {"title": "N", "url": "n", "videos": [dict(B)]}))
    app._poll_events()
    backups = list(workspace.glob("playlist.damaged-*.json"))
    assert [p.read_bytes() for p in backups] == [damaged]
    assert sf.load_playlist()["title"] == "N"


def test_failed_backup_or_save_leaves_playlist_and_app_usable(app, monkeypatch, dialogs):
    before = sf.DATA_FILE.read_bytes()

    def fail(*_args):
        raise OSError("denied")

    for damaged, name in ((True, "back_up_playlist"), (False, "save_playlist")):
        with monkeypatch.context() as patch:
            patch.setattr(sf, name, fail)
            app.playlist_damaged = damaged
            app.busy = True
            app.events.put(("loaded", {"title": "N", "url": "n", "videos": [dict(B)]}))
            app.events.put(("done", "Task completed."))
            app._poll_events()
        assert sf.DATA_FILE.read_bytes() == before
        assert app.data["title"] == "P"
        assert app.busy is False
    assert dialogs.showerror.call_count == 2
