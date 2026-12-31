from __future__ import annotations

import functools
import json
import os
import queue
import re
import tempfile
import threading
import time
import webbrowser
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlparse, parse_qs
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from notes_import import IncompleteNotesError, parse_notes, remove_lecture_markers

APP_DIR = Path(__file__).resolve().parent
WORKSPACE = APP_DIR / "StudyFlow_Workspace"
TRANSCRIPTS_DIR = WORKSPACE / "transcripts"
NOTES_DIR = WORKSPACE / "notes"
HTML_DIR = WORKSPACE / "html"
PDF_DIR = WORKSPACE / "pdf"
DATA_FILE = WORKSPACE / "playlist.json"
PROMPT1_FILE = APP_DIR / "prompts" / "prompt1.txt"
PROMPT2_FILE = APP_DIR / "prompts" / "prompt2.txt"
CHATGPT_URL = "https://chatgpt.com/"
GEMINI_URL = "https://gemini.google.com/app"

for folder in (WORKSPACE, TRANSCRIPTS_DIR, NOTES_DIR, HTML_DIR, PDF_DIR):
    folder.mkdir(parents=True, exist_ok=True)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_text(path: Path, content: str) -> None:
    """Write through a temporary file so a failed save keeps the previous file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(dir=path.parent, prefix=".studyflow-", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as temp_file:
            temp_file.write(content)
            temp_file.flush()
            os.fsync(temp_file.fileno())
        os.replace(temp_name, path)
    except BaseException:
        Path(temp_name).unlink(missing_ok=True)
        raise


def slugify(value: str, max_length: int = 70) -> str:
    value = re.sub(r"[^\w\- ]+", "", value, flags=re.UNICODE).strip().lower()
    value = re.sub(r"[\s\-]+", "-", value)
    return (value[:max_length].strip("-") or "video")


def video_id_from_entry(entry: dict[str, Any]) -> str | None:
    vid = entry.get("id")
    if vid:
        return str(vid)
    url = entry.get("url") or entry.get("webpage_url") or ""
    if "youtube.com/watch" in url:
        return parse_qs(urlparse(url).query).get("v", [None])[0]
    if "youtu.be/" in url:
        return urlparse(url).path.strip("/").split("/")[0] or None
    # Flat playlist entries sometimes expose the video ID as the URL itself.
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", str(url)):
        return str(url)
    return None


def video_url(video_id: str) -> str:
    return f"https://www.youtube.com/watch?v={video_id}"


def base_name(video: dict[str, Any]) -> str:
    return f"{video['id']}_{slugify(video.get('title', 'video'))}"


def path_for(folder: Path, video: dict[str, Any], extension: str) -> Path:
    return folder / f"{base_name(video)}.{extension}"


class ArtifactConflictError(RuntimeError):
    """The file belonging to a lecture cannot be determined safely."""


def index_artifacts(folder: Path, extension: str, video_ids: Iterable[str]) -> dict[str, list[Path]]:
    """Group a folder's files by lecture ID, whatever title the file name contains.

    IDs are compared with the names on disk rather than through Path.exists(),
    because YouTube IDs are case-sensitive and Windows paths are not.
    """
    found: dict[str, list[Path]] = {video_id: [] for video_id in video_ids}
    lengths = {len(video_id) for video_id in found}
    suffix = f".{extension}"
    if not folder.is_dir():
        return found
    for path in sorted(folder.iterdir()):
        if not path.name.endswith(suffix):
            continue
        for length in lengths:
            video_id, rest = path.name[:length], path.name[length:]
            if video_id in found and (rest.startswith("_") or rest == suffix):
                found[video_id].append(path)
    return found


def find_artifact(folder: Path, video: dict[str, Any], extension: str) -> Path | None:
    matches = index_artifacts(folder, extension, [video["id"]])[video["id"]]
    if len(matches) > 1:
        names = "\n".join(path.name for path in matches)
        raise ArtifactConflictError(
            f"Is lecture ki ek se zyada files mili:\n\n{names}\n\n"
            f"Folder: {folder}\n\nJo file sahi hai use rakho, baaki ko kisi doosre folder mein move karo, phir retry karo."
        )
    return matches[0] if matches else None


def artifact_target(folder: Path, video: dict[str, Any], extension: str) -> Path:
    """Return the lecture's existing file, or a new path that is safe to create."""
    existing = find_artifact(folder, video, extension)
    if existing:
        return existing
    target = path_for(folder, video, extension)
    if target.exists():
        raise ArtifactConflictError(f"Ye file kisi doosre lecture ki hai, isliye replace nahi ki gayi:\n{target}")
    return target


