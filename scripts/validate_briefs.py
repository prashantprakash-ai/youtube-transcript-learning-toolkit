#!/usr/bin/env python3
"""Check each note against its transcript with a stronger model (Opus by default).

Usage:
  validate_briefs.py [--workers N] [--only ID,ID] [--fix]

For every video, the model gets the transcript and the note and returns a JSON verdict:
errors (wrong statements), unsupported (not in the transcript), missed (important ideas left out),
status_issues (a claim label that looks wrong) and a pass/fix verdict. Results go to
metadata/validation/<slug>.json and a readable summary to metadata/validation-report.md.
--fix rewrites each failing note once with the reviewer's findings and checks it again.
Long transcripts are cut to the first 9,000 and last 4,000 words; the report marks those as partial.
Uses Opus (set VALIDATE_MODEL to change): one request per video, so run it deliberately.
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
import brief_video as bv  # noqa: E402

MODEL = os.environ.get("VALIDATE_MODEL", "opus")
OUT = os.path.join(ROOT, "metadata", "validation")

PROMPT = """You are a strict fact-checker. Below are a video transcript and a study note written about it. Check the note against the transcript only. {partial}

Return ONLY a JSON object, no other text, with these keys:
"score": integer 1 to 5 (5 = accurate, complete, nothing invented)
"format_ok": true if the note has Takeaway, Outcome, Summary, Discussed, Key points, Claims to check and Pitfalls sections and the Claims lines start with a [Status] tag
"errors": list of objects {{"section": ..., "problem": ..., "evidence": what the transcript actually says}} for statements that are wrong or distorted
"unsupported": list of statements in the note that the transcript does not support
"missed": list of important ideas, steps or examples in the transcript that the note leaves out
"status_issues": list of claims whose [Status] label looks wrong, with the better label
"verdict": "pass" only if errors and unsupported are empty and nothing important is missed; otherwise "fix"
Keep every list item to one sentence. Use empty lists when there is nothing to report.

NOTE:
{note}

TRANSCRIPT:
{transcript}
"""


def trim(text):
    w = text.split()
    if len(w) <= 13000:
        return text, False
    return " ".join(w[:9000]) + "\n[... middle of the transcript omitted ...]\n" + " ".join(w[-4000:]), True


def validate(vid, src, meta):
    path = src[vid]
    slug = os.path.basename(path)[:-3]
    note = open(os.path.join(ROOT, "briefs", slug + ".md")).read()
    tx, partial = trim(bv.clean_transcript(path))
    prompt = PROMPT.format(partial="The transcript is partial (start and end only); do not flag content from the omitted middle as unsupported." if partial else "",
                           note=note, transcript=tx)
    r = subprocess.run(["claude", "-p", "--model", MODEL], input=prompt, capture_output=True, text=True,
                       timeout=900, cwd=tempfile.mkdtemp())
    out = r.stdout.strip()
    try:
        data = json.loads(out[out.index("{"): out.rindex("}") + 1])
    except ValueError:
        data = {"score": 0, "verdict": "fix", "errors": [{"section": "-", "problem": "validator returned no JSON", "evidence": out[:200] or r.stderr[:200]}],
                "unsupported": [], "missed": [], "status_issues": [], "format_ok": False}
    data["partial"] = partial
    data["slug"] = slug
    data["title"] = meta.get(vid, {}).get("title", slug)
    os.makedirs(OUT, exist_ok=True)
    json.dump(data, open(os.path.join(OUT, slug + ".json"), "w"), indent=1, ensure_ascii=False)
    return data


def feedback_text(d):
    parts = []
    for e in d.get("errors", []):
        parts.append(f"- Wrong in {e.get('section')}: {e.get('problem')} (transcript: {e.get('evidence')})")
    parts += [f"- Not supported by the transcript: {u}" for u in d.get("unsupported", [])]
    parts += [f"- Missing: {m}" for m in d.get("missed", [])]
    parts += [f"- Label: {s}" for s in d.get("status_issues", [])]
    return "\n".join(parts)


def report(results):
    lines = ["# Opus validation of the notes", "", f"Model: {MODEL}. {len(results)} notes checked against their transcripts.", ""]
    ok = sum(1 for d in results if d["verdict"] == "pass")
    lines += [f"**{ok} pass, {len(results) - ok} need fixes.** Average score {sum(d.get('score', 0) for d in results) / max(1, len(results)):.1f} of 5.", ""]
    for d in sorted(results, key=lambda x: (x["verdict"] == "pass", x.get("score", 0))):
        lines.append(f"## {d['verdict'].upper()} · {d.get('score')}/5 · {d['title'][:70]}{' (partial transcript)' if d.get('partial') else ''}")
        for k, label in (("errors", "Errors"), ("unsupported", "Unsupported"), ("missed", "Missed"), ("status_issues", "Label issues")):
            items = d.get(k) or []
            if items:
                lines.append(f"- {label}:")
                for i in items:
                    lines.append(f"  - {i if isinstance(i, str) else json.dumps(i, ensure_ascii=False)}")
        lines.append("")
    open(os.path.join(ROOT, "metadata", "validation-report.md"), "w").write("\n".join(lines))


def main():
    args = sys.argv[1:]
    workers = int(args[args.index("--workers") + 1]) if "--workers" in args else 2
    src, meta = bv.load_sources(), bv.load_meta()
    ids = [v for v in src if os.path.exists(os.path.join(ROOT, "briefs", os.path.basename(src[v])[:-3] + ".md"))]
    if "--only" in args:
        keep = args[args.index("--only") + 1].split(",")
        ids = [v for v in ids if v in keep]
    results, n = [], [0]

    def job(v):
        d = validate(v, src, meta)
        if "--fix" in args and d["verdict"] != "pass":
            print(f"   fixing {d['slug'][:50]} (score {d.get('score')})", flush=True)
            print("   ", bv.brief_one(v, src, meta, True, feedback_text(d)), flush=True)
            d2 = validate(v, src, meta)
            d2["first_score"] = d.get("score")
            d = d2
        n[0] += 1
        print(f"[{n[0]}/{len(ids)}] {d['verdict']} {d.get('score')}/5 {d['slug'][:55]}", flush=True)
        return d

    with ThreadPoolExecutor(workers) as ex:
        results = list(ex.map(job, ids))
    report(results)
    print("report: metadata/validation-report.md")


if __name__ == "__main__":
    main()
