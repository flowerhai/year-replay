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

PHRASES = ("就行", "先别", "还是", "能不能", "再改", "帮我", "有点", "算了", "终于", "不要", "要不", "继续", "重来", "actually", "one more", "can we", "wait", "just", "please", "finally", "try again", "revert", "instead")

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
    return picks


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
    for key, root in sources:
        if not root.exists() and key == "export":
            raise ValueError("An --input was not found.")
        if root.is_symlink():
            warnings["symlink"] += 1
            continue
        count = 0
        for path in files(key, root):
            if path.resolve() in paths:
                continue
            paths.add(path.resolve())
            count += 1
            for date, text in read(path, key, yr, tz, warnings):
                rows[(date, text, SOURCES[key][0])] = None
        if count:
            print("%s: %d files" % (key, count), file=sys.stderr)
    if warnings:
        print("Skipped:", dict(warnings), file=sys.stderr)
    if not rows:
        raise ValueError("No usable dated user entries for %s. Check the year, timezone and source. "
                         "Try a .txt with one YYYY-MM-DD memory per line." % yr)
    rows = sorted(rows, key=lambda row: (row[0][:10], row[0], row[2]))
    dates = Counter(t[0][:10] for t in rows)
    focus = [x.strip().casefold() for x in args.focus if x.strip()]
    pool = [row for row in rows if any(term in row[1].casefold() for term in focus)] if focus else rows
    if not pool:
        raise ValueError("No matching excerpts for --focus. Keep the original selection or try another phrase.")
    picks = sample(pool, args.limit)
    echoes = Counter(phrase for phrase in PHRASES for _, excerpt, _ in rows
                     if (phrase in excerpt if not phrase.isascii() else
                         re.search(r"\b" + phrase + r"\b", excerpt, re.I)))
    stats = {"year": yr, "tz": args.tz, "count": len(rows), "days": len(dates),
             "monthly": [sum(n for date, n in dates.items() if int(date[5:7]) == m) for m in range(1, 13)],
             "first": min(dates), "last": max(dates), "sources": dict(Counter(t[2] for t in rows)),
             "skipped": dict(warnings), "echoes": [[word, n] for word, n in echoes.most_common(3) if n > 1]}
    return {"stats": stats, "picks": [{"id": "R%03d" % i, "date": t[:10], "source": label, "text": text}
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
    if len(stats["monthly"]) != 12 or sum(stats["monthly"]) != stats["count"] or not picks:
        raise ValueError("Inconsistent evidence file.")
    if any(word not in PHRASES or not isinstance(n, int) or n < 2 or n > stats["count"]
           for word, n in stats["echoes"]):
        raise ValueError("Invalid phrase count.")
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
            quotes.append({k: p[k] for k in ("date", "text", "source")})
        doc["tracks"].append({"title": valid_line(track["title"], 64),
                              "body": valid_line(track["body"], 360), "quotes": quotes})
    # Quotes and editorial text are always text nodes. Keep data inert even in script parsing.
    payload = json.dumps(doc, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return template().replace("__REPLAY_DATA__", payload)


def template():
    assets = HOME / "assets"
    html = (assets / "replay.html").read_text(encoding="utf-8")
    for slot, file in (("__CSS__", "style.css"), ("__TAPE__", "tape.js"), ("__PLAYER__", "player.js")):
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
