#!/usr/bin/env python3
"""Send the whole learning library (exports/learning-library.html) to a local Codex or Claude Code session.

Usage:
  send_library.py codex|claude [--rebuild] [--dry-run] [--model NAME]

The agent is told where the file is on this Mac and how its data is laid out, and is asked to
read it with a short python script (not to load 900 KB into its context). It must answer with
the file size, video count, how many videos have full notes, and the theme names; this script
checks those numbers against the real file, so "sent" means "the agent read it and got it right".
The session is saved: the script prints the command to resume it interactively.

  codex  -> codex exec (read-only sandbox, working directory = the repo)
  claude -> claude -p (Sonnet, tools limited to Read, python3, wc and grep; it can run Python, and the library holds untrusted transcript text)

--rebuild runs scripts/learn_view.py first (mechanical, no model call).
No browser, no upload, no file leaves this Mac except what the agent's own commands output.
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LIB = os.path.join(ROOT, "exports", "learning-library.html")

PROMPT = """Learning library hand-off. The whole library is one file on this Mac: {path} ({size} bytes, built {built}). It holds {n} videos.

Do NOT print or load the whole file into your context. Query it with a short python3 script. Its data is embedded as JSON in three script tags:
- id="d": a list with one object per video: id, title, channel, duration, captured, url, theme, topics, words, uploaded, views, desc, brief. brief has takeaway, outcome, summary, discussed, concepts, frameworks, examples, points, claims, pitfalls, apply, actions.
- id="tx": an object mapping each video id to its full transcript text.
- id="sm": written summaries for groups.
Use only this file.

Reply in under 80 words with: the file size in bytes, the number of videos, how many have a brief with a non-empty outcome, and each theme name with its video count. Then say you are ready and will wait for my next question. Do nothing else.
"""


def truth():
    s = open(LIB).read()
    m = re.search(r'<script type="application/json" id="d">(.*?)</script>', s, re.S)
    data = json.loads(m.group(1).replace("<\\/", "</"))
    themes = {}
    for v in data:
        themes[v["theme"]] = themes.get(v["theme"], 0) + 1
    return {"size": os.path.getsize(LIB), "n": len(data), "with_outcome": sum(1 for v in data if v.get("brief") and v["brief"].get("outcome")),
            "themes": themes,
            "built": datetime.datetime.fromtimestamp(os.path.getmtime(LIB)).strftime("%Y-%m-%d %H:%M")}


def check(reply, t):
    nums = {int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", reply)}
    problems = []
    for label, val in (("byte size", t["size"]), ("video count", t["n"]), ("videos with an outcome", t["with_outcome"])):
        if val not in nums:
            problems.append(f"{label} {val} not in the reply")
    low = reply.lower()
    for name in t["themes"]:
        if name.lower() not in low:
            problems.append(f"theme '{name}' not in the reply")
    return problems


def send_codex(prompt, dry):
    out = tempfile.mktemp(suffix=".txt")
    cmd = ["codex", "exec", "-C", ROOT, "--sandbox", "read-only", "--skip-git-repo-check", "--json", "-o", out, prompt]
    if dry:
        return cmd, None, None
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL)
    sid, reply = None, ""
    for line in r.stdout.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "thread.started":
            sid = e.get("thread_id")
        if e.get("type") == "item.completed" and e.get("item", {}).get("type") == "agent_message":
            reply = e["item"].get("text", reply)
    if os.path.exists(out) and not reply:
        reply = open(out).read()
    if r.returncode != 0 and not reply:
        reply = "[codex failed] " + (r.stderr.strip().splitlines() or ["no output"])[-1]
    return cmd, sid, reply


def send_claude(prompt, dry, model):
    cmd = ["claude", "-p", "--model", model, "--output-format", "json", "--name", "Learning library",
           "--allowedTools", "Read,Bash(python3:*),Bash(wc:*),Bash(grep:*)"]
    if dry:
        return cmd + ["<prompt on stdin>"], None, None
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=900, cwd=ROOT)
    try:
        j = json.loads(r.stdout)
        return cmd, j.get("session_id"), j.get("result", "")
    except ValueError:
        return cmd, None, "[claude failed] " + ((r.stderr or r.stdout).strip().splitlines() or ["no output"])[-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dest", choices=["codex", "claude"])
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--model", default="sonnet")
    a = ap.parse_args()
    if a.rebuild or not os.path.exists(LIB):
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "learn_view.py")], check=True, stdout=subprocess.DEVNULL)
    if not os.path.exists(LIB):
        sys.exit("exports/learning-library.html is missing and could not be rebuilt")
    t = truth()
    print(f"file: {LIB}\n      {t['size']:,} bytes, built {t['built']}, {t['n']} videos, {t['with_outcome']} with full notes")
    prompt = PROMPT.format(path=LIB, size=t["size"], built=t["built"], n=t["n"])
    cmd, sid, reply = send_codex(prompt, a.dry_run) if a.dest == "codex" else send_claude(prompt, a.dry_run, a.model)
    if a.dry_run:
        print("would run:", " ".join(cmd[:8]), "...")
        return
    print(f"\n{a.dest} replied:\n{reply}\n")
    problems = check(reply, t)
    print("verified against the file:", "PASS" if not problems else "FAIL")
    for p in problems:
        print("  -", p)
    if sid:
        print(f"session: {sid}")
        print("resume:  " + (f"cd {ROOT} && codex resume {sid}" if a.dest == "codex" else f"cd {ROOT} && claude --resume {sid}"))
    else:
        print("session id: not reported")
    sys.exit(1 if problems or not sid else 0)


if __name__ == "__main__":
    main()
