"""Local transcripts -> dated user text. No network or external dependencies."""
import fnmatch
import json
from collections import Counter
from streams import ArchiveError, MissingZstd, identify, opened, TEXT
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
    for agent, variable, folder in (("copilot", "COPILOT_HOME", "session-state"),
                                    ("openclaw", "OPENCLAW_STATE_DIR", "agents"),
                                    ("pi", "PI_CODING_AGENT_DIR", "sessions")):
        if agent == key and os.environ.get(variable):
            return [Path(os.environ[variable]).expanduser() / folder]
    return [Path.home() / part for part in SOURCES[key][1]]


def files(key, base, warnings, include_deleted=False):
    if base.is_symlink():
        warnings["symlink"] += 1
        return
    if base.is_file():
        if identify(base)[2] and not include_deleted:
            warnings["deleted_opt_in"] += 1
            return
        yield base
        return
    if not base.is_dir():
        return

    def problem(_):
        warnings["unreadable"] += 1

    # Walk once. Match the inner transcript name, after dropping rotation and
    # compression suffixes. Keep the project/file scope of each adapter.
    for directory, children, names in os.walk(base, onerror=problem, followlinks=False):
        here = Path(directory)
        parts = here.relative_to(base).parts
        children[:] = sorted(n for n in children
                             if not n.startswith(".") and n not in ("node_modules", "subagents")
                             and not (here/n).is_symlink())
        if key == "openclaw" and "openclaw-agent.sqlite" in names:
            warnings["openclaw_sqlite"] += 1
        for filename in sorted(names):
            path = here / filename
            if filename.startswith(".") or not path.is_file() or path.is_symlink():
                continue
            inner, _, deleted = identify(path)
            ext = Path(inner).suffix.lower()
            if ext not in TEXT:
                if re.search(r"\.(?:jsonl|ndjson|json|txt|md)\.[^.]+$", inner, re.I) and not inner.endswith(".lock"):
                    warnings["unknown_suffix"] += 1
                continue
            if not any(fnmatch.fnmatchcase(inner.lower(), pat.rsplit("/", 1)[-1])
                       for pat in SOURCES[key][2]):
                continue
            if key == "claude" and len(parts) != 1:
                continue
            if key == "cursor" and parts[1:2] != ("agent-transcripts",):
                continue
            if key == "gemini" and parts[1:] != ("chats",):
                continue
            if key == "copilot" and len(parts) != 1:
                continue
            if key == "openclaw" and parts[1:] != ("sessions",):
                continue
            if deleted and not include_deleted:
                warnings["deleted_opt_in"] += 1
                continue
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
    # Python 3.9 only accepts three or six fractional digits.
    value = re.sub(r"(\d\d:\d\d:\d\d)\.(\d+)", lambda m: m[1]+"."+(m[2]+"000000")[:6], value)
    day = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if not day.tzinfo:
        day = day.replace(tzinfo=tz)
    return day.astimezone(tz)


def content(data):
    if isinstance(data, str):
        return data
    if isinstance(data, dict):
        if data.get("type") not in (None, "text", "input_text", "output_text") or data.get("synthetic") or data.get("ignored"):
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
    # A large tool result or embedded image should not hide later messages.
    while True:
        data = handle.readline(8 * MiB)
        if not data:
            return
        if len(data) == 8 * MiB and not data.endswith(b"\n"):
            # Skip oversized non-message Codex records without materializing
            # the base64 payload. Preserve large user turns up to 128 MiB.
            irrelevant = re.match(
                rb'^\s*\{\s*"timestamp"\s*:\s*"[^"]+"\s*,\s*"type"\s*:\s*"response_item"'
                rb'\s*,\s*"payload"\s*:\s*\{\s*"type"\s*:\s*"(?:function_call_output|custom_tool_call_output|reasoning)"',
                data[:512])
            if irrelevant:
                while data and not data.endswith(b"\n"):
                    data = handle.readline(MiB)
                continue
            data += handle.readline(120 * MiB)
            if len(data) == 128 * MiB and not data.endswith(b"\n"):
                while data and not data.endswith(b"\n"):
                    data = handle.readline(MiB)
                warnings["oversize"] += 1
                continue
        if data.strip():
            yield data.decode("utf-8-sig", errors="replace").strip()


