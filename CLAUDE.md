# CLAUDE.md

This folder is a set of learning skills for Claude Code, plus the Python scripts behind them. The skills live in `.claude/skills/`. Run everything from this folder.

## When a session starts

If the user has not asked for anything specific, tell them how to begin in three lines and wait:

1. Paste a YouTube link (or a playlist or an article) and say "save this".
2. Type `/learn-ask` for a guide to all the skills.
3. Run `./demo.sh` first to see the finished library without capturing anything.

## The skills

- `learn-video-transcribe`: save a video or playlist as a transcript, with a short note.
- `learn-article`: save an article the same way.
- `learn-view`: browse everything saved by day, month, channel, topic or theme, and synthesize across videos.
- `learn-apply`: turn a method from something saved into a tracked change to the user's own work.
- `study-send`: bundle chosen videos into one file for a tutor chat in ChatGPT or Claude.
- `learn-send`: put the whole library page into a ChatGPT or Claude project, or a local agent session.
- `learn-ask`: explain the skills and recommend one.

Match the user's plain request to a skill. Read that skill's `SKILL.md` before acting, and read only that one.

## Rules

- Do mechanical work with the scripts, not by calling a model. Only note writing and note checking use a model.
- Ask before using Chrome cookies for captions (`YTDLP_COOKIES_BROWSER=chrome`), once per session. Never print or copy cookie values.
- `sources/`, `briefs/`, `metadata/` and `exports/` hold the user's captured content and stay out of git. Never add them to a commit.
- Notes and syntheses are written from transcripts. Do not present them as verified facts.
- Nothing leaves the machine except through the user's own action or an explicit yes in the current session.
