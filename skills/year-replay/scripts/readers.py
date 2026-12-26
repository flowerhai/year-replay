"""Local transcripts -> dated user text. No network or external dependencies."""
import json
import os
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path

MiB = 1024 * 1024
SOURCES = {
    "codex": ("Codex", [".codex/sessions", ".codex/archived_sessions"], ["**/*.jsonl"]),
    "claude": ("Claude Code", [".claude/projects"], ["*/*.jsonl"]),
    "cursor": ("Cursor", [".cursor/projects"], ["*/agent-transcripts/**/*.jsonl", "*/agent-transcripts/**/*.txt"]),
    "gemini": ("Gemini CLI", [".gemini/tmp"], ["*/chats/session-*.json", "*/chats/session-*.jsonl"]),
    "copilot": ("Copilot CLI", [".copilot/session-state"], ["*/events.jsonl"]),
    "openclaw": ("OpenClaw", [".openclaw/agents"], ["*/sessions/*.jsonl"]),
    "pi": ("Pi", [".pi/agent/sessions"], ["**/*.jsonl"]),
    "export": ("Import", [], ["**/*.jsonl", "**/*.ndjson", "**/*.json", "**/*.txt", "**/*.md"]),
}


def roots(key):
    if key == "codex" and os.environ.get("CODEX_HOME"):
        return [Path(os.environ["CODEX_HOME"]).expanduser() / d for d in ("sessions", "archived_sessions")]
    if key == "claude" and os.environ.get("CLAUDE_CONFIG_DIR"):
        return [Path(os.environ["CLAUDE_CONFIG_DIR"]).expanduser() / "projects"]
    return [Path.home() / part for part in SOURCES[key][1]]


def files(key, base):
    if base.is_symlink():
        return
    if base.is_file():
        yield base
        return
    for pat in SOURCES[key][2]:
        for path in base.glob(pat):
            if (path.is_file() and not path.is_symlink() and
                    not any(s.startswith(".") or s in ("subagents", "node_modules")
                            for s in path.relative_to(base).parts)
                    and path.resolve().is_relative_to(base.resolve())):
                yield path


def zone(name):
    if name == "local":
        return None
    if name.upper() in ("UTC", "Z"):
        return timezone.utc
    if re.fullmatch(r"[+-]\d\d:\d\d", name):
        h, m = int(name[1:3]), int(name[4:])
        if h < 24 and m < 60:
            return timezone((1 if name[0] == "+" else -1) * timedelta(hours=h, minutes=m))
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except (KeyError, ValueError):
        raise ValueError("Unknown time zone. Try local, UTC or +08:00.")


def when(value, tz):
    if isinstance(value, (float, int)) and not isinstance(value, bool):
        return datetime.fromtimestamp(value / 1000 if value > 1e11 else value, timezone.utc).astimezone(tz)
    if not isinstance(value, str) or len(value) < 10:
        raise ValueError("missing time")
    day = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if not day.tzinfo:
        day = day.replace(tzinfo=tz)
    return day.astimezone(tz)


def content(data):
    if isinstance(data, str):
        return data
    if isinstance(data, dict):
        if data.get("type") not in (None, "text", "input_text") or data.get("synthetic") or data.get("ignored"):
            return ""
        return content(data.get("text") or data.get("parts"))
    if isinstance(data, list):
        return "\n".join(filter(None, map(content, data)))
    return ""


def unpack(obj):
    """Expand exports including the active ChatGPT branch."""
    if isinstance(obj, list):
        for item in obj:
            yield from unpack(item)
    elif isinstance(obj, dict):
        nodes = obj.get("mapping")
        if isinstance(nodes, dict):
            key, seen, branch = obj.get("current_node"), set(), []
            while isinstance(key, str) and key in nodes and key not in seen:
                seen.add(key)
                node = nodes[key]
                msg = node.get("message") or {}
                if msg.get("author", {}).get("role") == "user" and not (msg.get("metadata") or {}).get("is_visually_hidden_from_conversation"):
                    branch.append({"role": "user", "timestamp": msg.get("create_time"),
                                   "content": msg.get("content", {}).get("parts")})
                key = node.get("parent")
            yield from reversed(branch)
        elif isinstance(obj.get("messages"), list):
            yield from unpack(obj["messages"])
        else:
            yield obj


def extract(obj, key):
    if any(obj.get(f) for f in ("isMeta", "isSidechain", "isCompactSummary", "isSynthetic", "toolUseResult")):
        return
    kind = obj.get("type")
    stamp = obj.get("timestamp") or obj.get("date") or obj.get("created_at") or obj.get("ts")
    if kind in ("event_msg", "response_item"):
        payload = obj.get("payload") or {}
        if kind == "event_msg" and payload.get("type") == "user_message":
            return stamp, content(payload.get("message")), "event"
        if kind == "response_item" and payload.get("role") == "user":
            return stamp, content(payload.get("content")), "shadow"
        return
    if kind == "user.message":
        return stamp, content((obj.get("data") or {}).get("content")), ""
    msg = obj.get("message")
    if isinstance(msg, dict):
        if (msg.get("role") or obj.get("role") or kind) == "user":
            return stamp or msg.get("timestamp"), content(msg.get("content")), ""
        return
    if isinstance(obj.get("info"), dict) and obj["info"].get("role") == "user":
        return (obj["info"].get("time") or {}).get("created"), content(obj.get("parts")), ""
    role = obj.get("role") or kind
    if role in ("user", "human") or (key == "export" and role is None and "text" in obj and "date" in obj):
        return stamp, content(obj.get("content") or obj.get("text") or obj.get("parts") or msg), ""


