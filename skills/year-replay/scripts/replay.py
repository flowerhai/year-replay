#!/usr/bin/env python3
"""Year Replay • collect, edit, render. Python 3.9+."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime
import json
import os
from pathlib import Path
import re
import sys

from readers import SOURCES, roots, files, read, zone

from streams import backend, identify
from insights import PHRASES, Sessions, calendar, phrase_counts

HOME = Path(__file__).resolve().parents[1]
CLUE = re.compile(r"原来|终于|结果|居然|不对|算了|还是|又|只要|就行|改回|删|这次|其实|竟然|为什么|笑|啊|我爸|我妈|朋友|后来|成功|"
                  r"\b(?:actually|finally|again|turns out|instead|works|except|only|undo|revert|oops|just|dad|mom|why)\b", re.I)


def write(path, text, suffix):
    path = Path(path).expanduser()
    if path.suffix.lower() != suffix:
        raise ValueError("Expected " + suffix + " output")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        raise ValueError("Destination exists. Pick a new --out to protect earlier work.")
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(text)
    print(path.absolute())


def sample(rows, limit):
    """Spread picks over months and dates. Prefer reversals and short, vivid lines."""
    if len(rows) <= limit:
        return rows
    months = defaultdict(list)
    freq = Counter(t[1] for t in rows)
    for row in rows:
        months[row[0][:7]].append(row)
    seats = Counter()
    while sum(seats.values()) < limit:
        for month, group in months.items():
            if seats[month] < len(group) and sum(seats.values()) < limit:
                seats[month] += 1
    picks = []
    for month, group in months.items():
        n = seats[month]
        for i in range(n):
            window = group[i*len(group)//n:(i+1)*len(group)//n]
            def score(row):
                s = row[1]
                return (3 * (10 <= len(s) <= 160) + min(3, len(CLUE.findall(s)))
                        - 2 * ("[…]" in s) - min(3, freq[s] - 1) - 2 * (len(s) >= 220))
            picks.append(max(window, key=score))
    # Keep one occurrence of up to three real catchphrases in a large
    # selection. Replace within the same month to preserve month coverage.
    if limit >= 36:
        saved = set()
        for phrase, hits in freq.most_common():
            if hits < 2 or len(saved) == 3:
                break
            if len(phrase) > 32 or "[…]" in phrase:
                continue
            if not any(p[1] == phrase for p in picks):
                replacement = next(row for row in rows if row[1] == phrase)
                index = next((i for i,p in enumerate(picks)
                              if p[0][:7] == replacement[0][:7] and p[1] not in saved), None)
                if index is not None:
                    picks[index] = replacement
            saved.add(phrase)
    return sorted(picks, key=lambda row: row[0])


def collect(args):
    tz = zone(args.tz)
    yr = args.year or datetime.now(tz).year
    sources = [(key, root) for key in args.source for root in roots(key)]
    sources.extend(("export", Path(file).expanduser()) for file in args.input)
    if not sources:
        raise ValueError("Choose at least one --source or --input. Use discover to list installed sources.")
    if not 12 <= args.limit <= 1200:
        raise ValueError("--limit must be 12–1200.")
    paths, rows, warnings = set(), {}, Counter()
    sessions, coverage = Sessions(), {}
    blocked = {"missing_zstd", "damaged_archive", "unreadable", "oversize", "unsupported"}
    end = None
    if args.before:
        from readers import when
        end = when(args.before, tz)
    for key in dict.fromkeys(args.source):
        if not any(root.exists() for root in roots(key)):
            warnings["missing_source"] += 1
    for key, root in sources:
        if not root.exists() and key == "export":
            raise ValueError("An --input was not found.")
        report = coverage.setdefault(key, Counter())
        for path in files(key, root, warnings, args.include_deleted):
            if path.resolve() in paths:
                continue
            paths.add(path.resolve())
            report["found"] += 1
            if identify(path)[1]:
                report["compressed"] += 1
            messages, info = read(path, key, yr, tz, warnings, end)
            if "exclude" in info:
                report[info["exclude"]] += 1
                continue
            if messages:
                report["matched"] += 1
                if key == "codex" and root.name == "archived_sessions":
                    report["archived"] += 1
            for stamp, text in messages:
                rows[(stamp, text, SOURCES[key][0])] = None
            sessions.add(info, messages)
    for key, counters in coverage.items():
        print("%s: %d files (%d compressed), %d with dated entries in scope." %
              (key, counters["found"], counters["compressed"], counters["matched"]), file=sys.stderr)
        if not counters["found"] and key != "export":
            warnings["no_files"] += 1
    if warnings:
        print("Coverage warnings:", dict(warnings), file=sys.stderr)
        if warnings["missing_zstd"]:
            print("Zstandard required. Use Python 3.14+ with compression.zstd, install zstd on PATH, "
                  "or run python -m pip install backports.zstd in this environment.", file=sys.stderr)
        if warnings["openclaw_sqlite"]:
            print("OpenClaw SQLite detected. Supply a dated transcript export for DB-only history.", file=sys.stderr)
        if warnings["deleted_opt_in"]:
            print("Tombstoned transcripts excluded. Only use --include-deleted when explicitly requested.", file=sys.stderr)
        if not args.allow_partial and blocked.intersection(warnings.keys()):
            raise ValueError("Incomplete scan. Fix the reported inputs or use --allow-partial for a labeled partial replay.")
    if not rows:
        raise ValueError("No usable dated user entries for %s. Check the year, timezone and source. "
                         "Try a .txt with one YYYY-MM-DD memory per line." % yr)
    rows = sorted(rows, key=lambda row: (row[0][:10], row[0], row[2]))
    dates = Counter(t[0][:10] for t in rows)
    focus = [x.strip().casefold() for x in args.focus if x.strip()]
    pool = [row for row in rows if any(term in row[1].casefold() for term in focus)] if focus else rows
    if not pool:
        raise ValueError("No matching excerpts for --focus. Keep the original selection or try another phrase.")
    pool = [row for row in pool if row[1] != "[…]"]
    if not pool:
        raise ValueError("Only masked entries. Add dated memories with usable text.")
    picks = sample(pool, args.limit)
    repeats = Counter(text for _, text, _ in rows if len(text) <= 32 and "[…]" not in text)
    phrases = phrase_counts(rows)
    review = [] if args.review_out else None
    activity = calendar(rows)
    activity.update(sessions.summary(review))
    activity["maskedLinks"] = sum(text == "[…]" for _, text, _ in rows)
    if review is not None:
        write(args.review_out, json.dumps(review, ensure_ascii=False, indent=2), ".json")
    stats = {"year": yr, "tz": args.tz, "count": len(rows), "days": len(dates),
             "monthly": [sum(n for date, n in dates.items() if int(date[5:7]) == m) for m in range(1, 13)],
             "first": min(dates), "last": max(dates), "sources": dict(Counter(t[2] for t in rows)),
             "skipped": dict(warnings), "echoes": [pair[:2] for pair in phrases[:3]],
             "voice": phrases[:12], "activity": activity, "coverage": coverage}
    if end:
        stats["before"] = end.isoformat()
    return {"stats": stats, "picks": [{"id": "R%03d" % i, "date": t[:10], "time": t[11:19], "source": label, "text": text,
                                      **({"copies": repeats[text]} if repeats[text] > 1 else {})}
                                      for i, (t, text, label) in enumerate(picks, 1)]}


def quick(data, zh):
    """A quote-only cut for readers who don't want excerpts sent to a model."""
    stats, picks = data["stats"], data["picks"]
    n = min(5, len(picks))
    chosen = [picks[round(i*(len(picks)-1)/max(1, n-1))] for i in range(n)]
    tracks = []
    tags = ["开场白", "中途插播", "这一句", "翻个面", "收尾"] if zh else [
        "Opening line", "Interlude", "On the record", "Side B", "Last line"]
    for i, p in enumerate(chosen):
        tracks.append({"title": tags[-1 if i and i == n-1 else i], "body": p["text"], "refs": [p["id"]]})
    days = stats["days"]
    return {"title": ["那 %s 天，" % days, "你说了什么？"] if zh else
            ["In your", "own words."],
            "deck": "按日期抽出的几段原文。猜猜看，哪一句你今天还会再说一遍？" if zh else
            "A few lines in date order. Which one would you still write today?", "tracks": tracks}


