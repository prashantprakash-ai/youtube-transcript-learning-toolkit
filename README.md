# Learn from YouTube with Claude Code: transcript skills and an offline library

Seven Claude Code skills, and the Python scripts behind them, that turn the videos and articles you save into notes, a searchable offline library, and a study file for ChatGPT or Claude. You talk to Claude Code. It downloads the transcript, writes the note, files it, and later helps you use what you learned.

![The library page: videos grouped into themes, with counts and how many have notes](docs/library.png)

I built it after the same thing kept happening: I'd watch a good talk, remember little a week later, and never act on it.

## Start in two minutes

```bash
git clone https://github.com/prashantprakash-ai/youtube-transcript-learning-toolkit.git
cd youtube-transcript-learning-toolkit
./install.sh        # checks python3, yt-dlp, ffmpeg and claude; creates the working folders
claude              # open Claude Code in this folder
```

Claude reads `CLAUDE.md` here and tells you how to begin. Then paste a link and say "save this", or type `/learn-ask`.

To see the finished result first, run `./demo.sh`. It builds the library from three made-up videos, with no network, account or model call, and opens it.

## What to say

You don't need command names. Say what you want, or use the slash command.

| You say | Skill | What happens |
| --- | --- | --- |
| "Save this video: https://www.youtube.com/watch?v=..." | `learn-video-transcribe` | Downloads the captions to `sources/`, then writes a short note: takeaway, key points, actions. |
| "Capture this playlist" | `learn-video-transcribe` | The same for every video, throttled and resumable. A long list takes about an hour. |
| "Save this article: https://..." | `learn-article` | Saves the text the same way. |
| "What did I learn this month?" or "Synthesize my videos about estimating" | `learn-view` | Opens the library and writes a synthesis across videos, naming each source. |
| "Help me use the code review video on the PR I'm reviewing today" | `learn-apply` | Asks for the real situation, pulls the method, produces something you can check, and records it. |
| "Put my planning videos in one file I can study in ChatGPT" | `study-send` | Builds one context file with transcripts and tutor instructions. It sends nothing on its own. |
| "Add my whole library to my ChatGPT project" | `learn-send` | Uploads the library page through your signed-in browser, then checks it arrived. |
| "Which of these should I use?" | `learn-ask` | Recommends one and gives you an example to paste. |

## How it fits together

```
link  ->  sources/<slug>.md  ->  briefs/<slug>.md  ->  exports/learning-library.html
         (transcript)            (note, by a model)     (browse, synthesize, apply, study)
```

The transcript is saved verbatim, so the note can always be checked against it. The library is one self-contained HTML file that works offline. Each theme page shows the takeaways and the prompt to say next:

![A theme page with key takeaways, a prompt to synthesize, and the videos in the group](docs/library-theme.png)

## Without Claude Code

The scripts work on their own:

```bash
python3 scripts/fetch_transcript.py "https://www.youtube.com/watch?v=VIDEO_ID"   # writes sources/<slug>.md
python3 scripts/fetch_metadata.py metadata/library.jsonl VIDEO_ID                # channel, length, description
python3 scripts/learn_view.py --fetch-missing                                    # builds exports/learning-library.html
```

- `capture_batch.sh <id|url|playlist> ...` captures many videos, throttled and resumable.
- `capture_screenshots.py` inserts a screenshot every two minutes into a transcript (needs `ffmpeg`).
- `build_index.py` writes `INDEX.md`. It links to applied notes under `.claude/skills/learn-apply/applied/` when that folder exists.
- `build_study_context.py` bundles chosen videos into one file for ChatGPT or Claude.
- `send_library.py` loads the library into a local Codex or Claude Code session and checks the agent read it correctly.
- `brief_video.py` writes a note per video with the `claude` CLI. `validate_briefs.py` is an optional Opus check against the transcript. Set `VALIDATE_MODEL` to change it.

The scripts run from the repo root and create `sources/`, `briefs/`, `metadata/` and `exports/` there. `.gitignore` keeps all four out of git.

## What costs tokens and what leaves your machine

- Downloading transcripts uses no model. It talks to YouTube through `yt-dlp`.
- Notes use one Sonnet request per video through the `claude` CLI, so they count against your Claude plan.
- `validate_briefs.py` is a separate Opus pass that you run on purpose.
- `study-send` and `learn-send` upload transcripts to ChatGPT or Claude only through your own action or an explicit yes. A project holds a snapshot, so a rebuild means uploading again.

## If the skills don't show up

- Open Claude Code in this folder. It loads `.claude/skills/` from the project, and type `/` to see the `learn-` and `study-` entries.
- To use them from any folder, run `./install.sh --skills`, then start a new Claude Code session. It links the skills into `~/.claude/skills` and skips any name that already exists.
- Claude on the web and regular chat can't see your local files, so run the workflows from a local Claude Code session.
- I also use these from Codex by linking the skill folders into `~/.agents/skills`. `install.sh` doesn't do that for you.

## Things that went wrong

- **HTTP 429 on captions** starts after about 7 quick fetches from one IP. Waiting up to 45 minutes didn't clear it. Setting `YTDLP_COOKIES_BROWSER=chrome` fixed it on the first try. That sends your own Chrome cookies to YouTube through yt-dlp, so the capture skill asks you first, once per session.
- **"No captions available"** is permanent for that video. Skip it.
- **Titles repeat.** Different videos can share one, so the slug gets a `-2` suffix and everything dedupes by video ID.
- **Truncated descriptions break JSON.** An early shell version cut a description inside yt-dlp's template and corrupted the line, which is why `fetch_metadata.py` uses `json.dumps`.
- Quote any URL with `?` in zsh, or it fails with "no matches found".

## Limits

- Captions only. There is no audio transcription, so videos without captions are lost.
- Python 3.9 or newer. I built and used it on macOS with Homebrew. `demo.sh` and `install.sh` ran from a fresh clone, but I haven't run the capture path on Linux or Windows.
- Capture depends on YouTube and `yt-dlp`, and both change. If captures start failing, update `yt-dlp` first.
- Notes and syntheses are written by a model from the transcript. They don't verify what a speaker claims.

## Don't publish what you capture

Transcripts belong to the people who made the videos. Keep `sources/` out of public repos.

## License

MIT. See `LICENSE`.
