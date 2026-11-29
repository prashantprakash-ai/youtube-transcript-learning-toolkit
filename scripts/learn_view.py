#!/usr/bin/env python3
"""Build exports/library-index.json and exports/learning-library.html: one self-contained page to regroup everything you captured.

Usage: learn_view.py [--fetch-missing]

Reads sources/*.md (video files), metadata/library.jsonl and briefs/<slug>.md. No AI and no
network unless --fetch-missing, which fills in channel and length for videos that lack them.
Grouping, filtering and search happen inside the page, so one build answers every question:
by day, week, month, year, channel, topic or status.

A brief is a small markdown file written once per video (see the learn-view skill):
  # Takeaway
  one sentence
  ## Discussed / ## Key points / ## Actions   (bullets; actions may use - [ ] / - [x])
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


def frontmatter(text):
    if not text.startswith("---"):
        return {}, text
    _, fm, body = text.split("---", 2)
    out = {}
    for line in fm.strip().splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip()
    return out, body


# heading keyword -> key; order matters (first match wins)
BRIEF_KEYS = [("key takeaways", "takeaways"), ("takeaway", "takeaway"), ("outcome", "outcome"), ("summary", "summary"),
              ("discuss", "discussed"), ("taught", "discussed"),
              ("concept", "concepts"), ("framework", "frameworks"), ("example", "examples"),
              ("key", "points"), ("claim", "claims"), ("pitfall", "pitfalls"), ("counter", "pitfalls"),
              ("not covered", "pitfalls"), ("learn", "learn"), ("apply", "apply"), ("practi", "practise"),
              ("self", "selfcheck"), ("quote", "quote"), ("connect", "connections"), ("action", "actions")]


def parse_brief(path):
    if not os.path.exists(path):
        return None
    sec = {k: [] for _, k in BRIEF_KEYS}
    sec["takeaway"], sec["quote"], sec["outcome"], sec["summary"], cur = "", "", "", "", None
    for raw in open(path).read().splitlines():
        line = raw.strip()
        m = re.match(r"#{1,3}\s*(.*)", line)
        if m:
            h = m.group(1).lower()
            cur = next((k for kw, k in BRIEF_KEYS if kw in h), None)
            continue
        if not line or cur is None:
            continue
        if cur in ("takeaway", "quote", "outcome", "summary"):
            sec[cur] = (sec[cur] + " " + line).strip()
        elif line.startswith("**") and line.endswith("**") and cur in ("frameworks", "concepts", "examples"):
            sec[cur].append("§" + line.strip("*").strip())
        elif line.startswith(("-", "*")):
            item = line[1:].strip()
            if cur in ("actions", "practise", "apply"):
                done = item.lower().startswith("[x]")
                item = re.sub(r"^\[[ xX]\]\s*", "", item)
                sec[cur].append({"t": item, "done": done})
            else:
                sec[cur].append(item)
    return sec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch-missing", action="store_true")
    a = ap.parse_args()
    os.makedirs(os.path.join(ROOT, "exports"), exist_ok=True)

    items = []
    for f in sorted(glob.glob(os.path.join(ROOT, "sources", "*.md"))):
        fm, body = frontmatter(open(f).read())
        m = re.search(r"(?:v=|youtu\.be/|shorts/)([\w-]{11})", fm.get("url", ""))
        if not m:
            continue
        slug = os.path.basename(f)[:-3]
        words = len(re.sub(r"^\[[\d:]+\]|!\[.*?\]\(.*?\)", "", body, flags=re.M).split())
        tp = re.match(r"\[(.*)\]", fm.get("topics", "[]"))
        topics = [x.strip() for x in tp.group(1).split(",") if x.strip()] if tp else []
        items.append({"id": m.group(1), "slug": slug, "title": fm.get("title", slug), "url": fm.get("url"),
                      "topics": topics, "status": fm.get("status", "reference"), "captured": fm.get("saved", ""),
                      "words": words})

    meta = {}
    if os.path.exists(META):
        for line in open(META):
            try:
                d = json.loads(line)
                meta[d["id"]] = d
            except (ValueError, KeyError):
                pass
    if a.fetch_missing:
        need = [i["id"] for i in items if i["id"] not in meta]
        if need:
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "fetch_metadata.py"), META] + need)
            for line in open(META):
                try:
                    d = json.loads(line)
                    meta[d["id"]] = d
                except (ValueError, KeyError):
                    pass

    for i in items:
        d = meta.get(i["id"], {})
        ud = d.get("upload_date") or ""
        i["channel"] = d.get("channel") or "Unknown channel"
        i["duration"] = d.get("duration") or ""
        i["uploaded"] = f"{ud[:4]}-{ud[4:6]}-{ud[6:]}" if len(ud) == 8 else ""
        i["brief"] = parse_brief(os.path.join(ROOT, "briefs", i["slug"] + ".md"))

    themes = {}
    tp = os.path.join(ROOT, "metadata", "themes.json")
    if os.path.exists(tp):
        themes = json.load(open(tp))
    for i in items:
        d = meta.get(i["id"], {})
        i["theme"] = themes.get(i["id"], "Unsorted")
        i["views"] = d.get("views")
        i["desc"] = " ".join((d.get("description") or "").split())[:300]
        i["transcript"] = "sources/" + i["slug"] + ".md"
    idx = os.path.join(ROOT, "exports", "library-index.json")
    json.dump(items, open(idx, "w"), ensure_ascii=False, indent=1)
    unsorted = sum(1 for i in items if i["theme"] == "Unsorted")

    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "build_library.py")], check=True)

    briefed = sum(1 for i in items if i["brief"])
    nometa = sum(1 for i in items if i["channel"] == "Unknown channel")
    print(f"{len(items)} videos indexed ({unsorted} unsorted), {briefed} briefed, {nometa} without channel info"
          + (" (run with --fetch-missing)" if nometa else ""))


if __name__ == "__main__":
    main()
