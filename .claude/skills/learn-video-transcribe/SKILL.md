---
name: learn-video-transcribe
description: Fetch a YouTube video's transcript directly from YouTube (no browser) and save it to sources/<slug>.md for use with learn-apply and the knowledge index. Use when the user says "capture this video/transcript <url>", asks to save a YouTube transcript, or gives a playlist, a list of links, or "the videos I watched today" to capture (batch mode, rate-limit handling and metadata are covered inside).
---

# Capture Transcript

**Repo root:** the folder where you cloned this repo. Always `cd` there first; every `scripts/` and `sources/` path below is relative to it.

Turns a YouTube URL into a `sources/<slug>.md` file, the same format `learn-apply` and the
knowledge index (`INDEX.md`) read (frontmatter with `url`/`title`/`type`/`topics`/`status`/`saved`,
then verbatim `[HH:MM:SS] text` caption lines).

Pulls captions directly from YouTube via `yt-dlp` (requires `brew install yt-dlp` once). No
browser, no clicking through anything, this deliberately avoids scraping third-party sites
like youtubetotranscript.com that sit behind bot-detection.

Screenshots are captured automatically too (default behavior, no need to ask each time): a frame
every 2 minutes, inserted into the transcript at the matching `[HH:MM:SS]` line, so on-screen
content (diagrams, code, slides) isn't lost to text-only captions.

## Workflow

1. Run `python3 scripts/fetch_transcript.py <url-or-video-id>` from the repo root.
2. It prints the path of the file it wrote, e.g. `sources/some-slug.md`, or exits non-zero with a
   specific error. Handle the error by kind, and never retry blindly:
   - `no captions available at all`, private, removed, live: **permanent**. Report it and skip;
     no retry or cookie will fix it.
   - `HTTP 429`: **temporary throttle** on YouTube's caption endpoint (it tends to start after
     about 7 quick fetches from one IP). See "Rate limits" below.
   The file it writes already has full frontmatter
   (`url`, `title`, `type: video`, `topics: []`, `status: reference`, `saved`).
3. Do **not** rewrite, paraphrase, or "clean up" the transcript text, the file is a verbatim
   caption dump by design, matching the existing files in `sources/`.
4. Run `python3 scripts/capture_screenshots.py <the path from step 1>`, grabs a frame every 2
   minutes (requires `brew install ffmpeg` once) and inserts `![screenshot HH:MM:SS](...)` lines
   into the transcript at the nearest timestamp. Idempotent, safe to rerun, it skips
   timestamps that already have an image. If it errors (no ffmpeg, video unavailable, rate
   limited), report the error as-is; the transcript file from step 1 is still complete and usable
   without screenshots.
5. Report the saved path and the video's real title back to the user. Since the title comes
   straight from YouTube (not hand-curated), offer to make it more descriptive if they want
   something closer to the style of existing entries. Do this by editing the frontmatter
   `title:` field only, **do not rename the file itself**: its slug is what
   `capture_screenshots.py` uses to locate `screenshots/<slug>/`, so renaming the file orphans
   the existing screenshots (broken image links) and causes a rerun to re-download and
   re-insert them under the new slug instead of reusing what's already there.
6. **Write the note, automatically, as part of every capture.** Run
   `python3 scripts/brief_video.py <video-id>`. It asks Claude (Sonnet, one request) to read the
   transcript and writes `briefs/<slug>.md` (takeaway, what is discussed, key points with weak
   claims flagged, 1 to 3 actions), fills in `topics:` in the source file if empty, and assigns a
   theme in `metadata/themes.json`. No separate request from the user is needed, and a video
   without a note is an unfinished capture. If you have already read the whole transcript in this
   session, you may write the same brief yourself in the same format instead (cheaper for the
   plan). Then run `python3 scripts/build_index.py` and `python3 scripts/learn_view.py` so
   `INDEX.md`, `exports/library-index.json` and `exports/learning-library.html` include the video.
   Report the takeaway and topics in two lines. Reuse existing topic and theme names before
   inventing new ones; the script already passes them in.

