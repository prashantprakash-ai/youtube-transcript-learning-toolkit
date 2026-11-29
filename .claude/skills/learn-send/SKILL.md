---
name: learn-send
description: Add the complete learning-library HTML to a ChatGPT project (Sources) or a Claude project (Context), or load it into a local Codex or Claude Code session, and verify it arrived. Use on /learn-send, $learn-send, or requests to send, share or upload the whole library page. Ask which destination when it is not stated.
---

# Send the whole learning library

Deliver the real file, not a summary, pasted text or selected transcripts: `exports/learning-library.html` in the repo folder.

It holds every video with its notes, metadata and full transcript. Check that it exists and report its size and modified time in one line. Reuse the current file. Rebuild with `python3 scripts/learn_view.py` and `python3 scripts/build_library.py` (no model call) only if the user asks or the file is missing.

## Ask the destination

If it was not given, ask one short question: "Where should I send the whole library: a ChatGPT project, a Claude project, or a local agent session?" Use the user's personal accounts only. Never use a work workspace, and never publish the file or open a link to it.

## ChatGPT project, Sources tab

1. Ask for the project URL if you do not have it. Open it in the signed-in Chrome through Claude in Chrome, on the Sources tab. If the user is signed out, ask them to sign in. Never enter credentials, and change no account settings.
2. With `find`, locate the file input inside the Sources panel, next to "Add sources". Do not use the chat box's attach button: that attaches to one chat and not to the project.
3. Upload the HTML with the extension's file-upload tool, then wait until `learning-library.html` appears in the Sources list. A selected file is not proof, so check the list.
4. If an older copy is already there, tell the user and ask before removing it. A project holds a snapshot, so a rebuild means uploading again. Never delete anything without a yes.

## Claude project, Context

1. Ask for the project URL if you do not have it, and open it. Same sign-in and settings rules.
2. In Context, find the file input that belongs to "Upload from device, Files". There is a second input for folders. Do not use it, and do not click the menu items, because they open a native file picker that cannot be driven.
3. Upload the HTML and wait until it is listed. Check any capacity indicator, and report if the project says it is near its limit.
4. Same replace rule: ask before removing an older copy.

## If the upload is refused

The file-upload tool only accepts files shared with the session. If it says the file is not allowed, stop and tell the user: "Not sent. Please add the repo folder to this session (in Claude Code, `/add-dir <path to this repo>`), then ask me again." Do not copy the file elsewhere or serve it from a local web server to get around it.

## Report

If sent, say so with the destination, the project URL, and the filename and size as the project lists them. A project source is not a chat message: the user opens a new chat inside the project to use it. If something blocked or could not be verified, say which step stopped. If a service rejects the HTML or its size, keep the original and offer a ZIP of the same file. Ask before substituting any other format.

## Local Codex or Claude Code session

From the repo folder:

```
python3 scripts/send_library.py codex      # or: claude
```

It starts a saved session, points the agent at the file on disk, checks the agent's counts against the real file, and prints the resume command (`codex resume <id>` or `claude --resume <id>`). Only a PASS counts as sent.

## Rules

- The file contains full transcripts and notes. Tell the user that once before the first send.
- Never a work account, a public link or a tunnel to the machine.
- Leave the file and scripts untouched. Do not edit the HTML to make a send pass.
