#!/usr/bin/env python3
"""Build one study-context file (metadata, links, full transcripts) to attach in ChatGPT or Claude.

Usage (selectors combine: ids/urls/all choose the starting set, the rest narrow it):
  build_study_context.py [--ids ID1,ID2] [--urls "URL URL"] [--all]
                         [--topic TAG] [--channel NAME] [--query WORDS] [--since YYYY-MM-DD]
                         [--title "Name"] [--out path] [--timestamps]
With no ids/urls/all, the starting set is every captured video.

Selection: --ids/--urls keep the order given; --topic matches the `topics:` frontmatter of
sources/*.md; --channel and --query are case-insensitive substrings of the channel and title;
--since keeps videos captured on or after that date. Missing metadata is fetched
with scripts/fetch_metadata.py. Screenshot lines are dropped. A [m:ss] marker is kept
about every minute so the tutor can cite moments. Prints path, size and word count.
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
META = os.path.join(ROOT, "metadata", "library.jsonl")


def load_sources():
    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "sources", "*.md"))):
        s = open(f).read()
        m = re.search(r"^url:.*?(?:v=|youtu\.be/|shorts/)([\w-]{11})", s, re.M)
        if not m:
            continue
        fm = s.split("---", 2)[1] if s.startswith("---") else ""
        t = re.search(r"^topics:\s*\[(.*)\]", fm, re.M)
        topics = [x.strip() for x in t.group(1).split(",")] if t and t.group(1).strip() else []
        sv = re.search(r"^saved:\s*(\S+)", fm, re.M)
        out.setdefault(m.group(1), {"path": f, "topics": topics, "saved": sv.group(1) if sv else ""})
    return out


def load_meta():
    meta = {}
    if os.path.exists(META):
        for line in open(META):
            try:
                d = json.loads(line)
                meta[d["id"]] = d
            except (ValueError, KeyError):
                pass
    return meta


def fmt(sec):
    return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}" if sec >= 3600 else f"{sec // 60}:{sec % 60:02d}"


def transcript(path, keep_ts):
    body = open(path).read().split("---", 2)[2]
    paras, buf, last = [], [], -999
    for line in body.split("\n"):
        m = re.match(r"\[(\d\d):(\d\d):(\d\d)\] (.*)", line)
        if not m:
            continue
        t = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
        if t - last >= 60:
            if buf:
                paras.append(" ".join(buf))
                buf = []
            buf.append(f"[{fmt(t)}]" if keep_ts else "")
            last = t
        buf.append(m.group(4).strip())
    if buf:
        paras.append(" ".join(buf))
    return "\n\n".join(p.strip() for p in paras)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids")
    ap.add_argument("--urls")
    ap.add_argument("--topic")
    ap.add_argument("--channel")
    ap.add_argument("--query")
    ap.add_argument("--since")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--title", default="Study context")
    ap.add_argument("--out")
    ap.add_argument("--timestamps", action="store_true", help="keep a [m:ss] marker about every minute")
    a = ap.parse_args()

    src = load_sources()
    meta = load_meta()

    def vid_of(x):
        m = re.search(r"(?:v=|youtu\.be/|shorts/)([\w-]{11})", x)
        return m.group(1) if m else x.strip()

    base = None
    if a.ids:
        base = [i.strip() for i in a.ids.split(",") if i.strip()]
    if a.urls:
        base = (base or []) + [vid_of(u) for u in re.split(r"[,\s]+", a.urls) if u]
    explicit = base is not None
    ids = list(dict.fromkeys(base)) if explicit else list(src)
    missing = [i for i in ids if i not in src] if explicit else []
    ids = [i for i in ids if i in src]

    if a.topic:
        ids = [i for i in ids if a.topic in src[i]["topics"]]
    if a.since:
        ids = [i for i in ids if src[i]["saved"] >= a.since]
    if a.channel or a.query:
        need = [i for i in ids if i not in meta]
        if need:
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "fetch_metadata.py"), META] + need)
            meta = load_meta()
        if a.channel:
            ids = [i for i in ids if a.channel.lower() in meta.get(i, {}).get("channel", "").lower()]
        if a.query:
            ids = [i for i in ids if a.query.lower() in meta.get(i, {}).get("title", "").lower()]
    if not ids:
        sys.exit(f"no captured transcripts match. Not captured: {missing}" if missing else "no captured transcripts match those filters")

    need = [i for i in ids if i not in meta]
    if need:
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "fetch_metadata.py"), META] + need)
        meta = load_meta()

    parts, toc, tw = [], [], 0
    for n, vid in enumerate(ids, 1):
        d = meta.get(vid, {"title": vid, "channel": "unknown", "duration": "unknown"})
        tx = transcript(src[vid]["path"], a.timestamps)
        tw += len(tx.split())
        ud = d.get("upload_date") or ""
        ud = f"{ud[:4]}-{ud[4:6]}-{ud[6:]}" if len(ud) == 8 else "unknown"
        desc = " ".join((d.get("description") or "").split())[:400]
        toc.append(f"{n}. {d['title']} ({d['channel']}, {d['duration']})")
        parts.append(
            f"## Video {n}: {d['title']}\n\n- Channel: {d['channel']}\n- Length: {d['duration']}\n"
            f"- Uploaded: {ud}\n- Views: {d.get('views')}\n- Link: https://www.youtube.com/watch?v={vid}\n"
            f"- Video ID: {vid}\n- Topics: {', '.join(src[vid]['topics']) or 'untagged'}\n"
            f"- Description (first part): {desc}\n\n### Transcript (YouTube captions, joined into paragraphs"
            f"{'; a [m:ss] marker appears about every minute' if a.timestamps else ''})\n\n{tx}\n"
        )

    cite = "Cite the video number and the [m:ss] marker when you refer to something." if a.timestamps else "Cite the video number when you refer to something."
    head = f"""# {a.title} ({len(ids)} videos)

## How to use this file

This file holds the metadata, links and full transcripts of {len(ids)} videos. I want to learn this material and apply it to my real work.

Please act as my tutor:
- Teach from the transcripts. When you go beyond them, say so.
- Start by asking what I already believe, then take one idea at a time and check my understanding with short questions. Wait for my answer.
- Push me to connect each idea to a real situation from my work and to draft the actual words I would say.
- Connect the videos: where they agree, differ or repeat each other.
- Flag statistics or claims the speakers state without sources, and tell me how to check them.
- {cite}

If you are in a study or learning mode, use it. Begin with: "Which of these videos or themes should we start with, and what is the a real situation I'm facing?"

## Videos in this file

{chr(10).join(toc)}

---

"""
    txt = head + "\n---\n\n".join(parts)
    slug = re.sub(r"[^a-z0-9]+", "-", a.title.lower()).strip("-") or "study-context"
    out = a.out or os.path.join(ROOT, "exports", "study-context", slug + ".md")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w").write(txt)
    print(f"{out}\n{len(txt.encode()) // 1024} KB, {len(txt.split())} words (transcripts {tw}), {len(ids)} videos")
    if missing:
        print(f"not captured yet (skipped): {', '.join(missing)}")


if __name__ == "__main__":
    main()
