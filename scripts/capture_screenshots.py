#!/usr/bin/env python3
"""Grab periodic screenshots from a captured video and insert them into its
sources/<slug>.md transcript at the matching timestamp.

Usage: capture_screenshots.py <source_md_path>

Requires `yt-dlp` and `ffmpeg` (brew install ffmpeg). No pip dependencies.
Idempotent: re-running skips timestamps that already have an image line.
"""
import os
import re
import subprocess
import sys
import tempfile

INTERVAL_SECONDS = 120


def die(msg: str) -> None:
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True)


def check_tools() -> None:
    if run(["which", "yt-dlp"]).returncode != 0:
        die("yt-dlp not found. Install with: brew install yt-dlp")
    if run(["which", "ffmpeg"]).returncode != 0:
        die("ffmpeg not found. Install with: brew install ffmpeg")


def read_frontmatter_url(md_path: str) -> str:
    with open(md_path, encoding="utf-8") as f:
        lines = f.readlines()
    if not lines or lines[0].strip() != "---":
        die(f"no frontmatter found in {md_path}")
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if line.startswith("url:"):
            return line.split(":", 1)[1].strip()
    die(f"no 'url:' field found in frontmatter of {md_path}")


def seconds_to_hhmmss(sec: int) -> str:
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def get_duration(url: str) -> int:
    result = run(["yt-dlp", "--skip-download", "--print", "duration", url])
    combined = result.stdout + result.stderr
    low = combined.lower()
    if "429" in combined or "too many requests" in low:
        die("YouTube rate-limited/blocked this request (HTTP 429). Wait and retry later.")
    if "private video" in low:
        die("this video is private -- cannot fetch screenshots.")
    if "unavailable" in low:
        die("video unavailable (removed, deleted, or invalid ID).")
    if result.returncode != 0 or not result.stdout.strip():
        die(f"yt-dlp failed getting video duration:\n{result.stderr.strip()}")
    try:
        return int(float(result.stdout.strip().splitlines()[-1]))
    except ValueError:
        die(f"unexpected duration output from yt-dlp: {result.stdout.strip()!r}")


def download_video(url: str, dest_dir: str) -> str:
    outtmpl = os.path.join(dest_dir, "video.%(ext)s")
    result = run([
        "yt-dlp", "-f", "bestvideo[height<=360][ext=mp4]/bestvideo[height<=360]/worstvideo",
        "-o", outtmpl, url,
    ])
    if result.returncode != 0:
        die(f"yt-dlp failed downloading video:\n{result.stderr.strip()}")
    candidates = [f for f in os.listdir(dest_dir) if f.startswith("video.")]
    if not candidates:
        die("yt-dlp reported success but produced no video file.")
    return os.path.join(dest_dir, candidates[0])


def extract_frame(video_path: str, timestamp_sec: int, out_path: str) -> bool:
    result = run([
        "ffmpeg", "-y", "-ss", str(timestamp_sec), "-i", video_path,
        "-frames:v", "1", "-q:v", "3", out_path,
    ])
    return result.returncode == 0 and os.path.exists(out_path)


TIME_LINE_RE = re.compile(r"^\[(\d{2}):(\d{2}):(\d{2})\]")


def insert_screenshots(md_path: str, slug: str, shots: list[tuple[int, str]]) -> int:
    """shots: list of (timestamp_sec, image_relpath), sorted ascending.
    Returns count of newly-inserted lines."""
    with open(md_path, encoding="utf-8") as f:
        lines = f.readlines()

    existing_images = {line.strip() for line in lines if line.strip().startswith("![screenshot")}

    line_times = []
    for i, line in enumerate(lines):
        m = TIME_LINE_RE.match(line)
        if m:
            sec = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
            line_times.append((sec, i))

    if not line_times:
        die(f"no [HH:MM:SS] transcript lines found in {md_path}")

    inserted = 0
    insertions = []
    for ts, relpath in shots:
        img_line = f"![screenshot {seconds_to_hhmmss(ts)}]({relpath})\n"
        if img_line.strip() in existing_images:
            continue
        best_idx = None
        for sec, idx in line_times:
            if sec <= ts:
                best_idx = idx
            else:
                break
        if best_idx is None:
            best_idx = line_times[0][1]
        insertions.append((best_idx, ts, img_line))
        inserted += 1

    # Multiple shots can share a best_idx (any caption gap > 120s). Insert
    # descending idx (so earlier positions stay valid), and within a tie,
    # descending ts -- each insert at the same idx pushes the previous one
    # down, so processing highest ts first leaves ascending ts top-to-bottom.
    for idx, ts, img_line in sorted(insertions, key=lambda x: (-x[0], -x[1])):
        lines.insert(idx + 1, img_line)

    with open(md_path, "w", encoding="utf-8") as f:
        f.writelines(lines)

    return inserted


def main() -> None:
    if len(sys.argv) != 2:
        die("usage: capture_screenshots.py <source_md_path>")
    md_path = sys.argv[1]
    if not os.path.isfile(md_path):
        die(f"file not found: {md_path}")

    check_tools()
    url = read_frontmatter_url(md_path)
    duration = get_duration(url)

    slug = os.path.splitext(os.path.basename(md_path))[0]
    source_dir = os.path.dirname(os.path.abspath(md_path))
    shots_dir = os.path.join(source_dir, "screenshots", slug)
    os.makedirs(shots_dir, exist_ok=True)

    timestamps = list(range(0, duration, INTERVAL_SECONDS))
    if not timestamps:
        timestamps = [0]

    with tempfile.TemporaryDirectory() as tmpdir:
        video_path = download_video(url, tmpdir)

        shots = []
        for ts in timestamps:
            hhmmss = seconds_to_hhmmss(ts).replace(":", "-")
            out_path = os.path.join(shots_dir, f"{hhmmss}.jpg")
            relpath = f"screenshots/{slug}/{hhmmss}.jpg"
            if os.path.exists(out_path):
                shots.append((ts, relpath))
                continue
            if extract_frame(video_path, ts, out_path):
                shots.append((ts, relpath))
            else:
                print(f"warning: failed to extract frame at {seconds_to_hhmmss(ts)}", file=sys.stderr)

    if not shots:
        die("no screenshots were successfully extracted.")

    inserted = insert_screenshots(md_path, slug, shots)
    print(f"{len(shots)} screenshots captured, {inserted} new image lines inserted into {md_path}")


if __name__ == "__main__":
    main()