def objects(path, warnings):
    with opened(path) as (handle, ext):
        if ext in (".txt", ".md"):
            for line in lines(handle, warnings):
                match = re.match(r"^(?:[-*] )?(\d{4}-\d\d-\d\d(?:[T ]\d\d:\d\d(?::\d\d)?(?:Z|[-+]\d\d:\d\d)?)?)\s+(.+)", line)
                if match:
                    yield {"role": "user", "date": match[1], "text": match[2]}
                elif line == "user:":
                    warnings["undated"] += 1
        elif ext == ".json":
            data = handle.read(128 * MiB + 1)
            if len(data) > 128 * MiB:
                warnings["oversize"] += 1
                return
            yield from unpack(json.loads(data))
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
                     r"<(?:codex_internal_context|heartbeat|goal_context|recommended_plugins|external_codex_apps_open_page|"
                     r"send_user_message_question_reply|app-context|collaboration)\b|Warning: apply_patch was requested|"
                     r"Automation(?: ID)?:|<INSTRUCTIONS>|This session is being continued|You are (?:ChatGPT|Codex)|"
                     r"### Available skills|## My request for Codex:\s*$)", re.I)


def clean(raw):
    if not raw or "PRIVATE KEY-----" in raw or "-----BEGIN " in raw:
        return ""
    raw = re.sub(r"(?s)^\s*<(in-app-browser-context|environment_context|app-context)>.*?</\1>\s*", "", raw)
    query = re.search(r"<user_query>(.*?)</user_query>", raw, re.S)
    raw = query.group(1) if query else raw.split("## My request for Codex:")[-1]
    if CONTEXT.match(raw):
        return ""
    raw = re.sub(r"\x60{3}.*?(?:\x60{3}|$)", " […] ", raw, flags=re.S)
    raw = re.sub(r"[\x00-\x08\x0b-\x1f\u202a-\u202e\u2066-\u2069\ud800-\udfff]", "", raw)
    raw = " ".join(raw.split())[:4096]
    raw = re.sub(r"(?i)(?:api[_ -]?key|password|token|密钥|密码|账号|凭证)\s*(?:[:=：]|为|是)\s*\S+", "[…]", raw)
    has_link = bool(re.search(r"https?://", raw, re.I))
    raw = SENSITIVE.sub("[…]", raw)
    if has_link and not re.search(r"\w", raw):
        return "[…]"  # count a link-only turn, never quote its URL
    if not re.search(r"\w", raw):
        return ""
    return raw[:219] + "…" if len(raw) > 220 else raw


def final_text(obj):
    """Inspect only final replies or explicit interruptions, never tool output."""
    kind = obj.get("type")
    p = obj.get("payload") or {}
    if any(obj.get(field) for field in ("isMeta", "isSidechain", "isSynthetic", "isCompactSummary")):
        return
    if kind == "event_msg":
        if p.get("type") in ("turn_aborted", "task_failed"):
            return "stopped", ""
        if p.get("type") == "task_complete" and p.get("last_agent_message"):
            return "reply", content(p["last_agent_message"])
    elif kind == "response_item":
        if p.get("role") == "assistant" and p.get("phase") not in ("commentary", "analysis"):
            return "reply", content(p.get("content"))
    elif kind == "assistant.message":
        return "reply", content((obj.get("data") or {}).get("content"))
    elif kind in ("assistant", "gemini", "message", None):
        msg = obj.get("message")
        msg = msg if isinstance(msg, dict) else obj
        if (msg.get("role") or obj.get("role") or kind) in ("assistant", "gemini"):
            if msg.get("stopReason") in ("error", "aborted"):
                return "stopped", ""
            blocks = msg.get("content")
            if msg.get("tool_calls") or msg.get("stop_reason") in ("tool_use", "tool_calls"):
                return
            if isinstance(blocks, list) and any(isinstance(c, dict) and c.get("type") in
                                                ("tool_use", "toolCall", "functionCall") for c in blocks):
                return
            return "reply", content(blocks)