def valid_line(value, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError("Missing or overlong line (max %d characters)." % limit)
    return value.strip()


def build(data, story, lang, demo=False, raw=False):
    stats = data["stats"]
    picks = {p["id"]: p for p in data["picks"]}
    if (not isinstance(story.get("title"), list) or len(story["title"]) != 2 or
            not isinstance(story.get("tracks"), list) or not 1 <= len(story["tracks"]) <= 6):
        raise ValueError("Use two title lines and 1–6 tracks.")
    doc = {"title": [valid_line(t, 32) for t in story["title"]],
           "deck": valid_line(story["deck"], 200), "tracks": [], "lang": lang,
           "demo": demo, "raw": raw}
    doc["stats"] = {k: stats[k] for k in ("year", "tz", "count", "days", "first", "last", "monthly", "sources", "skipped", "echoes")}
    for field in ("activity", "coverage", "voice", "before"):
        if field in stats:
            doc["stats"][field] = stats[field]
    if len(stats["monthly"]) != 12 or sum(stats["monthly"]) != stats["count"] or not picks:
        raise ValueError("Inconsistent evidence file.")
    if any(word not in PHRASES or not isinstance(n, int) or n < 2 or n > stats["count"]
           for word, n in stats["echoes"]):
        raise ValueError("Invalid phrase count.")
    voice = stats.get("voice", [])
    if any(word not in PHRASES or not isinstance(n, int) or not isinstance(exact, int)
           or not 0 <= exact <= n <= stats["count"] for word, n, exact in voice):
        raise ValueError("Invalid phrase statistics.")
    refrains = story.get("refrains", [])
    if not isinstance(refrains, list) or len(refrains) > 3:
        raise ValueError("Choose up to three repeated lines.")
    for ref in refrains:
        p = picks.get(ref, {})
        if not 2 <= p.get("copies", 0) <= stats["count"] or len(p["text"]) > 32:
            raise ValueError("Expected a short repeated line with a copies count.")
        doc.setdefault("refrains", []).append([p["text"], p["copies"]])
    for track in story["tracks"]:
        ids = track["refs"]
        if not isinstance(ids, list) or not 1 <= len(ids) <= 4 or len(set(ids)) != len(ids):
            raise ValueError("Each track needs 1–4 unique reference IDs.")
        quotes = []
        for ref in ids:
            if ref not in picks:
                raise ValueError("Unknown reference ID. Check picks in the evidence file.")
            p = picks[ref]
            if not p["date"].startswith(str(stats["year"]) + "-"):
                raise ValueError("Reference is outside the selected year.")
            quotes.append({k: p[k] for k in ("date", "time", "text", "source") if k in p})
        doc["tracks"].append({"title": valid_line(track["title"], 64),
                              "body": valid_line(track["body"], 360), "quotes": quotes})
    # Quotes and editorial text are always text nodes. Keep data inert even in script parsing.
    payload = json.dumps(doc, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return template().replace("__REPLAY_DATA__", payload)


def template():
    assets = HOME / "assets"
    html = (assets / "replay.html").read_text(encoding="utf-8")
    for slot, file in (("__CSS__", "style.css"), ("__TAPE__", "tape.js"), ("__PLAYER__", "player.js"), ("__EXTRA__", "extra.js")):
        html = html.replace(slot, (assets / file).read_text(encoding="utf-8"))
    return html


def load(file):
    return json.loads(Path(file).expanduser().read_text(encoding="utf-8-sig"))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="cmd", required=True)
    sub.add_parser("discover", help="Check standard folder presence only")
    for name in ("collect", "render", "quick"):
        parser = sub.add_parser(name)
        if name != "render":
            parser.add_argument("--year", type=int, help="Default: current local year")
            parser.add_argument("--tz", default="local", help="local, UTC, +08:00 or IANA zone")
            parser.add_argument("--before", help="Exclusive ISO date/time cutoff in the selected time zone")
            parser.add_argument("--allow-partial", action="store_true", help="Keep readable files if an archive fails")
            parser.add_argument("--include-deleted", action="store_true", help="Include archived .jsonl.deleted.* files with permission")
            parser.set_defaults(review_out=None)
            if name == "collect":
                parser.add_argument("--review-out", help="Optional private outcome audit JSON with short masked request/reply excerpts")
            parser.add_argument("--source", action="append", default=[], choices=sorted(set(SOURCES)-{"export"}))
            parser.add_argument("--input", action="append", default=[], help="Export file or dedicated directory")
            parser.add_argument("--focus", action="append", default=[], help="Only sample excerpts containing any of these literal strings. Does not filter stats.")
            parser.add_argument("--limit", type=int, default=96, help="Max excerpts, 12–1200 (default 96)")
        else:
            parser.add_argument("--evidence", required=True)
            parser.add_argument("--story", required=True)
            parser.add_argument("--demo", action="store_true", help="Mark fictional demo, including PNG")
        if name != "collect":
            parser.add_argument("--lang", choices=["zh", "en"], default="zh")
        parser.add_argument("--out", required=True)
    args = cli.parse_args()
    if args.cmd == "discover":
        print("zstd:", backend() or "not available")
        for key in SOURCES:
            if key != "export":
                print(key, "present" if any(p.is_dir() and not p.is_symlink() for p in roots(key)) else "-")
        return
    if args.cmd == "collect":
        data = collect(args)
        print("Entries: %d. Days: %d. Picks: %d." % (data["stats"]["count"], data["stats"]["days"], len(data["picks"])))
        write(args.out, json.dumps(data, indent=2, ensure_ascii=False), ".json")
    elif args.cmd == "quick":
        print("Private HTML contains unreviewed excerpts. Review locally and share only the previewed card.", file=sys.stderr)
        data = collect(args)
        write(args.out, build(data, quick(data, args.lang == "zh"), args.lang, raw=True), ".html")
    else:
        write(args.out, build(load(args.evidence), load(args.story), args.lang, args.demo), ".html")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, AttributeError, IndexError) as exc:
        print("Year Replay:", str(exc) if isinstance(exc, (ValueError, OSError)) else "Unexpected evidence/story structure.", file=sys.stderr)
        sys.exit(2)
