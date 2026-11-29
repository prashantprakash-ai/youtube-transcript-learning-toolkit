#!/usr/bin/env bash
# Checks what this toolkit needs and, if you ask, installs the Claude Code skills.
#   ./install.sh            check dependencies and create the working folders
#   ./install.sh --skills   also link the skills into ~/.claude/skills (never overwrites)
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
ok()   { printf '  ok       %s\n' "$1"; }
miss() { printf '  MISSING  %s\n           %s\n' "$1" "$2"; MISSING=1; }
opt()  { printf '  optional %s\n           %s\n' "$1" "$2"; }
MISSING=0

echo "Checking requirements"
if command -v python3 >/dev/null 2>&1 && python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)'; then
  ok "python3 $(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
else
  miss "python3 3.9 or newer" "brew install python"
fi
if command -v yt-dlp >/dev/null 2>&1; then ok "yt-dlp"; else miss "yt-dlp (downloads captions)" "brew install yt-dlp   or   pipx install yt-dlp"; fi
if command -v ffmpeg >/dev/null 2>&1; then ok "ffmpeg"; else opt "ffmpeg (only for screenshots in transcripts)" "brew install ffmpeg"; fi
if command -v claude >/dev/null 2>&1; then ok "claude CLI"; else opt "claude CLI (writes the per-video notes)" "https://claude.com/claude-code"; fi

for d in sources briefs metadata exports; do mkdir -p "$HERE/$d"; done
echo "Created sources/ briefs/ metadata/ exports/ (all ignored by git)"

if [ "${1:-}" = "--skills" ]; then
  DEST="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
  mkdir -p "$DEST"
  echo "Linking skills into $DEST"
  for s in "$HERE"/.claude/skills/*/; do
    name="$(basename "$s")"
    if [ -e "$DEST/$name" ] || [ -L "$DEST/$name" ]; then
      echo "  skip     $name (already exists, left alone)"
    else
      ln -s "${s%/}" "$DEST/$name" && echo "  linked   $name"
    fi
  done
  echo "Start a new Claude Code session and type /learn-ask to see them."
fi

echo
if [ "$MISSING" = 1 ]; then echo "Install the missing items above, then run ./install.sh again."; exit 1; fi
echo "Ready. Try ./demo.sh, then: python3 scripts/fetch_transcript.py \"https://www.youtube.com/watch?v=VIDEO_ID\""
