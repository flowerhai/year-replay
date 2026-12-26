# Sources and fallback

The runner reads the chosen sources only. Repeat `--source` or `--input` to combine. A dedicated input directory includes matching files recursively. Do not point it at a home folder, a general project directory or a whole account export. Keep one copy of each transcript.

| Key | Default location | Recognized user turn |
| --- | --- | --- |
| codex | `~/.codex/{sessions,archived_sessions}/**/*.jsonl` | `event_msg/user_message`, otherwise `response_item` with user text. Respects CODEX_HOME. |
| claude | `~/.claude/projects/*/*.jsonl` | user message, text blocks. Respects CLAUDE_CONFIG_DIR. |
| cursor | `~/.cursor/projects/*/agent-transcripts/**` | dated JSONL turns with role and message, including user_query. Many Cursor files have no timestamps. |
| gemini | `~/.gemini/tmp/*/chats/session-*.json[l]` | messages with type user and content |
| copilot | `~/.copilot/session-state/*/events.jsonl` | CLI user.message with data.content |
| openclaw | `~/.openclaw/agents/*/sessions/*.jsonl` | message with role user |
| pi | `~/.pi/agent/sessions/**/*.jsonl` | message with role user |

`--input /path/to/export.json` handles the above JSON formats, dated OpenCode message exports (`info.role=user`, `info.time.created`, text parts), ChatGPT `conversations.json` active branches with `current_node`, and the following portable layouts. A manually supplied file is labeled Import. For other tools, export or prepare only the dated items the user authorized. Never read an entire proprietary database on spec.

```json
[{"date":"2026-02-01","text":"I finally printed a map for our walking club."}]
```

JSONL / NDJSON also accepts one `{"timestamp":"2026-01-02T03:04:05Z","role":"user","content":"..." }` per line. For text or Markdown, one dated user memory per line, e.g. `2026-05-09 The paper map survived the rain.` Avoid assistant replies. If dates are missing, ask for confirmed dated memories. No inferred timestamps. Use `--tz +08:00` or `--tz UTC` when needed. Naive dates are assumed local to the selected zone. JSON documents over 128 MiB and JSONL lines over 8 MiB are skipped. Split large exports locally into JSONL. Skipped counts include issues in files across years.

For no-model mode use `python3 scripts/replay.py quick --input /path/notes.txt --year 2026 --lang en --out /private/replay.html`. It selects up to five unreviewed excerpts. Tell the user to inspect them locally before sharing anything. Never read the resulting file into model context if local-only was requested.

Without Python, use [make.html](https://github.com/flowerhai/year-replay/raw/refs/heads/main/make.html), also shipped at the repository root. It runs offline and accepts dated notes only. If supplying a curated story for this form, use the format in story.md with integer **line numbers starting from 1**, ignoring blank lines, instead of sampled IDs. Choose one year per file. It can download an HTML replay of up to six notes without calling an AI.

When the local environment can write files but lacks Python, use the portable page with the chosen notes and story using an available local browser. If it cannot access history or write files, explain the limitation, give the download link, and prepare the dated notes and story payload from the authorized material if available. Avoid implying every agent has history access.
