import sys
import tkinter as tk
from pathlib import Path
from unittest.mock import MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import studyflow

FOLDERS = {
    "TRANSCRIPTS_DIR": "transcripts",
    "NOTES_DIR": "notes",
    "HTML_DIR": "html",
    "PDF_DIR": "pdf",
}


@pytest.fixture(autouse=True)
def workspace(tmp_path, monkeypatch):
    """Point every storage path at a temporary workspace."""
    monkeypatch.setattr(studyflow, "WORKSPACE", tmp_path)
    monkeypatch.setattr(studyflow, "DATA_FILE", tmp_path / "playlist.json")
    for name, folder in FOLDERS.items():
        (tmp_path / folder).mkdir()
        monkeypatch.setattr(studyflow, name, tmp_path / folder)
    return tmp_path


@pytest.fixture(autouse=True)
def dialogs(monkeypatch):
    mock = MagicMock()
    mock.askyesno.return_value = True
    monkeypatch.setattr(studyflow, "messagebox", mock)
    return mock


@pytest.fixture
def make_app():
    roots = []

    def build():
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            pytest.skip(f"No display available: {exc}")
        root.withdraw()
        roots.append(root)
        return studyflow.StudyFlowApp(root)

    yield build
    for root in roots:
        root.destroy()
