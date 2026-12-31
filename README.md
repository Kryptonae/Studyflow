# StudyFlow

**Turn a YouTube playlist into structured notes and handwritten-style notebook PDFs.**

StudyFlow is a Python desktop app that handles the repetitive parts of a study workflow: playlist discovery, transcript caching, prompt assembly, clipboard capture, file storage and A4 PDF export. You stay in control of ChatGPT and Gemini, so the project needs **no API keys, no paid AI calls and no video downloads**.

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D4?logo=windows&logoColor=white)](#quick-start-windows)
![No API key required](https://img.shields.io/badge/API%20key-not%20required-brightgreen)

## How it works

```mermaid
flowchart LR
    A[YouTube playlist URL] --> B[Load video list]
    B --> C[Fetch and cache transcripts]
    C --> D[Prompt 1 + transcript to clipboard]
    D --> E[ChatGPT generates structured notes]
    E --> F[Save notes from clipboard]
    F --> G[Prompt 2 + notes to clipboard]
    G --> H[Gemini generates handwritten HTML]
    H --> I[Save HTML from clipboard]
    I --> J[Export A4 PDF with Playwright]
```

The app automates file handling and prompt preparation. The two AI steps are intentionally manual: you paste into ChatGPT/Gemini, then copy the finished answer back into StudyFlow. That keeps the workflow free, avoids API billing and leaves you in control of the output.

## Features

- **Playlist loader** — reads a YouTube playlist with `yt-dlp` and saves the video list locally.
- **Transcript cache** — fetches English / English-India / Hindi captions with `youtube-transcript-api` and never re-fetches a cached transcript.
- **Reusable prompts** — edit `prompts/prompt1.txt` and `prompts/prompt2.txt` without touching Python.
- **One-click AI handoff** — copies the prompt plus source text and opens the right website.
- **Clipboard capture** — saves ChatGPT notes as Markdown and validates Gemini HTML before writing it.
- **PDF export** — renders the saved HTML to A4 PDF through headless Chromium.
- **Progress table** — shows Transcript, Notes, HTML and PDF status for every video.
- **Resume anytime** — the workspace persists between sessions, so you can process a playlist over multiple days.
- **Local-first** — no accounts, telemetry, uploads or API keys.

## Quick start (Windows)

### Requirements

- Windows 10/11
- Python 3.10 or newer, installed with the **Add Python to PATH** option
- Internet access for package installation and AI websites
- A browser where you are signed in to ChatGPT and Gemini

### Install

1. Clone or download the repository.
2. Double-click **`setup.bat`** and wait for the Python packages and Chromium to install.
3. Double-click **`run.bat`**.

### Manual install

```bat
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m playwright install chromium
.venv\Scripts\python.exe studyflow.py
```

## Usage

1. Paste a YouTube playlist URL and click **Load / Refresh Playlist**.
2. Click **Fetch Missing Transcripts**. Videos without accessible captions are reported in the log.
3. Select a video, then click **1. Copy Prompt 1 + Open ChatGPT**. Paste and submit in ChatGPT.
4. Copy ChatGPT's complete answer, return to StudyFlow and click **2. Save Notes from Clipboard**. If the notes contain a lecture ID, StudyFlow checks it before saving (see [Lecture IDs](#lecture-ids)).
5. Click **3. Copy Prompt 2 + Open Gemini**. Paste and submit in Gemini.
6. Copy Gemini's complete HTML answer and click **4. Save HTML from Clipboard**.
7. Click **5. Export PDF**.

Repeat steps 3–7 for each video. The table updates after every step so you always know what is missing.

## Lecture IDs

Notes can end with a line such as `<!-- studyflow:Bn56WahG_t0 -->`, where the value is the YouTube video ID. StudyFlow uses it to save the notes to the right lecture:

- If the ID belongs to a different lecture from the selected one, StudyFlow asks before saving to the matching lecture.
- If there is no ID, StudyFlow asks you to confirm the selected lecture.
- If the ID is not in the current playlist, or there are several different IDs, nothing is saved.

An outer four-backtick `markdown` block is removed on import; code blocks inside the notes are kept. The bundled Prompt 1 asks ChatGPT for this format and fills in the ID of the selected lecture. It asks for simple English notes whatever the lecture's language is.

## Where files are saved

Everything is stored next to the app in `StudyFlow_Workspace/`:

```text
StudyFlow_Workspace/
├── playlist.json        Playlist metadata and progress state
├── transcripts/         Cached transcript .txt files
├── notes/               ChatGPT notes .md files
├── html/                Gemini HTML .html files
└── pdf/                 Exported A4 PDFs
```

File names start with the YouTube video ID, for example `EH3vGeqeIAo_javascript-backend-roadmap.md`. Files are matched by this ID, so they stay linked when a video title changes. The workspace is listed in `.gitignore` and is never uploaded to GitHub.

## Project structure

```text
studyflow.py             Main Tkinter application and workflow logic
notes_import.py          Lecture ID and Markdown wrapper parsing
notes_prompt.py          Fills Prompt 1 with the lecture details and transcript
prompts/prompt1.txt      Notes-generation prompt for ChatGPT
prompts/prompt2.txt      Handwritten-notebook HTML prompt for Gemini
setup.bat                One-time Windows setup
run.bat                  Windows launcher
requirements.txt         Python dependencies
requirements-dev.txt     Test dependencies
tests/                   Automated tests
STATE.md                 Milestones, known gaps and unverified areas
docs/TUTORIAL.md         Tutorial video script and YouTube metadata
.github/workflows/ci.yml Syntax check and tests on Linux and Windows
```

## Customizing the prompts

Open `prompts/prompt1.txt` or `prompts/prompt2.txt` in any text editor. Changes apply the next time you copy the prompt. Prompt 1 controls the style of the structured notes. Prompt 2 controls the handwritten notebook layout, colors, page size and PDF rules. Keep the HTML instructions intact if you want reliable PDF export.

StudyFlow replaces these placeholders in Prompt 1:

| Placeholder | Value |
| --- | --- |
| `{{video_id}}` | YouTube video ID of the selected lecture |
| `{{video_title}}` | Lecture title |
| `{{transcript}}` | Cached transcript |
| `{{transcript_words}}` | Approximate transcript length in words |

They are optional. Without `{{transcript}}`, StudyFlow adds the title, URL and transcript after your prompt, as earlier versions did. To let a custom prompt use automatic lecture matching, tell ChatGPT to end the notes with `<!-- studyflow:{{video_id}} -->`.

### Keeping a customized prompt when updating

StudyFlow never edits the prompt files, but an update can include a newer `prompt1.txt`. If you customized yours, copy it somewhere safe before updating and put it back afterwards. With Git, `git pull` stops instead of overwriting a file you changed; if you replace the folder from a ZIP, the backup is your only copy.

## Tutorial video

A complete shot-by-shot tutorial script, recording checklist, YouTube title/description and tags are in [docs/TUTORIAL.md](docs/TUTORIAL.md). Add the final video link here once it is published.

## Roadmap

- [ ] Optional API mode for fully automated notes and HTML generation
- [ ] Batch queue for processing every video in a playlist
- [ ] Deterministic local PDF template to reduce HTML pagination issues
- [ ] Import a single video URL without creating a playlist
- [ ] Configurable notes language: English (current default), Hindi or Hinglish
- [ ] Settings dialog for prompts and output folders
- [ ] PyInstaller build and signed Windows release
- [ ] Automated tests for HTML validation and PDF export

## Limitations

- YouTube captions may be disabled, region-restricted, rate-limited or temporarily unavailable. StudyFlow reports failures but cannot guarantee a transcript for every video.
- The transcript library is a cache of available captions, not a copy of the video.
- AI websites can change their UI or output format at any time. Copy the **complete** response before saving.
- PDF pagination depends on the HTML/CSS returned by Gemini. Always inspect a PDF before printing.
- This project does not download videos, bypass DRM or automate AI websites. Use it for personal study and respect the terms of YouTube, OpenAI and Google.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `python` / `py` is not recognized | Reinstall Python with **Add Python to PATH** enabled, then reopen the terminal. |
| Playwright says Chromium is missing | Run `.venv\Scripts\python.exe -m playwright install chromium`. |
| Clipboard error | Launch the app with `run.bat`; avoid running it from a restricted environment. |
| Transcript failed | The video may have no captions or YouTube may be rate-limiting requests. Try again later or use another video. |
| `yt-dlp` errors | Update it with `.venv\Scripts\python.exe -m pip install -U yt-dlp`. |
| Gemini HTML is rejected | Copy the entire response, including `<!DOCTYPE html>` and the closing `</html>` tag. |
| A status shows **Conflict** | Two files start with the same video ID. Keep the correct one and move the other out of that folder. |
| Playlist file damaged | Fix `playlist.json` and restart, or load the playlist URL again. The damaged file is kept as `playlist.damaged-<time>.json`. |
| PDF has awkward page breaks | Regenerate the HTML and ask Gemini to follow the page-break rules in Prompt 2. |

## Running the tests

```bat
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest
```

Tests use temporary folders and never touch `StudyFlow_Workspace/`.

## Contributing

Issues and pull requests are welcome. Please keep changes focused, test the app on Windows, and do not commit files from `StudyFlow_Workspace/`.

## License

[MIT](LICENSE)
