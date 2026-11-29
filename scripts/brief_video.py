#!/usr/bin/env python3
"""Write briefs/<slug>.md for a captured video with the Claude CLI (claude -p, Sonnet).

Usage:
  brief_video.py <video-id> [--force]    brief one video
  brief_video.py --missing               brief every captured video that has no brief yet
  brief_video.py --all [--workers N]     rewrite every brief (old ones are kept in briefs/_v1/)
  brief_video.py <id> --feedback "text"  rewrite one brief, telling the model what a reviewer found wrong

Run automatically by capture_batch.sh right after a transcript is saved, and by the
learn-video-transcribe skill after a single capture. The note (takeaway, discussed, key points,
actions) is what the learning library shows for each video. The same call also picks
topic tags (written into the source file if it has none) and a theme (metadata/themes.json).
Uses your Claude plan: about one request per video, run in an empty temp folder so no
project instructions are loaded.
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODEL = os.environ.get("BRIEF_MODEL", "sonnet")

PROMPT = """You are writing a study note for a personal learning library. The reader wants to learn and apply what they watch. They want to know what the video is about, what it teaches, which outcome it serves, what to doubt, and what to do with it. They will study the material further in a chat tutor, so the note must carry the video's content, not just a verdict.

Read the transcript below and write ONLY the note, in exactly this markdown shape, with no preamble and no code fences. Omit a section only where it says so.

# Takeaway
One sentence: the single most useful thing to remember.

## Outcome
One or two sentences: the concrete outcome this video helps the reader reach, and who it is for. Say plainly if it serves none of the reader's goals.

## Summary
Three to five sentences: what the video is, what it argues, and how it is structured.

## Discussed
- 2 to 5 bullets naming the subjects covered

## Key concepts and terms
- Term or concept: a plain definition in the speaker's sense (3 to 8 bullets). Omit this section if there are no named concepts.

## Frameworks and models
Follow the speaker's own structure (numbered steps, shifts, pillars, signs, sections). For each, a bold name on its own line, then 1 to 4 bullets with the specifics: what to do, say or avoid. Omit this section only if the video has no structure at all.

## Examples and stories
- 1 to 4 bullets: the concrete examples, scripts, cases or anecdotes the speaker uses, paraphrased, and what each illustrates. Omit if none.

## Key takeaways
- 3 to 5 concise lessons worth remembering from this video, grounded in the transcript. Distinguish advice from established facts and retain important caveats. Keep these separate from the detailed key points and action checklist.

## Key points
- 4 to 8 bullets: the most important facts, numbers, decisions and arguments, in your own words

## Claims to check
- [Status] The claim, then how it is supported. Status is exactly one of Solid, Plausible, Unverified, Contested, Anecdote, Promotional. Cover every statistic, research reference, famous example and sales pitch. Write "- [Solid] No notable claims" only if there are none.

## Pitfalls and counterpoints
- 2 to 4 bullets: where the advice could backfire, what the video leaves out (other situations, evidence, limits), and fair objections

## What to apply
- 2 to 4 bullets: how the reader could use the ideas in their own work, in plain terms

## Actions
- [ ] 1 to 3 concrete things the viewer could try, each tied to a real occasion. Omit this section if there is nothing to apply.

Topics: 2 to 4 short lowercase hyphenated tags. Reuse these where they fit: {tags}
Theme: exactly one of [{themes}] or, if none fits, a new short Title Case name

Rules: Paraphrase in your own words; never copy sentences from the transcript. Be specific and honest. Do not add facts that are not in the transcript, except to say that a claim is widely disputed. If the content is thin, off-topic or promotional, say so in the Takeaway and Outcome.

Video: {title}
Channel: {channel}
Length: {duration}