class PlaylistDataError(RuntimeError):
    """playlist.json exists but cannot be used."""


def save_playlist(data: dict[str, Any]) -> None:
    write_text(DATA_FILE, json.dumps(data, ensure_ascii=False, indent=2))


def validate_playlist(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict) or not isinstance(data.get("videos"), list):
        raise PlaylistDataError("Playlist structure is invalid.")
    seen: set[str] = set()
    for video in data["videos"]:
        video_id = video.get("id") if isinstance(video, dict) else None
        if not isinstance(video_id, str) or not video_id or re.search(r'[<>:"/\\|?*\x00-\x1f]', video_id):
            raise PlaylistDataError("A video entry has no valid ID.")
        if not isinstance(video.get("title", ""), str):
            raise PlaylistDataError(f"Video {video_id} has an invalid title.")
        if video_id in seen:
            raise PlaylistDataError(f"Video {video_id} is listed more than once.")
        seen.add(video_id)
    return data


def load_playlist() -> dict[str, Any] | None:
    """Return the saved playlist, or None when no playlist was ever saved."""
    try:
        data = json.loads(read_text(DATA_FILE))
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise PlaylistDataError(f"File could not be read: {exc}") from exc
    except (ValueError, RecursionError) as exc:
        raise PlaylistDataError(f"File is not valid JSON: {exc}") from exc
    return validate_playlist(data)


def back_up_playlist() -> Path:
    content = DATA_FILE.read_bytes()
    stamp = time.strftime("%Y%m%d-%H%M%S")
    attempt = 0
    while True:
        suffix = f"-{attempt}" if attempt else ""
        backup = DATA_FILE.with_name(f"playlist.damaged-{stamp}{suffix}.json")
        try:
            with backup.open("xb") as backup_file:
                backup_file.write(content)
            return backup
        except FileExistsError:
            attempt += 1


def fetch_playlist(url: str) -> dict[str, Any]:
    try:
        from yt_dlp import YoutubeDL
    except ImportError as exc:
        raise RuntimeError("yt-dlp install nahi hai. Pehle setup.bat run karo.") from exc

    options = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": "in_playlist",
        "ignoreerrors": True,
    }
    with YoutubeDL(options) as ydl:
        info = ydl.extract_info(url, download=False)
    if not info:
        raise RuntimeError("Playlist details nahi mil paaye. Link public/accessible hai, check karo.")

    entries = info.get("entries")
    if entries is None:
        # Permit a single video URL as a fallback.
        entries = [info]

    videos: list[dict[str, Any]] = []
    seen: set[str] = set()
    for entry in entries:
        if not entry:
            continue
        vid = video_id_from_entry(entry)
        if not vid or vid in seen:
            continue
        seen.add(vid)
        videos.append({
            "id": vid,
            "title": str(entry.get("title") or f"Video {vid}"),
            "url": video_url(vid),
            "transcript_error": "",
        })
    if not videos:
        raise RuntimeError("Playlist se koi video ID extract nahi hua.")
    return {
        "title": str(info.get("title") or "YouTube Playlist"),
        "url": url,
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "videos": videos,
    }


