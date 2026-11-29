---
name: learn-apply
description: Turn a method from a book, video, podcast, or article into a real, tracked change to actual work instead of a passively-remembered idea. Use when the user says they want to "apply", "use", "practice", or "try out" something from a book/video/podcast/article, or asks "how do I use this [book/video/talk]".
---

# Apply Method

**Repo root:** the folder where you cloned this repo. Always `cd` there first; every `scripts/`, `sources/` and `INDEX.md` path below is relative to it.

Reading or watching something does not change what you do. Use the method on one real decision.
This skill runs a **situation → method → action → record** loop instead of producing a
summary. Do not compress the source into an abstract takeaway; pull the concrete mechanism
(the actual steps, checklist, or decision the source describes) and apply it as-is first.

## Shuhari discipline

First time applying a given source: run the method **exactly as described** (shu, obey), even
if the user already has a better instinct. Do not blend it with an existing approach yet.
Only after 2-3 recorded applications with real results does it become fair game to adapt it
(ha) or replace it with a personal variant (ri). If the user tries to skip straight to
"here's my version of this," push back once and ask them to run it straight first.

## Workflow

1. **Situation**: Ask what specific action, decision, or document this applies to *right now*.
   Reject "I'll use it generally", get one concrete instance from the user's actual work.

2. **Method**: Pull the source's actual mechanism (framework steps, checklist, specific
   questions it says to ask), not a paraphrase. If the raw material is available (a transcript
   in `sources/`, notes, a doc), read it directly rather than relying on memory of the topic.

3. **Action**: Apply the method to the situation from step 1 and produce something checkable:
   an edited document, an answered checklist, a decision written down, a message drafted. Point
   out where the method's steps weren't followed and why (per shuhari, that should be rare on
   first pass).

4. **Record**: Append an entry to `.claude/skills/learn-apply/applied/<source-slug>.md` (create the file the first time
   a given source is applied) with:
   - Date, source name/link
   - Situation (what it was applied to)
   - What was done (the concrete action)
   - Result / outcome (fill in later if not yet known, ask the user to report back)
   - Shu/ha/ri stage for this source

   If the source lives in `sources/`, also update its frontmatter `status:` field so it doesn't
   drift from the applied/ record: `to-apply` if you've written a plan but haven't executed
   anything yet, `applied` once a real action has actually been taken. Then run
   `python3 scripts/build_index.py` so `INDEX.md` reflects the new status.

## Record file format

```md
# Applied: <Source Title>
Source: <url or path>
Stage: shu

## YYYY-MM-DD
- Situation:
- Action:
- Result:
```
