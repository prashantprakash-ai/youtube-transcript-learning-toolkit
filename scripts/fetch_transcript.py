#!/usr/bin/env python3
"""Fetch a YouTube video's caption track and write it to sources/<slug>.md.

Usage: fetch_transcript.py <youtube-url-or-video-id>

Requires the `yt-dlp` CLI to be installed (brew install yt-dlp). No pip
dependencies -- only the standard library.
"""
import html
import os
import re
import subprocess
import sys
import tempfile
from datetime import date

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCES_DIR = os.path.join(REPO_ROOT, "sources")

VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def die(msg: str) -> None:
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)


def extract_video_id(arg: str) -> str:
    if VIDEO_ID_RE.match(arg):
        return arg
    patterns = [
        r"(?:v=|/videos/|embed/|shorts/|live/)([A-Za-z0-9_-]{11})",
        r"youtu\.be/([A-Za-z0-9_-]{11})",
    ]
    for pat in patterns:
        m = re.search(pat, arg)
        if m:
            return m.group(1)
    die(f"could not extract a YouTube video ID from: {arg}")


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    # Opt-in: set YTDLP_COOKIES_BROWSER=chrome to send the signed-in browser
    # session's cookies, which YouTube throttles less than an anonymous IP.
    browser = os.environ.get("YTDLP_COOKIES_BROWSER")
    if browser and cmd and cmd[0] == "yt-dlp":
        cmd = [cmd[0], "--cookies-from-browser", browser] + cmd[1:]
    return subprocess.run(cmd, capture_output=True, text=True)


def check_common_failures(combined_output: str) -> None:
    low = combined_output.lower()
    if "429" in combined_output or "too many requests" in low:
        die("YouTube rate-limited/blocked this request (HTTP 429). Wait and retry later.")
    if "private video" in low:
        die("this video is private -- no transcript can be fetched.")
    if "sign in to confirm your age" in low or "age-restricted" in low:
        die("this video is age-restricted and requires sign-in -- cannot fetch without auth.")
    if "members-only" in low or "join this channel" in low:
        die("this video is members-only -- cannot fetch without auth.")
    if "this live event" in low or "is a live stream" in low or "live stream" in low and "has not" in low:
        die("this is a live stream with no fixed transcript to fetch.")
    if "unavailable" in low:
        die("video unavailable (removed, deleted, or invalid ID).")


def list_subtitle_langs(url: str) -> tuple[dict, dict]:
    """Return (manual_langs, auto_langs) as {lang: True} dicts parsed from --list-subs."""
    result = run(["yt-dlp", "--skip-download", "--list-subs", url])
    combined = result.stdout + result.stderr
    check_common_failures(combined)
    if result.returncode != 0:
        die(f"yt-dlp failed listing subtitles:\n{result.stderr.strip()}")

    manual: dict[str, bool] = {}
    auto: dict[str, bool] = {}
    section = None
    for line in result.stdout.splitlines():
        if "Available subtitles" in line:
            section = "manual"
            continue
        if "Available automatic captions" in line:
            section = "auto"
            continue
        if section and re.match(r"^[A-Za-z0-9_-]+\s", line):
            lang = line.split()[0]
            if section == "manual":
                manual[lang] = True
            else:
                auto[lang] = True
    return manual, auto


def pick_lang(manual: dict, auto: dict) -> tuple[str, bool]:
    """Return (lang, is_manual). Prefers manual over auto, exact 'en' over 'en-*'."""
    for source, is_manual in ((manual, True), (auto, False)):
        if "en" in source:
            return "en", is_manual
        for lang in source:
            if lang.startswith("en-") or lang.startswith("en_"):
                return lang, is_manual
    available = sorted(set(manual) | set(auto))
    if not available:
        die("this video has no captions available at all (manual or auto-generated).")
    die(
        "no English caption track is available for this video. "
        f"Available languages: {', '.join(available)}"
    )


def vtt_time_to_seconds(ts: str) -> float:
    h, m, s = ts.split(":")
    sec, ms = s.split(".")
    return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000


def seconds_to_hhmmss(sec: float) -> str:
    total = int(sec)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


TIME_RE = re.compile(r"(\d{2}:\d{2}:\d{2}\.\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}\.\d{3})")


