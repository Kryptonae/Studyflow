# StudyFlow tutorial video plan

This document contains a complete Hinglish script, shot list and upload checklist for a 8–10 minute tutorial. Replace every `<...>` placeholder before recording.

## Goal

By the end of the video, a viewer should be able to:

1. Install StudyFlow on Windows.
2. Load a YouTube playlist.
3. Fetch transcripts.
4. Generate notes with ChatGPT.
5. Generate handwritten notebook HTML with Gemini.
6. Export a clean A4 PDF.

## YouTube metadata

### Title options

- `StudyFlow: YouTube Playlist se Handwritten Notes PDF kaise banaye | Python Project`
- `I Built a Python App That Turns YouTube Playlists into Notes PDF`
- `YouTube Playlist to Notes PDF | StudyFlow Python Tutorial`

### Description

```text
StudyFlow ek Python desktop app hai jo YouTube playlist se structured notes aur handwritten-style notebook PDF banata hai.

Is video mein main dikhaunga:
00:00 Intro
00:35 StudyFlow kya karta hai
01:20 App demo
02:30 Setup aur installation
03:30 Playlist load karna
04:20 Transcripts fetch karna
05:10 ChatGPT se notes banana
06:30 Gemini se handwritten HTML banana
07:50 PDF export karna
08:40 Important limitations
09:20 Outro

Features:
- YouTube playlist support
- Transcript caching
- Editable prompts
- ChatGPT notes
- Gemini handwritten notebook HTML
- A4 PDF export
- No API key required
- No video download

Source code: <GitHub repo link>
Tutorial document: <GitHub repo link>/blob/main/docs/TUTORIAL.md

Note: StudyFlow videos download nahi karta. Isse personal study ke liye use karein aur YouTube, OpenAI aur Google ke terms ka respect karein.

#Python #StudyFlow #ChatGPT #Gemini #YouTubeNotes #Automation
```

### Tags

```text
studyflow, python project, youtube playlist notes, chatgpt notes generator, gemini handwritten notes, youtube to pdf, study automation, python tkinter app, notes pdf, handwritten notes pdf, python project ideas, study workflow
```

## Before recording

- [ ] Use a fresh clone of the repository, not your personal working folder.
- [ ] Keep a real 2–3 video educational playlist ready for the demo.
- [ ] Clear or back up `StudyFlow_Workspace/` so the demo starts from a clean state.
- [ ] Sign in to ChatGPT and Gemini in the browser you will show.
- [ ] Turn off notifications and close unrelated tabs.
- [ ] Hide bookmarks, email addresses, API keys and personal chats.
- [ ] Record at 1920×1080 or 2560×1440 with a readable terminal font.
- [ ] Test the microphone and record a 10-second sample.
- [ ] Increase Windows display scaling if the UI looks small in the recording.
- [ ] Have the GitHub repository page open in a tab for the outro.
- [ ] Prepare a finished PDF to show at the end.

## Storyboard

| Time | Screen | Voiceover focus |
| --- | --- | --- |
| 0:00 | Face cam or app window + title card | Hook: “Playlist se notes banane mein hours lagte hain.” |
| 0:30 | App window | What StudyFlow does and what it does not do |
| 1:10 | Quick demo montage | Show input playlist and final PDF |
| 1:50 | GitHub README | Features and project structure |
| 2:30 | Terminal / File Explorer | Install with `setup.bat` |
| 3:30 | App | Load playlist |
| 4:20 | App + log | Fetch transcripts and explain caching |
| 5:10 | App + ChatGPT | Prompt 1, paste, submit, copy answer |
| 6:30 | App + Gemini | Prompt 2, paste, submit, copy HTML |
| 7:50 | App + PDF viewer | Export PDF and inspect pages |
| 8:40 | App + README | Limitations and responsible use |
| 9:20 | GitHub page | Outro and call to action |

## Script

### 0:00 — Hook

> Namaste doston. Agar aap YouTube se padhte hain, to ek problem pakka aati hogi: lecture dekhne ke baad notes banane baithte hain, aur pura interest khatam ho jata hai. Aaj main aapko apna Python project dikhata hoon — StudyFlow. Ye ek YouTube playlist ko structured notes aur handwritten notebook PDF mein badal deta hai. Aur haan, isme koi API key ya paid AI plan ki zaroorat nahi hai.

Show the finished PDF on screen.

### 0:30 — What StudyFlow does

> StudyFlow ka kaam simple hai. Aap ek YouTube playlist ka link paste karte hain. App playlist ke saare videos ki list bana leta hai. Phir wo available captions ko transcript ke roop mein save karta hai. Uske baad aapko sirf do AI steps karne hain: ChatGPT se notes banwana, aur Gemini se handwritten HTML banwana. Aakhri step mein app us HTML ko A4 PDF mein export kar deta hai.

> Ek important baat: ye app video download nahi karta, aur na hi aapke ChatGPT ya Gemini account ko automate karta hai. Aap khud prompt paste karte hain aur output copy karte hain. Isliye ye free hai aur aapke control mein rehta hai.

### 1:10 — Demo montage

