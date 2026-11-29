---
name: learn-article
description: Fetch an article or blog post's text directly from its URL and save it to sources/<slug>.md for use with learn-apply and the knowledge index. Use when the user says "capture this article <url>" or asks to save an article/blog post.
---

# Capture Article

**Repo root:** the folder where you cloned this repo. Always `cd` there first; every `scripts/`, `sources/` and `INDEX.md` path below is relative to it.

Turns a URL into a `sources/<slug>.md` file, the same landing zone `learn-video-transcribe` writes
to, read by `learn-apply` and the knowledge index (`INDEX.md`). No separate script: articles
don't have YouTube's bot-detection problem, so a plain `WebFetch` is enough.

## Workflow

1. `WebFetch` the given URL. Pull the article's title and the clean body text, the article's own
   prose, not surrounding nav/ads/footer chrome. `WebFetch` usually returns already-cleaned
   content; use judgment if it doesn't.
2. Slugify the title the same way `fetch_transcript.py`'s `slugify()` does: lowercase, runs of
   non-alphanumeric characters collapsed to single hyphens, leading/trailing hyphens stripped
   (empty result → `untitled`). Check `sources/<slug>.md` for a collision first, if it already
   exists, use `<slug>-2.md` (then `-3`, etc.) instead of overwriting it.
3. Write `sources/<slug>.md` with frontmatter:
   ```
   ---
   url: <the given URL>
   title: <the article's real title>
   type: article
   topics: [tag1, tag2]
   status: reference
   saved: <today's actual date, not guessed>
   ---
   ```
   Suggest 1-3 topics from the article's actual content; leave `topics: []` only if genuinely
   unclear. `status` starts as `reference`, `learn-apply` updates it later if the article gets
   turned into a real applied change.
4. Body: preserve the article's own wording and structure as closely as possible, do not
   condense it into your own summary. Unlike video captions (which `learn-video-transcribe` copies
   byte-for-byte from YouTube), `WebFetch` itself does some model-side cleanup of the page, so
   this won't be pixel-perfect verbatim, but the goal is still the article's actual words, not
   your paraphrase of them. If `WebFetch`'s output already reads like a summary rather than the
   source prose, say so to the user rather than passing it off as the full article.
5. Run `python3 scripts/build_index.py` from the repo root so `INDEX.md` includes the new article.
6. Report the saved path and the article's real title back to the user.