def parse(path, key, yr, tz, warnings, end=None):
    turns, shadows, events = [], [], set()
    # Logical session keys never cross the serialization boundary.
    inner, _, _ = identify(path)
    info = dict(sid=(key, path.parent, inner), folder=None, reply=None, usage={}, origin=key)
    previous, prev_cache = None, None
    excluded = None
    for obj in objects(path, warnings):
        if excluded:
            continue
        try:
            kind = obj.get("type")
            if kind == "session_meta":
                meta = obj.get("payload") or {}
                source = meta.get("source")
                if (meta.get("thread_source") == "subagent" or meta.get("agent_path") or
                        isinstance(source, dict) and "subagent" in source):
                    excluded = "subagent"
                elif source == "exec":
                    excluded = "exec"
                if meta.get("id") or meta.get("session_id"):
                    info["sid"] = key, str(meta.get("id") or meta.get("session_id"))
                info["folder"] = meta.get("cwd") if isinstance(meta.get("cwd"), str) else None
                continue
            if kind == "session" and obj.get("id"):
                info["sid"] = key, str(obj["id"])
            if kind == "event_msg" and (obj.get("payload") or {}).get("type") == "token_count":
                # Repeated snapshots are common. Never sum the cumulative counters
                # or count a simultaneous token_usage_record a second time.
                numbers = obj["payload"].get("info") or {}
                cumulative = numbers.get("total_token_usage") or {}
                latest = numbers.get("last_token_usage") or {}
                total, cache = cumulative.get("total_tokens"), cumulative.get("cached_input_tokens")
                if not isinstance(total, int) or total < 0:
                    continue
                if previous is not None and total >= previous:
                    change = total - previous
                    hits = cache - prev_cache if isinstance(cache, int) and isinstance(prev_cache, int) else None
                else:
                    change, hits = latest.get("total_tokens"), latest.get("cached_input_tokens")
                previous, prev_cache = total, cache
                if isinstance(change, int) and 0 < change <= total:
                    dt = when(obj["timestamp"], tz)
                    if dt.year == yr and (end is None or dt < end):
                        info["usage"][dt.isoformat(), total] = change, hits
                continue
            if kind == "token_usage_record":
                payload = obj.get("payload") or {}
                usage = (payload.get("usage") or {}).get("total_tokens")
                uid = payload.get("response_id") or obj.get("timestamp")
                if isinstance(usage, int) and usage > 0 and uid:
                    dt = when(obj["timestamp"], tz)
                    if dt.year == yr and (end is None or dt < end):
                        hits = payload["usage"].get("cached_input_tokens")
                        info.setdefault("per_call", {})[str(uid)] = (dt.isoformat(), (usage, hits))
                continue
            pulled = extract(obj, key)
            if not pulled:
                result = final_text(obj)
                if result and (result[1] or result[0] == "stopped"):
                    stamp = obj.get("timestamp") or obj.get("date") or (obj.get("message") or {}).get("timestamp")
                    if not stamp:
                        continue
                    dt = when(stamp, tz)
                    if dt.year == yr and (end is None or dt < end):
                        info["reply"] = (dt.isoformat(), result[0], result[1][:6000])
                continue
            stamp, raw, tag = pulled
            if not raw:
                continue
            if raw.lstrip().startswith(("Automation:", "Automation ID:")) and not turns and not shadows:
                excluded = "automation"
                continue
            try:
                dt = when(stamp, tz)
            except (ValueError, OverflowError, OSError):
                warnings["undated"] += 1
                continue
            if dt.year != yr or end is not None and dt >= end:
                continue
            excerpt = clean(raw)
            if not excerpt:
                continue
            date = dt.date().isoformat() if len(str(stamp)) == 10 and "-" in str(stamp) else dt.isoformat()
            if tag == "shadow":
                shadows.append((date, excerpt))
            else:
                if tag == "event":
                    events.add(excerpt)
                turns.append((date, excerpt))
        except (AttributeError, TypeError, ValueError, RecursionError, KeyError, OverflowError, OSError):
            warnings["malformed"] += 1
    if excluded:
        return [], {"exclude": excluded}
    # Some writers switch formats within a session. Match redundant messages
    # locally so a single event does not erase all shadow-only history.
    if events:
        from collections import defaultdict
        times = defaultdict(list)
        for date, text in turns:
            if text in events:
                times[text].append(datetime.fromisoformat(date).timestamp())
        shadows = [(d, t) for d, t in shadows if not any(
            abs(datetime.fromisoformat(d).timestamp() - stamp) <= 10 for stamp in times.get(t, ()))]
    if not info["usage"]:
        info["usage"] = {(ts, uid): n for uid, (ts, n) in info.get("per_call", {}).items()}
    return turns + shadows, info


def read(path, key, yr, tz, warnings, end=None):
    try:
        local = Counter()
        result = parse(path, key, yr, tz, local, end)
        warnings.update(local)
        return result
    except MissingZstd:
        warnings["missing_zstd"] += 1
    except ArchiveError:
        warnings["damaged_archive"] += 1
    except (ValueError, TypeError, AttributeError, RecursionError):
        warnings["malformed"] += 1
    except OSError:
        warnings["unreadable"] += 1
    return [], {"exclude": "failed"}