def parse_vtt(path: str) -> list[tuple[float, str]]:
    lines = open(path, encoding="utf-8").read().splitlines()
    cues = []
    i, n = 0, len(lines)
    while i < n:
        m = TIME_RE.search(lines[i])
        if m:
            start = vtt_time_to_seconds(m.group(1))
            i += 1
            buf = []
            while i < n and lines[i].strip() != "":
                buf.append(lines[i])
                i += 1
            raw = " ".join(buf)
            plain = re.sub(r"<[^>]+>", "", raw)
            plain = html.unescape(plain)
            plain = re.sub(r"\s+", " ", plain).strip()
            cues.append((start, plain))
        else:
            i += 1
    return cues


def dedupe_cues(cues: list[tuple[float, str]]) -> list[tuple[float, str]]:
    """Auto-caption VTT cues repeat a rolling window of prior words, and the
    window can slide (older words drop off the front as new ones are added
    at the end). So the overlap to remove is the longest suffix of the
    previous cue's words that matches a prefix of the current cue's words --
    not simply a common prefix from index 0."""
    out = []
    prev_words: list[str] = []
    for start, text in cues:
        words = text.split(" ") if text else []
        overlap = min(len(prev_words), len(words))
        while overlap > 0 and prev_words[len(prev_words) - overlap:] != words[:overlap]:
            overlap -= 1
        new_words = words[overlap:]
        if new_words:
            out.append((start, " ".join(new_words)))
        prev_words = words
    return out


def slugify(title: str) -> str:
    s = title.lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    s = re.sub(r"-{2,}", "-", s)
    return s or "untitled"


def unique_path(slug: str) -> str:
    path = os.path.join(SOURCES_DIR, f"{slug}.md")
    if not os.path.exists(path):
        return path
    n = 2
    while os.path.exists(os.path.join(SOURCES_DIR, f"{slug}-{n}.md")):
        n += 1
    return os.path.join(SOURCES_DIR, f"{slug}-{n}.md")


def main() -> None:
    if len(sys.argv) != 2:
        die("usage: fetch_transcript.py <youtube-url-or-video-id>")
    video_id = extract_video_id(sys.argv[1])
    url = f"https://www.youtube.com/watch?v={video_id}"

    manual, auto = list_subtitle_langs(url)
    lang, is_manual = pick_lang(manual, auto)

    # --print forces yt-dlp into a simulate mode that suppresses subtitle
    # writing, so title and subtitles must be fetched in separate invocations.
    title_result = run(["yt-dlp", "--skip-download", "--print", "title", url])
    check_common_failures(title_result.stdout + title_result.stderr)
    if title_result.returncode != 0:
        die(f"yt-dlp failed fetching the title:\n{title_result.stderr.strip()}")
    title = title_result.stdout.strip().splitlines()[-1] if title_result.stdout.strip() else video_id
    title = html.unescape(title)

    with tempfile.TemporaryDirectory() as tmpdir:
        sub_flag = "--write-subs" if is_manual else "--write-auto-subs"
        outtmpl = os.path.join(tmpdir, "%(id)s")
        cmd = [
            "yt-dlp",
            "--skip-download",
            sub_flag,
            "--sub-format", "vtt",
            "--sub-langs", lang,
            "-o", outtmpl,
            url,
        ]
        result = run(cmd)
        combined = result.stdout + result.stderr
        check_common_failures(combined)
        if result.returncode != 0:
            die(f"yt-dlp failed fetching subtitles:\n{result.stderr.strip()}")

        vtt_files = [f for f in os.listdir(tmpdir) if f.endswith(".vtt")]
        if not vtt_files:
            die("yt-dlp reported success but produced no .vtt file -- unexpected format change?")
        vtt_path = os.path.join(tmpdir, vtt_files[0])

        cues = parse_vtt(vtt_path)
        if not cues:
            die("subtitle file was empty after parsing.")
        lines = dedupe_cues(cues)

    os.makedirs(SOURCES_DIR, exist_ok=True)
    slug = slugify(title)
    out_path = unique_path(slug)

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("---\n")
        f.write(f"url: {url}\n")
        f.write(f"title: {title}\n")
        f.write("type: video\n")
        f.write("topics: []\n")
        f.write("status: reference\n")
        f.write(f"saved: {date.today().isoformat()}\n")
        f.write("---\n\n")
        for start, text in lines:
            f.write(f"[{seconds_to_hhmmss(start)}] {text}\n")

    print(out_path)


if __name__ == "__main__":
    main()
