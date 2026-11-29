#!/bin/zsh
# Throttled, resumable capture of many videos: metadata, transcript, screenshots, index.
# Usage: scripts/capture_batch.sh <id|url|playlist-url> [...]
# Run it in the background (it can take an hour); read metadata/batch-*.log for progress.
# Env: YTDLP_COOKIES_BROWSER=chrome  -> send browser cookies (sends your Chrome cookies to YouTube; see the README).
cd "${0:A:h}/.." || exit 1
mkdir -p metadata
STAMP=$(date +%Y-%m-%d-%H%M)
LOG=metadata/batch-$STAMP.log
META=metadata/library.jsonl
log(){ echo "$(date +%H:%M:%S) $*" | tee -a $LOG; }

# 1. Expand arguments into unique 11-character video IDs.
IDS=()
for a in "$@"; do
  if [[ $a == *list=* ]]; then
    for x in $(yt-dlp --flat-playlist --print id "$a" 2>/dev/null); do IDS+=($x); done
  else
    id=$(echo "$a" | grep -oE '[A-Za-z0-9_-]{11}' | tail -1); IDS+=(${id:-$a})
  fi
done
IDS=(${(u)IDS})
log "batch of ${#IDS} videos; cookies=${YTDLP_COOKIES_BROWSER:-off}"

# 2. Metadata for all of them (cheap, rarely throttled).
python3 scripts/fetch_metadata.py $META $IDS 2>&1 | tee -a $LOG

# 3. Transcripts, one at a time. Dedupe by video ID, not by title: different
#    videos can share a title, and the script adds -2 to the slug for those.
for id in $IDS; do
  if grep -rlqE "(v=|youtu\.be/|shorts/)$id" sources/; then log "skip $id (already saved)"; continue; fi
  for try in 1 2 3 4; do
    out=$(python3 scripts/fetch_transcript.py $id 2>&1 | tail -1)
    if [[ $out == */sources/*.md ]]; then
      log "transcript ok $id -> ${out:t}"
      python3 scripts/capture_screenshots.py "$out" 2>&1 | tail -1 | tee -a $LOG
      python3 scripts/brief_video.py $id 2>&1 | tail -1 | tee -a $LOG   # AI note: takeaway, key points, actions, topics, theme
      break
    fi
    log "transcript try$try $id: $out"
    # 429 is temporary: wait and retry. Anything else (no captions, private,
    # removed, live) is permanent: record it and move on.
    if [[ $out == *429* ]]; then sleep 300; else log "permanent-fail $id"; break; fi
  done
  sleep 45
done

python3 scripts/build_index.py 2>&1 | tail -1 | tee -a $LOG
python3 scripts/learn_view.py 2>&1 | tail -1 | tee -a $LOG
log "DONE. Failures: $(grep -c 'permanent-fail' $LOG) permanent; still-rate-limited ones show 'try4' above."
