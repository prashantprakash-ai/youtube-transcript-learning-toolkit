---
name: study-send
description: Build one study-context file (metadata, links, full transcripts, tutor instructions) from captured videos and hand it to ChatGPT Study mode or Claude to learn and practise there. Use when the user says "send these videos to ChatGPT/Claude", "study this topic", "load the playlist into a chat", or names videos or a topic to study.
---

# Send to a tutor chat

**Repo root:** the folder where you cloned this repo. `cd` there first. Works from the **Claude desktop app / CLI on the user's Mac**. It does **not** work from Claude Code on the web: that runs in a cloud sandbox with no access to these files or to the user's Chrome.

Learning and practice happen in the other chat, not here. This skill only gets the full context there.

## Steps

1. **Resolve the selection** from what the user said. Selectors combine: `--ids`, `--urls` (any YouTube link form) or `--all` choose the starting set, and `--topic <tag>`, `--channel <author substring>`, `--query <title words>` and `--since YYYY-MM-DD` (capture date) narrow it. Examples: "these three links" -> `--urls "..."`; "everything by Demo Channel" -> `--channel "Demo Channel"`; "prompt engineering roundtables" -> `--topic prompt-engineering --query roundtable`. Topic tags are listed in `INDEX.md`. Videos not in `sources/` are not captured: the script reports them as skipped, so tell the user and offer `learn-video-transcribe`; don't silently drop them.
2. **Build the file** (no AI step, takes a second):
   `python3 scripts/build_study_context.py <selectors> --title "<Name>" [--timestamps]`
   It writes `exports/study-context/<slug>.md` with tutor instructions, per-video metadata and link, and the full transcript. Missing metadata is fetched automatically.
3. **Report** the path, size, word count and video list in two lines. About 15,000 words (90 KB) was the largest file tried. If the user's chat rejects a big file, split with several runs using fewer `--ids`.
4. **Hand off.** Ask which destination if not stated, then:
   - **Manual (default):** give the absolute path and the open-link: ChatGPT Study is `https://chatgpt.com/studymode` (a plain chat; Study is not available in Projects, GPTs or Temporary Chats); Claude is `https://claude.ai/new`. The user attaches the file and sends. The file already contains the instructions and the opening question.
   - **Browser (only on a clear yes):** use Claude in Chrome. `tabs_context_mcp` first, open the destination in a new tab, check the user is signed in (if a login page shows, stop and ask them to sign in; never enter credentials), attach the file with the file-upload tool, and type nothing but the opening line from the file. **Stop before sending** and ask the user to confirm or press send. Untested as of 2026-10-18: report honestly if attaching fails and fall back to the manual path.
5. **Record it**: append one line to `exports/study-context/SENT.md` (date, destination, title, video count), and set `status: to-apply` on those sources only if the user asks.

## Rules

- The file leaves the Mac only through the user's own action or an explicit yes in the current session. Transcripts go to a third party: say that once when offering the browser route.
- Never add other personal detail to the file (employer, compensation, health, finances). The instructions stay as generated.
- Don't paraphrase or edit the transcripts.