## More than one video (playlist, history, a list of links)

Never loop `fetch_transcript.py` by hand. Run the batch script **in the background** so the
session isn't blocked, and read its log for progress:

```
scripts/capture_batch.sh '<id | url | playlist-url>' [...]     # quote URLs: zsh treats ? as a glob
```

It expands playlists, skips videos already in `sources/` (dedupes by video ID, never by title:
two different videos can share a title and get a `-2` slug), writes valid metadata to
`metadata/library.jsonl`, pulls transcripts one at a time with a 45 s gap, adds screenshots,
writes each video's note (`brief_video.py`) right after its transcript and screenshots, rebuilds `INDEX.md` and the library page, and logs to `metadata/batch-<date>-<time>.log`. It waits 5 min and retries
on a 429; on any permanent error it records `permanent-fail` and moves on.

When the user asks to be kept posted, report from the log on your own every few minutes: saved
count, what failed and why, what is left. To wait on the log, use a background `until grep -q
"<specific pattern>" log; do sleep 5; done`. Anchor the pattern to the line you want (for
example `transcript ok <id>`): a loose pattern like the bare video ID matches the earlier
metadata line and fires too soon. Never chain foreground `sleep` calls.

After the batch: check the log for `FAIL` lines from the note step (re-run `python3 scripts/brief_video.py --missing`), then report saved, failed (with reason) and anything still rate-limited.

## Rate limits (HTTP 429)

Cause: YouTube throttles the caption-download request per IP, not the video lookup. Listing
subtitles and metadata still work while captions return 429.

What did **not** help in testing: waiting 5 to 45 minutes, and installing `curl_cffi` for Chrome
impersonation (harmless; a Homebrew `yt-dlp` upgrade removes it).

What fixed it: `YTDLP_COOKIES_BROWSER=chrome` before the command (both scripts honor it). yt-dlp
then sends the user's signed-in Chrome cookies, and the very first retry succeeded. It reads the
browser's YouTube cookies, so **ask the user once per session before using it**; never
print or copy cookie values. Offer it as soon as the first 429 appears instead of burning time on
retries. Other fixes are a different network (hotspot or VPN) or pausing for an hour or more.

## Getting video IDs from the user's YouTube history

Use Claude in Chrome (the user's signed-in session) on `https://www.youtube.com/feed/history`.
Each day is an `ytd-item-section-renderer` whose `#title` reads "Today", "Yesterday" and so on.
Videos are `yt-lockup-view-model` elements (not `ytd-video-renderer`); read the title from `h3`
and the ID from the `/watch?v=` or `/shorts/` link. **Return IDs and titles only**: tool output
containing URLs with query strings is blocked. The page lazy-loads, so scroll if a day looks
short, and keep each output short (long ones get truncated). Rebuild full URLs as
`https://www.youtube.com/watch?v=<id>`. Close the tab when done.

## Metadata

`python3 scripts/fetch_metadata.py metadata/library.jsonl <id...>` appends one valid JSON line per
video (id, url, title, channel, duration, upload_date, views, first 600 chars of description) and
skips IDs already recorded. Don't build the JSON inside a `yt-dlp --print` template: truncating
the description there cuts off the closing quote and corrupts the line.

## Key takeaways (required)

Every video brief includes `## Key takeaways` with 3–5 concise, source-grounded lessons, separate from detailed key points and actions. Preserve caveats; label advice and uncertain claims accurately. The HTML library displays Key takeaways first in each video’s Notes tab and in every group. For group synthesis, save a `takeaways` array in `synthesis/summaries.json`, attributing lessons to the relevant videos. Existing briefs may use their first key points as a fallback until revised; do not invent missing lessons. After changes, rebuild with `python3 scripts/learn_view.py` and verify the generated HTML.

After updating briefs, refresh affected theme and library-wide synthesis through `learn-view`. Key takeaways and across-video comparisons must be short, attributed bullet lists, including agreements, tradeoffs and gaps.