def fetch_transcript_text(video_id: str) -> str:
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
    except ImportError as exc:
        raise RuntimeError("youtube-transcript-api install nahi hai. setup.bat run karo.") from exc

    api = YouTubeTranscriptApi()
    language_choices = ["en", "en-IN", "hi"]
    last_error: Exception | None = None
    try:
        transcript_list = api.list(video_id)
    except Exception as exc:
        raise RuntimeError(str(exc)[:350]) from exc

    # Prefer English / English-India / Hindi, then use the first available
    # language rather than silently assuming that English captions exist.
    chosen_transcript = None
    for language in language_choices:
        try:
            chosen_transcript = transcript_list.find_transcript([language])
            break
        except Exception as exc:
            last_error = exc
    if chosen_transcript is None:
        try:
            chosen_transcript = next(iter(transcript_list))
        except Exception as exc:
            last_error = exc
    if chosen_transcript is not None:
        try:
            transcript = chosen_transcript.fetch()
            lines = [snippet.text.strip() for snippet in transcript if snippet.text.strip()]
            if lines:
                return "\n".join(lines)
        except Exception as exc:
            last_error = exc
    message = str(last_error) if last_error else "No transcript found"
    raise RuntimeError(message[:350])


def clipboard_copy(text: str) -> None:
    try:
        import pyperclip
        pyperclip.copy(text)
    except Exception as exc:
        raise RuntimeError(
            "Clipboard access nahi ho paaya. Windows par run.bat se app chalao; "
            "agar issue rahe to pyperclip install/check karo. Detail: " + str(exc)
        ) from exc


def clipboard_paste() -> str:
    try:
        import pyperclip
        return pyperclip.paste()
    except Exception as exc:
        raise RuntimeError("Clipboard read nahi ho paaya: " + str(exc)) from exc


def extract_html_from_clipboard(raw: str) -> str:
    text = raw.strip().lstrip("\ufeff")
    # Remove a surrounding Markdown code fence if the entire answer was fenced.
    text = re.sub(r"^```(?:html)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```\s*$", "", text)
    lower = text.lower()
    starts = [p for p in (lower.find("<!doctype html"), lower.find("<html")) if p >= 0]
    if starts:
        text = text[min(starts):]
    end = text.lower().rfind("</html>")
    if end >= 0:
        text = text[:end + len("</html>")]
    if "<html" not in text.lower() and "<!doctype html" not in text.lower():
        raise ValueError("Clipboard mein complete HTML document nahi mila. Gemini ka poora HTML response copy karo.")
    if "</html>" not in text.lower():
        raise ValueError("HTML mein </html> closing tag nahi mila. Ho sakta hai response incomplete ho. Gemini se complete HTML lekar dobara copy karo.")
    return text.strip() + "\n"


def export_html_to_pdf(html_path: Path, pdf_path: Path) -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("Playwright install nahi hai. setup.bat run karo.") from exc

    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=True)
        except Exception as exc:
            raise RuntimeError(
                "Chromium browser install nahi mila. Terminal mein `.venv\\Scripts\\python -m playwright install chromium` run karo. Detail: " + str(exc)
            ) from exc
        page = browser.new_page()
        page.set_content(read_text(html_path), wait_until="load", timeout=60000)
        page.pdf(
            path=str(pdf_path),
            format="A4",
            print_background=True,
            prefer_css_page_size=True,
            display_header_footer=False,
        )
        browser.close()


def reports_file_conflicts(method):
    @functools.wraps(method)
    def wrapper(self, *args):
        try:
            return method(self, *args)
        except ArtifactConflictError as exc:
            self._log("ERROR: " + str(exc))
            messagebox.showerror("File conflict", str(exc))
    return wrapper


class StudyFlowApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("StudyFlow - Playlist Notes Workflow")
        self.root.geometry("1180x760")
        self.root.minsize(900, 600)
        self.events: queue.Queue[tuple[str, Any]] = queue.Queue()
        self.data: dict[str, Any] = {"title": "", "url": "", "videos": []}
        self.playlist_damaged = False
        damage: PlaylistDataError | None = None
        try:
            self.data = load_playlist() or self.data
        except PlaylistDataError as exc:
            self.playlist_damaged = True
            damage = exc
        self.busy = False
        self._build_ui()
        self.refresh_table()
        if damage:
            self._log(f"WARNING: playlist.json could not be loaded and was left unchanged. {damage}")
            self.root.update()  # Draw the main window first so the warning opens above it.
            messagebox.showwarning(
                "Playlist file damaged",
                f"playlist.json load nahi ho paayi:\n{damage}\n\nFile: {DATA_FILE}\n\n"
                "File ko change nahi kiya gaya, aur aapke transcripts, notes, HTML aur PDFs safe hain. "
                "File theek karke app restart karo, ya playlist URL dobara load karo. "
                "Replace karne se pehle damaged file ka backup banega.",
            )
        self.root.after(150, self._poll_events)

    def _build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=12)
        outer.pack(fill="both", expand=True)

        ttk.Label(outer, text="StudyFlow", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        ttk.Label(
            outer,
            text="Playlist → transcript cache → ChatGPT notes → Gemini handwritten HTML → PDF",
        ).pack(anchor="w", pady=(0, 10))

        row = ttk.Frame(outer)
        row.pack(fill="x", pady=(0, 8))
        self.url_var = tk.StringVar(value=self.data.get("url", ""))
        ttk.Label(row, text="YouTube playlist URL:").pack(side="left")
        self.url_entry = ttk.Entry(row, textvariable=self.url_var)
        self.url_entry.pack(side="left", fill="x", expand=True, padx=8)
        self.load_btn = ttk.Button(row, text="Load / Refresh Playlist", command=self.load_playlist_click)
        self.load_btn.pack(side="left")
        self.fetch_btn = ttk.Button(row, text="Fetch Missing Transcripts", command=self.fetch_transcripts_click)
        self.fetch_btn.pack(side="left", padx=(8, 0))

        table_frame = ttk.Frame(outer)
        table_frame.pack(fill="both", expand=True)
        columns = ("transcript", "notes", "html", "pdf")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="tree headings", selectmode="browse")
        self.tree.heading("#0", text="Playlist video")
        self.tree.column("#0", width=470, minwidth=260, stretch=True)
        for col, title, width in [
            ("transcript", "Transcript", 110), ("notes", "ChatGPT notes", 110),
            ("html", "Gemini HTML", 110), ("pdf", "PDF", 90),
        ]:
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, minwidth=85, stretch=False, anchor="center")
        yscroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        xscroll = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        buttons = ttk.Frame(outer)
        buttons.pack(fill="x", pady=10)
        self.chat_btn = ttk.Button(buttons, text="1. Copy Prompt 1 + Open ChatGPT", command=self.prepare_chatgpt)
        self.chat_btn.pack(side="left", padx=(0, 6))
        self.notes_btn = ttk.Button(buttons, text="2. Save Notes from Clipboard", command=self.capture_notes)
        self.notes_btn.pack(side="left", padx=6)
        self.gemini_btn = ttk.Button(buttons, text="3. Copy Prompt 2 + Open Gemini", command=self.prepare_gemini)
        self.gemini_btn.pack(side="left", padx=6)
        self.html_btn = ttk.Button(buttons, text="4. Save HTML from Clipboard", command=self.capture_html)
        self.html_btn.pack(side="left", padx=6)
        self.pdf_btn = ttk.Button(buttons, text="5. Export PDF", command=self.export_pdf_click)
        self.pdf_btn.pack(side="left", padx=6)

        bottom = ttk.Frame(outer)
        bottom.pack(fill="x")
        ttk.Button(bottom, text="Open Workspace Folder", command=self.open_workspace).pack(side="left")
        ttk.Button(bottom, text="Open Selected YouTube Video", command=self.open_video).pack(side="left", padx=8)
        self.progress_var = tk.StringVar(value="Ready. Select a video to start.")
        ttk.Label(bottom, textvariable=self.progress_var).pack(side="left", padx=12, fill="x", expand=True)

        self.log = tk.Text(outer, height=6, wrap="word", state="disabled", font=("Consolas", 9))
        self.log.pack(fill="x", pady=(8, 0))
        self._log("Ready. Load a playlist or continue from the last saved workspace.")
        self._log(f"Workspace: {WORKSPACE}")

    def _log(self, message: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", message.rstrip() + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def selected_video(self) -> dict[str, Any] | None:
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Select a video", "Pehle playlist mein se ek video select karo.")
            return None
        vid = selected[0]
        return next((v for v in self.data.get("videos", []) if v["id"] == vid), None)

    def on_select(self, _event: Any = None) -> None:
        video = self.selected_video_silent()
        if video:
            self.progress_var.set(f"Selected: {video.get('title', video['id'])}")

    def selected_video_silent(self) -> dict[str, Any] | None:
        selected = self.tree.selection()
        if not selected:
            return None
        vid = selected[0]
        return next((v for v in self.data.get("videos", []) if v["id"] == vid), None)

    def refresh_table(self) -> None:
        selected = self.tree.selection()
        for item in self.tree.get_children():
            self.tree.delete(item)
        videos = self.data.get("videos", [])
        ids = [video["id"] for video in videos]
        indexes = [
            index_artifacts(folder, extension, ids)
            for folder, extension in ((TRANSCRIPTS_DIR, "txt"), (NOTES_DIR, "md"), (HTML_DIR, "html"), (PDF_DIR, "pdf"))
        ]

        def status(stage: int, present: str, absent: str = "Missing") -> str:
            count = len(indexes[stage][video["id"]])
            return "Conflict" if count > 1 else (present if count else absent)

        for video in videos:
            transcript = status(0, "Cached", "Failed" if video.get("transcript_error") else "Missing")
            notes = status(1, "Saved")
            html = status(2, "Saved")
            pdf = status(3, "Exported")
            self.tree.insert("", "end", iid=video["id"], text=video.get("title", video["id"]), values=(transcript, notes, html, pdf))
        for item in selected:
            if self.tree.exists(item):
                self.tree.selection_set(item)
                break
        title = self.data.get("title") or "No playlist loaded"
        self.progress_var.set(f"{title} — {len(self.data.get('videos', []))} video(s)")

    def set_busy(self, value: bool) -> None:
        self.busy = value
        state = "disabled" if value else "normal"
        for button in (self.load_btn, self.fetch_btn):
            button.configure(state=state)
        self.progress_var.set("Working… please wait" if value else "Ready")

    def start_worker(self, function, *args) -> None:
        if self.busy:
            return
        self.set_busy(True)
        def runner():
            try:
                function(*args)
                self.events.put(("done", "Task completed."))
            except Exception as exc:
                self.events.put(("error", str(exc)))
        threading.Thread(target=runner, daemon=True).start()

    def _poll_events(self) -> None:
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "log":
                    self._log(str(payload))
                elif kind == "loaded":
                    if not self._store_playlist(payload):
                        continue
                    self.refresh_table()
                    self._log(f"Loaded {len(self.data.get('videos', []))} video(s): {self.data.get('title', '')}")
                elif kind == "refresh":
                    self.refresh_table()
                elif kind == "done":
                    self.set_busy(False)
                    self.refresh_table()
                    self._log(str(payload))
                elif kind == "error":
                    self.set_busy(False)
                    self.refresh_table()
                    self._log("ERROR: " + str(payload))
                    messagebox.showerror("StudyFlow error", str(payload))
        except queue.Empty:
            pass
        self.root.after(150, self._poll_events)

    def _store_playlist(self, data: dict[str, Any]) -> bool:
        try:
            if self.playlist_damaged:
                backup = back_up_playlist()
                self._log(f"Damaged playlist file backed up: {backup}")
            save_playlist(data)
        except OSError as exc:
            self._log(f"ERROR: Playlist was not saved; the previous file is unchanged. {exc}")
            messagebox.showerror("Playlist not saved", f"Playlist save nahi ho paayi; purani file waise hi hai.\n\n{exc}")
            return False
        self.playlist_damaged = False
        self.data = data
        return True

    def load_playlist_click(self) -> None:
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("Playlist URL required", "YouTube playlist URL paste karo.")
            return
        if self.playlist_damaged and not messagebox.askyesno(
            "Replace damaged playlist file?",
            "Saved playlist.json damaged hai. Continue karne par pehle uska backup workspace folder mein banega, phir nayi playlist save hogi. Continue?",
        ):
            return
        if self.data.get("videos") and url != self.data.get("url"):
            ok = messagebox.askyesno(
                "Replace current playlist?",
                "Is workspace mein ek current playlist track hoti hai. Nayi playlist load karne se current playlist.json replace hoga; existing transcript/notes/PDF files delete nahi hongi. Continue?",
            )
            if not ok:
                return
        self.start_worker(self._load_playlist_worker, url)

    def _load_playlist_worker(self, url: str) -> None:
        self.events.put(("log", "Playlist details fetch ho rahe hain; video files download nahi honge."))
        new_data = fetch_playlist(url)
        old_by_id = {v["id"]: v for v in self.data.get("videos", [])}
        for v in new_data["videos"]:
            old = old_by_id.get(v["id"], {})
            if old.get("transcript_error"):
                v["transcript_error"] = old["transcript_error"]
        self.events.put(("loaded", new_data))
        self.events.put(("log", "Playlist details mil gayi. Ab Fetch Missing Transcripts click kar sakte ho."))

    def fetch_transcripts_click(self) -> None:
        if not self.data.get("videos"):
            messagebox.showinfo("No playlist", "Pehle playlist load karo.")
            return
        self.start_worker(self._fetch_transcripts_worker)

    def _fetch_transcripts_worker(self) -> None:
        videos = list(self.data.get("videos", []))
        cached = 0
        failed = 0
        existing = index_artifacts(TRANSCRIPTS_DIR, "txt", [video["id"] for video in videos])
        for index, video in enumerate(videos, start=1):
            if existing[video["id"]]:
                cached += 1
                continue
            self.events.put(("log", f"[{index}/{len(videos)}] Transcript: {video.get('title', video['id'])}"))
            try:
                transcript = fetch_transcript_text(video["id"])
                header = f"TITLE: {video.get('title', '')}\nURL: {video.get('url', video_url(video['id']))}\nVIDEO ID: {video['id']}\n\n"
                write_text(artifact_target(TRANSCRIPTS_DIR, video, "txt"), header + transcript + "\n")
                video["transcript_error"] = ""
                self.events.put(("log", f"  Saved transcript ({len(transcript):,} characters)."))
            except Exception as exc:
                video["transcript_error"] = str(exc)[:350]
                failed += 1
                self.events.put(("log", f"  FAILED: {video['transcript_error']}"))
            save_playlist(self.data)
            self.events.put(("refresh", None))
            time.sleep(0.35)
        self.events.put(("log", f"Transcript run finished. Already cached: {cached}; newly failed: {failed}. Videos with captions blocked/unavailable may need manual transcript download."))

    @reports_file_conflicts
    def prepare_chatgpt(self) -> None:
        video = self.selected_video()
        if not video:
            return
        transcript_path = find_artifact(TRANSCRIPTS_DIR, video, "txt")
        if not transcript_path:
            messagebox.showwarning("Transcript missing", "Is video ka transcript cache nahi hai. Fetch Missing Transcripts run karo.")
            return
        prompt = read_text(PROMPT1_FILE).strip()
        transcript = read_text(transcript_path)
        combined = (
            prompt + "\n\n" + "VIDEO TITLE: " + video.get("title", "") + "\n" +
            "VIDEO URL: " + video.get("url", video_url(video["id"])) + "\n\n" +
            "BEGIN TRANSCRIPT\n" + transcript + "\nEND TRANSCRIPT\n"
        )
        try:
            clipboard_copy(combined)
            webbrowser.open(CHATGPT_URL)
            self._log(f"Copied Prompt 1 + transcript for: {video.get('title', video['id'])}")
            messagebox.showinfo("Ready for ChatGPT", "Prompt + transcript clipboard mein copy ho gaya. ChatGPT tab mein paste (Ctrl+V), submit karo. Output aane ke baad poora answer copy karke StudyFlow mein 'Save Notes from Clipboard' click karo.")
        except Exception as exc:
            messagebox.showerror("Clipboard error", str(exc))

    def _choose_notes_target(self, lecture_ids: tuple[str, ...]) -> dict[str, Any] | None:
        """Resolve which lecture copied notes belong to, or None to cancel."""
        if len(lecture_ids) > 1:
            messagebox.showerror(
                "Conflicting lecture IDs",
                "Copied notes mein ek se zyada lecture IDs hain:\n" + "\n".join(lecture_ids) +
                "\n\nKuch save nahi hua. Sirf ek lecture ke notes copy karke retry karo.",
            )
            return None
        if not lecture_ids:
            selected = self.selected_video()
            if selected and messagebox.askyesno(
                "No lecture ID found",
                f"Copied notes mein lecture ID nahi hai. Kya ye notes isi lecture ke hain?\n\n{selected.get('title', selected['id'])}",
            ):
                return selected
            return None

        tagged = next((v for v in self.data.get("videos", []) if v["id"] == lecture_ids[0]), None)
        if tagged is None:
            messagebox.showerror(
                "Unknown lecture ID",
                f"Notes ki lecture ID current playlist mein nahi hai: {lecture_ids[0] or '(empty)'}\n\n"
                "Kuch save nahi hua. Sahi playlist load karo, ya notes mein ID check karo.",
            )
            return None
        selected = self.selected_video_silent()
        if selected and selected["id"] == tagged["id"]:
            return tagged
        selected_title = selected.get("title", selected["id"]) if selected else "(none)"
        if messagebox.askyesno(
            "Notes belong to another lecture",
            f"Ye notes is lecture ke hain:\n{tagged.get('title', tagged['id'])}\n\n"
            f"Selected lecture:\n{selected_title}\n\nNotes ko unke sahi lecture mein save karein?",
        ):
            return tagged
        return None

    @reports_file_conflicts
    def capture_notes(self) -> None:
        try:
            parsed = parse_notes(clipboard_paste())
            notes = parsed.markdown
            if len(notes) < 80:
                messagebox.showwarning("Clipboard looks short", "Clipboard text bahut chhota hai. ChatGPT ka poora notes output copy karo, phir retry karo.")
                return
            video = self._choose_notes_target(parsed.lecture_ids)
            if not video:
                return
            title = video.get("title", video["id"])
            target = artifact_target(NOTES_DIR, video, "md")
            if target.exists() and not messagebox.askyesno("Overwrite notes?", f"Lecture: {title}\n\nNotes file already exists:\n{target.name}\nReplace it with clipboard content?"):
                return
            write_text(target, notes + "\n")
            self.refresh_table()
            if self.tree.exists(video["id"]):
                self.tree.selection_set(video["id"])
                self.tree.see(video["id"])
            self._log(f"Saved ChatGPT notes: {target.name}")
            messagebox.showinfo("Notes saved", f"Notes saved successfully for:\n{title}\n\n{target}")
        except IncompleteNotesError:
            messagebox.showwarning("Notes look incomplete", "Copied notes ka Markdown block band nahi hua, isliye response adhoora ho sakta hai. Kuch save nahi hua. Poora response copy karke retry karo.")
        except ArtifactConflictError:
            raise
        except Exception as exc:
            messagebox.showerror("Could not save notes", str(exc))

    @reports_file_conflicts
    def prepare_gemini(self) -> None:
        video = self.selected_video()
        if not video:
            return
        notes_path = find_artifact(NOTES_DIR, video, "md")
        if not notes_path:
            messagebox.showwarning("Notes missing", "Pehle ChatGPT output ko clipboard se notes ke roop mein save karo.")
            return
        prompt = read_text(PROMPT2_FILE).strip()
        notes = remove_lecture_markers(read_text(notes_path))
        combined = (
            prompt + "\n\n" +
            "SOURCE NOTES BEGIN\n" + notes + "\nSOURCE NOTES END\n"
        )
        try:
            clipboard_copy(combined)
            webbrowser.open(GEMINI_URL)
            self._log(f"Copied Prompt 2 + notes for: {video.get('title', video['id'])}")
            messagebox.showinfo("Ready for Gemini", "Exact notebook prompt + saved notes clipboard mein copy hain. Gemini mein paste (Ctrl+V), submit karo. HTML response poora copy karke 'Save HTML from Clipboard' click karo.")
        except Exception as exc:
            messagebox.showerror("Clipboard error", str(exc))

    @reports_file_conflicts
    def capture_html(self) -> None:
        video = self.selected_video()
        if not video:
            return
        try:
            raw = clipboard_paste()
            html = extract_html_from_clipboard(raw)
            target = artifact_target(HTML_DIR, video, "html")
            if target.exists() and not messagebox.askyesno("Overwrite HTML?", f"HTML file already exists:\n{target.name}\nReplace it?"):
                return
            write_text(target, html)
            self.refresh_table()
            self._log(f"Saved Gemini HTML: {target.name}")
            messagebox.showinfo("HTML saved", f"HTML saved successfully:\n{target}\n\nAb Export PDF click karo.")
        except ArtifactConflictError:
            raise
        except Exception as exc:
            messagebox.showerror("Could not save HTML", str(exc))

    @reports_file_conflicts
    def export_pdf_click(self) -> None:
        video = self.selected_video()
        if not video:
            return
        html_path = find_artifact(HTML_DIR, video, "html")
        if not html_path:
            messagebox.showwarning("HTML missing", "Pehle Gemini HTML output save karo.")
            return
        pdf_path = artifact_target(PDF_DIR, video, "pdf")
        if pdf_path.exists() and not messagebox.askyesno("Overwrite PDF?", f"PDF already exists:\n{pdf_path.name}\nReplace it?"):
            return
        self.start_worker(self._export_pdf_worker, html_path, pdf_path, video.get("title", video["id"]))

    def _export_pdf_worker(self, html_path: Path, pdf_path: Path, title: str) -> None:
        self.events.put(("log", f"Creating A4 PDF for {title}..."))
        export_html_to_pdf(html_path, pdf_path)
        self.events.put(("log", f"PDF exported: {pdf_path}"))

    def open_workspace(self) -> None:
        path = str(WORKSPACE)
        try:
            if os.name == "nt":
                os.startfile(path)  # type: ignore[attr-defined]
            elif os.uname().sysname == "Darwin":
                import subprocess
                subprocess.Popen(["open", path])
            else:
                import subprocess
                subprocess.Popen(["xdg-open", path])
        except Exception as exc:
            messagebox.showerror("Open folder failed", str(exc))

    def open_video(self) -> None:
        video = self.selected_video()
        if video:
            webbrowser.open(video.get("url", video_url(video["id"])))


def main() -> None:
    root = tk.Tk()
    try:
        ttk.Style().theme_use("vista" if os.name == "nt" else "clam")
    except tk.TclError:
        pass
    StudyFlowApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
