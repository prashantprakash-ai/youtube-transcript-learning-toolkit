---
name: learn-ask
description: Explain the learning skills in this repo and recommend the right one, with a ready-to-use example. Use on /learn-ask, $learn-ask, or questions about how to capture, browse, synthesize, study or apply saved videos and articles. It teaches the workflow; subject tutoring belongs in the selected skill.
---

# Learn ask

Help the user choose and use the learning skills. Keep answers short and concrete. It recommends a skill and does not run one.

## Answer the request

- With no question, show the guide below and one example of a complete workflow, in under about 180 words.
- With a goal, recommend one skill, say what it does in one sentence, and give a command that uses the user's real link or topic. Add a second skill only if it is needed next.
- For a walkthrough, teach one step at a time. Use what you already know before asking for a missing link or topic.
- Do not run downloads, model jobs, browser actions or exports just to demonstrate. If the user asks you to do the task, read the selected skill and carry it out.

## Quick guide

| Goal | Skill | Example argument |
| --- | --- | --- |
| Save a video or playlist, with notes | learn-video-transcribe | https://www.youtube.com/watch?v=VIDEO_ID |
| Save an article | learn-article | https://example.com/article |
| Open the library, or compare lessons across videos | learn-view | synthesize prompt engineering |
| Package videos for a tutor chat | study-send | prompt engineering |
| Apply a method to a specific situation | learn-apply | help me practise a three-sentence project update |
| Put the whole library page into a ChatGPT or Claude project, or a local agent session | learn-send | ChatGPT project |
| Choose between these skills | learn-ask | how do I study videos I saved? |

Typical flow: capture with `learn-video-transcribe`, browse or synthesize with `learn-view`, then practise with `learn-apply`. Use `study-send` to study in another chat.

## How to invoke them

- Claude Code: `/learn-ask`, `/learn-video-transcribe <URL>`.
- Codex: `$learn-ask`, `$learn-video-transcribe <URL>`. Plain language also works.
- Claude on the web or in regular chat: slash commands may not exist there, and the skills cannot see your local files. Run the workflows from a local Claude Code or Codex session.
- If a skill is missing from the picker, check that its folder is under `.claude/skills/` (or your global skills folder) and start a fresh session.

## Set expectations accurately

- Capture dates are not watch dates.
- `study-send` builds a context file. It does not send it anywhere on its own.
- `learn-apply` needs a concrete situation. It is not another summary.
- Saved notes and syntheses do not verify a speaker's claims.
- Automatic note writing calls the Claude CLI, so it uses your Claude plan.
- Using Chrome cookies for captions is the capture skill's call, and it asks first. Explaining a skill never needs cookie access.
