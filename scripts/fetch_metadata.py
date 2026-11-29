#!/usr/bin/env python3
"""Append one valid JSON line of video metadata per ID to a .jsonl file.

Usage: fetch_metadata.py <out.jsonl> <video-id-or-url> [...]

Skips IDs already present in the output file. Uses yt-dlp -J and json.dumps, so
every line parses. (An earlier shell version truncated the description inside
yt-dlp's JSON template, which cut off the closing quote and broke the line.)
Set YTDLP_COOKIES_BROWSER=chrome to send browser cookies (see learn-video-transcribe skill).
"""
import json
import os
import re
import subprocess
import sys


def video_id(arg: str) -> str:
    m = re.search(r"(?:v=|youtu\.be/|shorts/)([\w-]{11})", arg)
    return m.group(1) if m else arg


def main() -> None:
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    out, ids = sys.argv[1], [video_id(a) for a in sys.argv[2:]]
    done = set()
    if os.path.exists(out):
        for line in open(out):
            try:
                done.add(json.loads(line)["id"])
            except (ValueError, KeyError):
                pass
    browser = os.environ.get("YTDLP_COOKIES_BROWSER")
    for vid in ids:
        if vid in done:
            print(f"meta skip {vid}")
            continue
        cmd = ["yt-dlp", "--skip-download", "--no-warnings", "-J",
               f"https://www.youtube.com/watch?v={vid}"]
        if browser:
            cmd[1:1] = ["--cookies-from-browser", browser]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            print(f"meta FAIL {vid}: {r.stderr.strip().splitlines()[-1] if r.stderr.strip() else 'unknown'}")
            continue
        d = json.loads(r.stdout)
        rec = {
            "id": vid,
            "url": d.get("webpage_url"),
            "title": d.get("title"),
            "channel": d.get("channel"),
            "duration": d.get("duration_string"),
            "upload_date": d.get("upload_date"),
            "views": d.get("view_count"),
            "description": (d.get("description") or "")[:600],
        }
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"meta ok {vid}")


if __name__ == "__main__":
    main()
