#!/usr/bin/env python3
"""Build exports/learning-library.html: your whole library as one offline page.

Reads exports/library-index.json (made by learn_view.py), the transcripts in sources/, and
synthesis/summaries.json (group summaries written by "synthesize ..."). Everything is embedded,
so the file opens by double-click, works offline, and copies transcripts and details with one tap.
"""
import datetime
import json
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def fmt(sec):
    return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}" if sec >= 3600 else f"{sec // 60}:{sec % 60:02d}"


def transcript(path):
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
            buf.append(f"[{fmt(t)}]")
            last = t
        buf.append(m.group(4).strip())
    if buf:
        paras.append(" ".join(buf))
    return "\n\n".join(paras)


def esc(obj):
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def main():
    idx = json.load(open(os.path.join(ROOT, "exports", "library-index.json")))
    tx, vids = {}, []
    for v in idx:
        t = transcript(os.path.join(ROOT, v["transcript"]))
        tx[v["id"]] = t
        b = v.get("brief")
        vids.append({"id": v["id"], "title": v["title"], "channel": v["channel"], "duration": v["duration"],
                     "captured": v["captured"], "url": v["url"], "theme": v.get("theme", "Unsorted"),
                     "topics": v["topics"], "words": len(t.split()), "views": v.get("views"),
                     "uploaded": v.get("uploaded", ""), "desc": v.get("desc", ""),
                     "brief": b or None})
    sp = os.path.join(ROOT, "synthesis", "summaries.json")
    summ = json.load(open(sp)) if os.path.exists(sp) else {}
    html = open(os.path.join(ROOT, "scripts", "library_template.html")).read()
    html = (html.replace("/*JSON*/", esc(vids)).replace("/*TX*/", esc(tx)).replace("/*SUMMARIES*/", esc(summ))
            .replace("__BUILT__", datetime.date.today().isoformat() + " from " + str(len(vids)) + " videos"))
    out = os.path.join(ROOT, "exports", "learning-library.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w").write(html)
    print(out)
    print(f"{len(vids)} videos, {sum(1 for v in vids if v['brief'])} with notes, {len(html) // 1024} KB")


if __name__ == "__main__":
    main()