> Ye raha quick demo. Playlist load hui, transcripts cache hue, ChatGPT ne notes diye, Gemini ne handwritten pages banaye, aur yahan hai final PDF. Ab main step by step dikhata hoon.

Show a 15–20 second fast-forward montage of the table updating and the PDF opening.

### 1:50 — Repository and features

> Project GitHub par available hai. README mein setup, usage aur troubleshooting sab likha hua hai. Code Python mein hai, UI Tkinter ka hai, playlist ke liye yt-dlp, transcripts ke liye youtube-transcript-api, aur PDF ke liye Playwright use hua hai.

> Prompts alag text files mein hain, isliye aap code chhede bina notes ka style aur notebook ka design change kar sakte hain.

### 2:30 — Installation

> Setup ke liye Python 3.10 ya usse naya version chahiye. Install karte waqt “Add Python to PATH” zaroor tick karein. Phir repository clone karein.

Show:

```bat
git clone <repo-url>
cd studyflow
setup.bat
```

> `setup.bat` virtual environment banata hai, requirements install karta hai, aur PDF export ke liye Chromium download karta hai. Internet chahiye hoga. Jab setup complete ho jaye, `run.bat` double-click karein.

Show app opening.

### 3:30 — Load a playlist

> Ab app mein playlist ka URL paste karke “Load / Refresh Playlist” click karein. App video titles aur IDs fetch karega, lekin videos download nahi karega. List yahan table mein aa jayegi.

Show table filling. Point at the status columns.

### 4:20 — Transcripts

> Ab “Fetch Missing Transcripts” click karein. App har video ke liye available English ya Hindi captions fetch karta hai aur local cache mein save karta hai. Agar transcript pehle se saved hai, to dobara fetch nahi hoga.

> Agar kisi video par captions disabled hain, to log mein error aayega. App us video ko skip nahi karta, balki bata deta hai. Aise video ke liye aap manually transcript arrange kar sakte hain.

Show the log and the “Cached” status.

### 5:10 — ChatGPT notes

> Ab ek video select karein aur pehla button click karein: “Copy Prompt 1 + Open ChatGPT”. App prompt aur transcript dono clipboard mein copy kar deta hai aur ChatGPT khol deta hai.

> ChatGPT mein Ctrl+V karke submit karein. Jab answer complete ho jaye, poora answer copy karein — adhoora copy mat karein.

Show the answer and copying it.

> Ab StudyFlow mein wapas aayein, wahi video selected rakhein, aur “Save Notes from Clipboard” click karein. Notes Markdown file ke roop mein save ho jayenge.

Show the “Saved” status in the Notes column.

### 6:30 — Gemini handwritten HTML

> Ab teesra button: “Copy Prompt 2 + Open Gemini”. Is baar app notes ke saath handwritten notebook wala prompt copy karta hai. Gemini mein paste karke submit karein.

> Gemini HTML response dega. Poora response copy karein, including `<!DOCTYPE html>` aur closing `</html>` tag. Phir StudyFlow mein “Save HTML from Clipboard” click karein. App check karta hai ki HTML complete hai ya nahi.

Show the HTML being saved and the “Saved” status.

### 7:50 — PDF export

> Aakhri step: “Export PDF”. App headless Chromium mein HTML render karta hai aur A4 PDF banata hai. PDF file workspace ke `pdf` folder mein save hoti hai.

Open the PDF and scroll through two or three pages.

> PDF kholkar zaroor check karein. Gemini ka layout kabhi-kabhi page break mein gadbad kar sakta hai. Agar problem ho, to HTML dobara generate karein aur Prompt 2 ke page-break rules follow karne ko bolein.

### 8:40 — Limitations

> Kuch cheezein clear kar doon. YouTube captions hamesha available nahi hote. AI websites apna UI badal sakti hain. Aur AI ka output hamesha perfect nahi hota, isliye final PDF print karne se pehle check karein. Ye project personal study ke liye hai; YouTube, ChatGPT aur Gemini ke terms ka respect karein.

### 9:20 — Outro

> Agar aapko project useful laga, to GitHub par star kar dena. Code, setup instructions aur tutorial document description mein hain. Agar aap chahte hain ki main isme API-based automation, batch processing ya installer add karoon, to comment mein batao. Milte hain next video mein.

Show the repository page and the star button.

## Thumbnail idea

- Split screen: YouTube playlist on the left, handwritten PDF on the right.
- Big text: `YOUTUBE → NOTES PDF`.
- Small badge: `NO API KEY`.
- Use the app's actual screenshot in the background, slightly blurred.

## Editing notes

- Cut dead time while ChatGPT/Gemini is generating; use a 2–4 second time-lapse.
- Zoom into buttons and status columns when explaining them.
- Add captions for commands and file paths.
- Keep the full demo under 10 minutes.
- Add a chapter marker at every major step.
- Do not show personal playlists, email addresses or private AI chats.

## Upload checklist

- [ ] Title and description pasted.
- [ ] GitHub link updated in the description.
- [ ] Chapters added.
- [ ] Thumbnail uploaded.
- [ ] End screen and pinned comment added.
- [ ] Video added to a relevant playlist.
- [ ] Repository README updated with the video link.
- [ ] Tested all links in an incognito window.