def lines(handle, warnings):
    while True:
        data = handle.readline(8 * MiB)
        if not data:
            return
        if not data.endswith(b"\n") and len(data) == 8 * MiB:
            while data and not data.endswith(b"\n"):
                data = handle.readline(8 * MiB)
            warnings["oversize"] += 1
            continue
        if data.strip():
            yield data.decode("utf-8-sig", errors="replace").strip()


def objects(path, warnings):
    with path.open("rb") as handle:
        ext = path.suffix.lower()
        if ext in (".txt", ".md"):
            for line in lines(handle, warnings):
                match = re.match(r"^(?:[-*] )?(\d{4}-\d\d-\d\d(?:[T ]\d\d:\d\d(?::\d\d)?(?:Z|[-+]\d\d:\d\d)?)?)\s+(.+)", line)
                if match:
                    yield {"role": "user", "date": match[1], "text": match[2]}
                elif line == "user:":
                    warnings["undated"] += 1
        elif ext == ".json":
            if path.stat().st_size > 128 * MiB:
                warnings["oversize"] += 1
                return
            yield from unpack(json.load(handle))
        elif ext in (".jsonl", ".ndjson"):
            for line in lines(handle, warnings):
                try:
                    yield from unpack(json.loads(line))
                except (ValueError, RecursionError, TypeError, AttributeError):
                    warnings["malformed"] += 1
        else:
            warnings["unsupported"] += 1


SENSITIVE = re.compile(
    r"(?i)https?://\S+|[^\s@]+@[^\s@]+\.\w+|(?:[A-Z]:[\\/]|~/|/(?:Users|home|root|tmp|var|mnt)/)\S+|"
    r"(?:[\w.-]+/){2,}[\w./-]+|(?:password|secret|api[_ -]?key|bearer|token|密码|密钥)\s*[:=： ]+\s*\S+|"
    r"(?:gh[pousr]_|github_pat_|sk-|xox[baprs]-|AKIA)[\w.-]{6,}|"
    r"\+?\d[\d ()-]{7,}\d|[\w-]{32,}", re.ASCII)
CONTEXT = re.compile(r"^\s*(?:# AGENTS\.md|<environment_context|<permissions|<system|<task-notification|"
                     r"<local-command|<command-name|<user_instructions|<turn_aborted|<skill|<subagent|"
                     r"<INSTRUCTIONS>|This session is being continued|You are (?:ChatGPT|Codex)|"
                     r"### Available skills|## My request for Codex:\s*$)", re.I)


def clean(raw):
    if not raw or "PRIVATE KEY-----" in raw or "-----BEGIN " in raw:
        return ""
    query = re.search(r"<user_query>(.*?)</user_query>", raw, re.S)
    raw = query.group(1) if query else raw.split("## My request for Codex:")[-1]
    if CONTEXT.match(raw):
        return ""
    raw = re.sub(r"\x60{3}.*?(?:\x60{3}|$)", " […] ", raw, flags=re.S)
    raw = re.sub(r"[\x00-\x08\x0b-\x1f\u202a-\u202e\u2066-\u2069\ud800-\udfff]", "", raw)
    raw = " ".join(raw.split())[:4096]
    raw = SENSITIVE.sub("[…]", raw)
    if not re.search(r"\w", raw):
        return ""
    return raw[:219] + "…" if len(raw) > 220 else raw


def read(path, key, yr, tz, warnings):
    turns, shadow = [], []
    events = False
    try:
        for obj in objects(path, warnings):
            try:
                pulled = extract(obj, key)
                if not pulled:
                    continue
                stamp, raw, tag = pulled
                if tag == "event":
                    events = True
                if tag == "shadow" and events:
                    continue
                if not raw:
                    continue
                try:
                    dt = when(stamp, tz)
                except (ValueError, OverflowError, OSError):
                    warnings["undated"] += 1
                    continue
                if dt.year != yr:
                    continue
                excerpt = clean(raw)
                if excerpt:
                    date = dt.date().isoformat() if len(str(stamp)) == 10 and "-" in str(stamp) else dt.isoformat()
                    (shadow if tag == "shadow" else turns).append((date, excerpt))
            except (AttributeError, TypeError, ValueError, RecursionError):
                warnings["malformed"] += 1
    except (ValueError, TypeError, AttributeError, RecursionError):
        warnings["malformed"] += 1
    except OSError:
        warnings["unreadable"] += 1
    return turns if events else turns + shadow
