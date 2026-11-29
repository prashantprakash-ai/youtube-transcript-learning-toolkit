---
name: learn-view
description: Show everything captured and learned, organized by day, week, month, year, author/channel, topic or status, with key points and action items per video. Also writes the per-video briefs that fill it in and synthesizes a topic across videos. Use when the user says "show what I learned", "learning view", "what did I watch this month/by this channel/on this topic", "brief these videos", "synthesize <topic>", or asks for an overview over time.
---

# Learning view

**Repo root:** the folder where you cloned this repo. `cd` there first. Desktop app / CLI on the user's Mac only (the web app can't see these files).

Two kinds of information, kept apart on purpose:
- **Free and instant (no AI):** what was captured, when, channel, length, topics, status. Built by a script.
- **Written by you once per video (AI):** the takeaway, what is discussed, key points, action items. Stored in `briefs/<slug>.md` and reused forever.

## 1. Show the view (default)

```
python3 scripts/learn_view.py [--fetch-missing]
```
Writes `exports/library-index.json` (one complete record per video) and `exports/learning-library.html`, one self-contained offline page. The page opens on groups, not filters: a toggle switches Themes, Authors and Months, each group card shows its video count, hours, how many have notes and a written summary where one exists. A group opens to its summary and its video list. Each video has Notes, Transcript and Details tabs and one-tap Copy transcript, Copy details and Copy both; each group has a Copy panel (instructions, details, transcripts) for ChatGPT or Claude. Rebuild after any capture or brief. For the phone, publish the same file with the Artifact tool only when asked.

"When" means the **captured** date by default (the page can switch to the YouTube **upload** date). The true watch day is only known for videos captured from the user's history page on that day; don't claim otherwise.

## 2. Notes for every video (automatic)

Notes are written at capture by `scripts/brief_video.py` (see `learn-video-transcribe`), so a healthy library has none missing. To backfill any gap: `python3 scripts/brief_video.py --missing` (one Claude request per video, run it in the background and report progress), or `python3 scripts/brief_video.py <id> --force` to redo one. The note format is fixed: `# Takeaway`, `## Key takeaways`, `## Discussed`, `## Key points`, `## Actions` (`- [ ]` items). If you already read a transcript, you may write its note directly in that format. When the user finishes an action, flip its `- [ ]` to `- [x]`. After any change run `python3 scripts/learn_view.py`.

## 3. Synthesize a topic across videos (on request)

Read the briefs for that topic (not the transcripts) and write `synthesis/<topic>.md`, and add the group's entry to `synthesis/summaries.json` (key `theme:<name>` or `author:<name>`, with `line`, `bottom` (short bullet items), `takeaways`, `agreements`, `disagreements`, `gaps`, `basis` and `updated`) so the library page shows it: **What I believe now** (3 to 6 lines), **Techniques** (with the videos they come from), **Where videos disagree or repeat**, **Open questions**, and a dated list of the videos. Add a link from `INDEX.md` only if the user wants.

## Reading across time
For "what did I learn in October / this week", run the view, then answer from the briefs of the videos in that range: themes, the 3 best ideas, open actions. If any video in the range lacks a note, run the backfill first.

## Key takeaways (required)

Every video brief includes `## Key takeaways` with 3–5 concise, source-grounded lessons, separate from detailed key points and actions. Preserve caveats; label advice and uncertain claims accurately. The HTML library displays Key takeaways first in each video’s Notes tab and in every group. For group synthesis, save a `takeaways` array in `synthesis/summaries.json`, attributing lessons to the relevant videos. Existing briefs may use their first key points as a fallback until revised; do not invent missing lessons. After changes, rebuild with `python3 scripts/learn_view.py` and verify the generated HTML.

## Across-video synthesis (required)

Show a library-wide synthesis and theme-level synthesis alongside individual video notes. Use short bullet lists for key takeaways, agreement, differences/tradeoffs and gaps; name the source videos for each lesson. Synthesis combines and compares ideas rather than concatenating individual takeaways. Store `library:all` and `theme:<name>` entries in `synthesis/summaries.json` with `takeaways`, `agreements`, `disagreements`, `gaps`, `basis` and `updated`. Base comparisons on saved briefs; disclose that basis and weak or shared-author evidence. A single-video group has no across-video synthesis. After captures or brief revisions, refresh affected theme and library syntheses before calling the library complete. Write readable bullet lists, not dense paragraphs.

## Expandable subsections

Render every content subsection (video notes, key takeaways, synthesis, agreement, differences and gaps) with native `<details>` / `<summary>` controls. Keep short bullet lists inside. Key takeaways start expanded; other subsections start collapsed. Preserve keyboard access and subtle right-aligned +/− indicators inside the header (hide native triangle markers) when rebuilding the HTML.

## Agent compatibility

Claude Code and Codex share these skill files and the same project scripts/data. Use the current agent’s available tools for shell, browsing and file access. Claude-specific APIs are not portable capabilities; report missing equivalents honestly. `brief_video.py` currently invokes the Claude CLI even when launched from Codex; writing a brief directly after reading the transcript avoids that extra Claude call.