Transcript:
{transcript}
"""


def load_sources():
    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "sources", "*.md"))):
        s = open(f).read()
        m = re.search(r"^url:.*?(?:v=|youtu\.be/|shorts/)([\w-]{11})", s, re.M)
        if m:
            out.setdefault(m.group(1), f)
    return out


def load_meta():
    meta = {}
    p = os.path.join(ROOT, "metadata", "library.jsonl")
    if os.path.exists(p):
        for line in open(p):
            try:
                d = json.loads(line)
                meta[d["id"]] = d
            except (ValueError, KeyError):
                pass
    return meta


def clean_transcript(path):
    body = open(path).read().split("---", 2)[2]
    lines = [re.sub(r"^\[[\d:]+\]\s*", "", l) for l in body.splitlines() if l.strip() and not l.startswith("![")]
    return re.sub(r" +", " ", " ".join(lines))


def known_tags():
    tags = set()
    for f in glob.glob(os.path.join(ROOT, "sources", "*.md")):
        m = re.search(r"^topics:\s*\[(.*)\]", open(f).read(), re.M)
        if m:
            tags.update(t.strip() for t in m.group(1).split(",") if t.strip())
    return ", ".join(sorted(tags)) or "none yet"


def themes_path():
    return os.path.join(ROOT, "metadata", "themes.json")


def brief_one(vid, src, meta, force=False, feedback=""):
    path = src[vid]
    slug = os.path.basename(path)[:-3]
    out = os.path.join(ROOT, "briefs", slug + ".md")
    if os.path.exists(out) and not force:
        return "exists"
    themes = json.load(open(themes_path())) if os.path.exists(themes_path()) else {}
    d = meta.get(vid, {})
    title = d.get("title") or re.search(r"^title:\s*(.*)", open(path).read(), re.M).group(1)
    prompt = PROMPT.format(tags=known_tags(), themes=", ".join(sorted(set(themes.values()))) or "none yet",
                           title=title, channel=d.get("channel", "unknown"), duration=d.get("duration", "unknown"),
                           transcript=clean_transcript(path))
    if feedback:
        prompt = prompt.replace("Video: ", "A reviewer found these problems in an earlier draft. Fix them and do not repeat them:\n" + feedback + "\n\nVideo: ", 1)
    wd = tempfile.mkdtemp()
    codex = os.environ.get("BRIEF_ENGINE") == "codex"   # BRIEF_ENGINE=codex -> use Codex quota, not Claude's
    outf = os.path.join(wd, "last.txt")
    cmd = (["codex", "exec", "--skip-git-repo-check", "-s", "read-only", "-o", outf, "-"] if codex
           else ["claude", "-p", "--model", MODEL])
    try:
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=900, cwd=wd)
    except subprocess.TimeoutExpired:
        return "FAIL timeout"
    text = (open(outf).read() if codex and os.path.exists(outf) else r.stdout).strip()
    text = re.sub(r"^```(?:markdown)?\s*|\s*```$", "", text).strip()
    if r.returncode != 0 or "# Takeaway" not in text or "## Key points" not in text or "## Summary" not in text:
        return "FAIL " + (r.stderr.strip().splitlines() or [text[:120] or "empty output"])[-1][:140]
    text = text[text.index("# Takeaway"):]
    tag_m = re.search(r"^Topics:\s*(.+)$", text, re.M)
    theme_m = re.search(r"^Theme:\s*(.+)$", text, re.M)
    body = re.sub(r"^(Topics|Theme):.*$", "", text, flags=re.M).strip() + "\n"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w").write(body)
    note = []
    if tag_m:
        tags = [t.strip().lower().replace(" ", "-") for t in tag_m.group(1).split(",") if t.strip()][:4]
        s = open(path).read()
        if re.search(r"^topics:\s*\[\s*\]", s, re.M) and tags:
            open(path, "w").write(re.sub(r"^topics:\s*\[\s*\]", "topics: [" + ", ".join(tags) + "]", s, count=1, flags=re.M))
            note.append("tags " + ",".join(tags))
    if theme_m and vid not in themes:
        themes[vid] = theme_m.group(1).strip().strip("[]")
        json.dump(themes, open(themes_path(), "w"), indent=1)
        note.append("theme " + themes[vid])
    return "ok " + "; ".join(note)


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    src, meta = load_sources(), load_meta()
    force = "--force" in args
    workers = int(args[args.index("--workers") + 1]) if "--workers" in args else 1
    if "--missing" in args or "--all" in args:
        allmode = "--all" in args
        todo = [v for v, p in src.items() if allmode or not os.path.exists(os.path.join(ROOT, "briefs", os.path.basename(p)[:-3] + ".md"))]
        print(f"{len(todo)} videos to brief ({workers} at a time)", flush=True)
        from concurrent.futures import ThreadPoolExecutor
        def job(iv):
            n, v = iv
            res = brief_one(v, src, meta, force=allmode)
            print(f"[{n}/{len(todo)}] {os.path.basename(src[v])[:60]} -> {res}", flush=True)
        with ThreadPoolExecutor(workers) as ex:
            list(ex.map(job, enumerate(todo, 1)))
        return
    if "--feedback" in args:
        fb = args[args.index("--feedback") + 1]
        vid = args[0]
        print(os.path.basename(src[vid])[:60], "->", brief_one(vid, src, meta, True, fb))
        return
    vid = args[0]
    if vid not in src:
        sys.exit(f"{vid} is not captured")
    print(f"{os.path.basename(src[vid])[:60]} -> {brief_one(vid, src, meta, force)}")


if __name__ == "__main__":
    main()
