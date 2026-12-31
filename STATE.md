# Development state

Update this file after each milestone.

## Milestones

| Milestone | Status | Scope |
| --- | --- | --- |
| 1. Safe import and storage | In review | Lecture ID checks, file lookup by video ID, damaged `playlist.json` recovery, atomic saves, automated tests, Windows and Linux CI |

## Not verified yet

- Loading a real YouTube playlist and fetching real captions with this revision
- PDF export (no automated coverage; no font-loading or clipping checks)
- Running against an existing personal workspace

## Known gaps

- Prompt 1 is generic and does not request a lecture ID, so untagged imports need manual confirmation.
- Only one playlist is tracked at a time.
- Gemini HTML is not checked against the selected lecture.
