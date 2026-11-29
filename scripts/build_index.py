#!/usr/bin/env python3
"""Regenerate INDEX.md from every sources/*.md file's frontmatter.

Usage: build_index.py

Groups sources by topic, showing title, type, status, a link to the source
file, and (when status is applied) a link to its applied/ record. Pure
stdlib -- no YAML library, just enough parsing for this project's simple
frontmatter shape.
"""
import os
import re

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCES_DIR = os.path.join(REPO_ROOT, "sources")
APPLIED_DIR = os.path.join(REPO_ROOT, ".claude", "skills", "learn-apply", "applied")
INDEX_PATH = os.path.join(REPO_ROOT, "INDEX.md")

KNOWN_STATUSES = {"reference", "to-apply", "applied"}


def parse_frontmatter(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        text = f.read()
    m = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not m:
        return {}
    fm = {}
    for line in m.group(1).splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        key, value = key.strip(), value.strip()
        if value.startswith("[") and value.endswith("]"):
            items = [v.strip() for v in value[1:-1].split(",") if v.strip()]
            fm[key] = items
        else:
            fm[key] = value
    return fm


def main() -> None:
    if not os.path.isdir(SOURCES_DIR):
        print("no sources/ directory found -- nothing to index.")
        return

    entries = []
    for fname in sorted(os.listdir(SOURCES_DIR)):
        if not fname.endswith(".md"):
            continue
        path = os.path.join(SOURCES_DIR, fname)
        fm = parse_frontmatter(path)
        topics_raw = fm.get("topics", [])
        if isinstance(topics_raw, str):
            # tolerate a hand-written "topics: a, b" that never got bracketed
            topics_raw = [t.strip() for t in topics_raw.split(",") if t.strip()]
        entries.append({
            "slug": fname[:-3],
            "title": fm.get("title", fname[:-3]),
            "type": fm.get("type", "unknown"),
            "topics": topics_raw or ["untagged"],
            "status": fm.get("status", "reference"),
        })

    by_topic: dict[str, list[dict]] = {}
    for entry in entries:
        for topic in entry["topics"]:
            by_topic.setdefault(topic, []).append(entry)

    lines = ["# Knowledge Index", "", f"{len(entries)} sources, {len(by_topic)} topics.", ""]

    for topic in sorted(by_topic):
        lines.append(f"## {topic}")
        lines.append("")
        for entry in sorted(by_topic[topic], key=lambda e: e["title"]):
            if entry["status"] not in KNOWN_STATUSES:
                print(
                    f"warning: {entry['slug']}.md has unrecognized status "
                    f"{entry['status']!r} (expected one of {sorted(KNOWN_STATUSES)})"
                )
            link = f"sources/{entry['slug']}.md"
            row = f"- **[{entry['title']}]({link})** — {entry['type']}, `{entry['status']}`"
            if entry["status"] == "applied":
                applied_path = os.path.join(APPLIED_DIR, f"{entry['slug']}.md")
                if os.path.isfile(applied_path):
                    row += f" — [applied record](.claude/skills/learn-apply/applied/{entry['slug']}.md)"
            lines.append(row)
        lines.append("")

    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines).rstrip() + "\n")

    print(f"{INDEX_PATH} written: {len(entries)} sources across {len(by_topic)} topics.")


if __name__ == "__main__":
    main()
