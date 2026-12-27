# Sources and fallback

The runner reads the chosen sources only. Repeat `--source` or `--input` to combine. A dedicated input directory includes matching files recursively. Do not point it at a home folder, a general project directory or a whole account export. Keep one copy of each transcript.

| Key | Default location | Recognized user turn |
| --- | --- | --- |
| codex | `~/.codex/{sessions,archived_sessions}/**/*.jsonl` | `event_msg/user_message` and `response_item` with user text. Nearby duplicate representations are merged. Respects CODEX_HOME. |
| claude | `~/.claude/projects/*/*.jsonl` | user message, text blocks. Respects CLAUDE_CONFIG_DIR. |
| cursor | `~/.cursor/projects/*/agent-transcripts/**` | dated JSONL turns with role and message, including user_query. Many Cursor files have no timestamps. |
| gemini | `~/.gemini/tmp/*/chats/session-*.json[l]` | messages with type user and content |
| copilot | `~/.copilot/session-state/*/events.jsonl` | CLI user.message with data.content. Respects COPILOT_HOME. |
| openclaw | `~/.openclaw/agents/*/sessions/*.jsonl` | message with role user. Respects OPENCLAW_STATE_DIR. |
| pi | `~/.pi/agent/sessions/**/*.jsonl` | message with role user. Respects PI_CODING_AGENT_DIR. |

`--input /path/to/export.json` handles the above JSON formats, dated OpenCode message exports (`info.role=user`, `info.time.created`, text parts), ChatGPT `conversations.json` active branches with `current_node`, and the following portable layouts. A manually supplied file is labeled Import. For other tools, export or prepare only the dated items the user authorized. Never read an entire proprietary database on spec.

```json
[{"date":"2026-02-01","text":"I finally printed a map for our walking club."}]
```

JSONL / NDJSON also accepts one `{"timestamp":"2026-01-02T03:04:05Z","role":"user","content":"..." }` per line. For text or Markdown, one dated user memory per line. Both `2026-05-09 The map survived.` and `2026-05-09 16:20 The map survived.` work. Avoid assistant replies. If dates are missing, ask for confirmed dated memories. No inferred timestamps. Use `--tz +08:00` or `--tz UTC` when needed. Naive dates are assumed local to the selected zone. Split JSON documents larger than 128 MiB into JSONL locally. The same limit applies per decoded line. Large Codex tool outputs can be skipped without hiding later turns.

### Archives and missing data

Match the underlying name before the compression suffix. Every source above and explicit imports accept `.gz`, `.gzip`, `.xz`, `.bz2`, `.zst` and `.zstd`. Reads are streamed without extracting transcripts to disk. Recognized JSONL rotations include numeric versions, reset, archived, compact, bak and backup, e.g. `s.jsonl.reset.2026-02-03.gz`. OpenClaw `.jsonl.deleted.*` tombstones require an explicit request plus `--include-deleted`. Never scan a full ZIP or database. For a ZIP export, extract just the authorized transcript files first.

- Python 3.9+ handles plain, gzip, xz and bzip2. `discover` prints the detected Zstandard backend. Use Python 3.14+ with `compression.zstd`, an environment with `backports.zstd` (install using `python -m pip install backports.zstd` in a virtual environment), or `zstd` on PATH. For a CLI-only install, make sure the agent process can see the executable.
- Missing Zstandard support, unreadable files, oversized input, unsupported explicit files or damaged streams stop the default scan. A corrupt stream contributes zero entries. If an incomplete result is wanted, `--allow-partial` keeps the rest with a warning in the HTML. Never describe such a result as complete. Other issues such as undated messages, malformed records, unrecognized suffixes, missing sources or database-only history show a coverage warning. Counts can include files outside the requested year.
- Codex scans sessions and archives across projects. Known exec, automation and subagent sessions, system wrappers and heartbeat prompts are excluded. Claude Code subagent directories are excluded. A recognized local OpenClaw database triggers a reminder to provide dated exports for DB-only content. Custom roots, old versions, unsynced chats, textless turns, hidden files and proprietary storage may require a separate export. Check [OpenClaw session formats](https://docs.openclaw.ai/cli/sessions) and [Codex compressed rollouts](https://github.com/openai/codex/issues/70759) for background.
- Use `--before 2026-12-28T00:00:00` for an exclusive time cutoff in the chosen zone. Only actual timestamps enter hourly and rolling 600-second counts. A date without a time is never recorded as midnight.
- For native transcripts, the last user entry and recognized final assistant response or explicit stop event determine one tentative outcome per thread. Chinese and English phrase rules can miss nuanced replies or pick up document text. `collect --review-out /private/audit.json` additionally writes short masked excerpts from those exchanges for local spot checks. Treat that file as private. No assistant excerpts go into the HTML. Generic imports and the portable notes maker do not infer thread outcomes.
- Codex token totals use changes in cumulative counters within eligible threads. The first snapshot or a counter reset uses the reported last-call value when present. Per-call reports are a fallback when snapshots are absent. A token peak can occur on a day with no new user entry. Cached input is included and can heavily outweigh output. Files lacking counters contribute no usage estimate.

### Local and portable editions

For no-model mode use `python3 scripts/replay.py quick --input /path/notes.txt --year 2026 --lang en --out /private/replay.html`. It selects up to five unreviewed excerpts. Tell the user to inspect them locally before sharing anything. Never read the resulting file into model context if local-only was requested.

Without Python, use [make.html](https://flowerhai.github.io/year-replay/make.html), also shipped at the repository root. The downloaded copy runs offline and accepts dated notes only. If supplying a curated story for this form, use the format in story.md with integer **line numbers starting from 1**, ignoring blank lines, instead of sampled IDs. Choose one year per file. It can download an HTML replay of up to six notes without calling an AI.

When the local environment can write files but lacks Python, use the portable page with the chosen notes and story using an available local browser. If it cannot access history or write files, explain the limitation, give the download link, and prepare the dated notes and story payload from the authorized material if available. Avoid implying every agent has history access.
