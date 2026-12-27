"""Use isolated synthetic histories. Never discover actual user sessions."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parents[1]
RUN = BASE / "skills/year-replay/scripts/replay.py"
STAMP = "2026-03-01T03:30:00Z"
MS = int(datetime(2026, 3, 1, tzinfo=timezone.utc).timestamp() * 1000)


def obj(text, role="user"):
    return {"timestamp": STAMP, "role": role, "content": [{"type": "text", "text": text}]}


def payload(html):
    return json.loads(re.search('<script type="application/json" id="data">(.*?)</script>', html).group(1))


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.env = dict(os.environ, HOME=str(self.root), USERPROFILE=str(self.root), PYTHONUTF8="1")
        for key in ["CODEX_HOME", "CLAUDE_CONFIG_DIR", "COPILOT_HOME", "OPENCLAW_STATE_DIR", "PI_CODING_AGENT_DIR"]:
            self.env.pop(key, None)

    def save(self, rel, body):
        dest = self.root / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(body if isinstance(body, str) else json.dumps(body, ensure_ascii=False), encoding="utf-8")
        return dest

    def cli(self, *args, fail=False):
        proc = subprocess.run([sys.executable, str(RUN), *args], env=self.env, cwd=self.root, capture_output=True,
                              text=True, encoding="utf-8")
        self.assertEqual(proc.returncode, 2 if fail else 0, proc.stderr)
        return proc

    def collect(self, *args):
        self.cli("collect", "--year", "2026", "--tz", "UTC", "--out", "picks.json", *args)
        return json.loads((self.root / "picks.json").read_text(encoding="utf-8"))

    def test_seven_sources(self):
        def dump(*msgs):
            return "\n".join(json.dumps(m) for m in msgs)
        event = {"type": "event_msg", "timestamp": STAMP, "payload": {"type": "user_message", "message": "A"}}
        shadow = {"type": "response_item", "timestamp": "2026-03-01T03:30:01Z", "payload": obj("A")}
        self.save(".codex/sessions/2026/03/x.jsonl", dump(shadow, event, event, shadow))
        self.save(".codex/archived_sessions/x.jsonl", dump({**shadow, "payload": obj("H")}))
        self.save(".claude/projects/p/a.jsonl", dump({"type": "user", "message": obj("B"), "timestamp": STAMP},
                                                    {**obj("X"), "isMeta": True}, obj("X", "assistant")))
        self.save(".claude/projects/p/subagents/a.jsonl", obj("X"))
        self.save(".cursor/projects/z/agent-transcripts/a/x.jsonl", dump(
            {"role": "user", "timestamp": STAMP, "message": {"content": [{"type": "text", "text": "ignored <user_query>C</user_query>"}]}},
            {"role": "user", "message": {"content": "X"}}))
        self.save(".gemini/tmp/a/chats/session-1.json", {"messages": [{"type": "user", "timestamp": STAMP, "content": [{"text": "D"}]}]})
        self.save(".copilot/session-state/z/events.jsonl", {"type": "user.message", "timestamp": STAMP, "data": {"content": "E"}})
        self.save(".openclaw/agents/p/sessions/d.jsonl", {"type": "message", "message": obj("F")})
        self.save(".pi/agent/sessions/d/e.jsonl", {"type": "message", "message": obj("G")})
        self.assertEqual(self.cli("discover").stdout.count("present"), 7)
        d = self.collect(*sum((["--source", k] for k in "codex claude cursor gemini copilot openclaw pi".split()), []))
        self.assertEqual(sorted(x["text"] for x in d["picks"]), list("ABCDEFGH"))
        self.assertEqual(len(d["stats"]["sources"]), 7)
        self.assertEqual(d["stats"]["skipped"], {"undated": 1})

    def test_imports(self):
        self.save("in/ai.json", [{"mapping": {
            k: {"message": {"author": {"role": role}, "content": {"parts": [k]}, "create_time": MS/1000}, "parent": parent}
            for k, role, parent in [("hi", "user", None), ("rejected", "user", None), ("answer", "assistant", "hi")]},
                                  "current_node": "answer"}])
        self.save("in/o.json", {"messages": [{"info": {"role": "user", "time": {"created": MS}},
                                              "parts": [{"type": "text", "text": "ok"},
                                                        {"type": "text", "text": "hidden", "synthetic": True}]}]})
        self.save("in/turns.ndjson", '{"timestamp":"2026-02-28","role":"user","content":"plan"}\n{broken\n')
        self.save("in/notes.md", "- 2026-01-01 过年好\n2025-02-28 Remove\n2026-02-29 Impossible\n")
        self.save("in/extra.json", [{"date": "2026-04-01", "text": "April"}])
        if os.name == "posix":
            self.save("private/x.json", obj("nope"))
            (self.root / "in/alias.json").symlink_to(self.root / "private/x.json")
        data = self.collect("--input", "in")
        self.assertEqual(sorted(x["text"] for x in data["picks"]), sorted(["过年好", "hi", "ok", "plan", "April"]))
        self.assertEqual(data["stats"]["skipped"], {"undated": 1, "malformed": 1})

    def test_year_and_redaction(self):
        self.save("test.json", [
            {**obj("hello foo@example.test sk-example123456 https://secret.invalid /home/bob/file"), "timestamp": "2025-12-31T17:00:00Z"},
            {**obj("omitted"), "timestamp": "2026-12-31T16:00:00Z"}, obj("# AGENTS.md instructions for x"), obj("-----BEGIN PRIVATE KEY-----")])
        d = self.collect("--input", "test.json", "--tz", "+08:00")
        self.assertEqual(d["stats"]["count"], 1)
        self.assertEqual(d["picks"][0]["date"], "2026-01-01")
        self.assertEqual(d["picks"][0]["text"], "hello […] […] […] […]")
        if os.name == "posix":
            self.assertEqual((self.root / "picks.json").stat().st_mode & 0o777, 0o600)

    def test_sampling_and_focus(self):
        self.save("all.txt", "\n".join(f"2026-{m:02}-01 just just adjust {n}" for m in range(1, 13) for n in range(42)))
        d = self.collect("--input", "all.txt", "--limit", "12")
        self.assertEqual(len({row["date"] for row in d["picks"]}), 12)
        self.assertEqual(d["stats"]["echoes"], [["just", 504]])
        self.cli("collect", "--year", "2026", "--tz", "UTC", "--input", "all.txt", "--focus", "adjust 40", "--out", "f.json")
        f = json.loads((self.root / "f.json").read_text())
        self.assertEqual(d["stats"], f["stats"])
        self.assertTrue(all(p["text"].endswith("40") for p in f["picks"]))

    def test_render_boundaries(self):
        self.save("a.txt", "2026-03-01 </script><img src=x onerror=alert(1)> just a quote\n2026-03-02 unselected")
        self.collect("--input", "a.txt")
        def render(ref, fail=False):
            self.save("story.json", {"title": ["One", "Two"], "deck": "intro",
                                     "tracks": [{"title": "Hi", "body": "Body", "refs": [ref]}]})
            return self.cli("render", "--evidence", "picks.json", "--story", "story.json", "--out", "out.html", fail=fail)
        render("R999", fail=True)
        render("R001")
        output = (self.root / "out.html").read_text(encoding="utf-8")
        self.assertNotIn("<img", output)
        self.assertNotIn("unselected", output)
        self.assertIn("</script>", payload(output)["tracks"][0]["quotes"][0]["text"])
        self.assertIn("exists", render("R001", fail=True).stderr)

    def test_no_data(self):
        self.save("a.json", [obj("not a user", "assistant")])
        self.cli("collect", "--out", "x.json", fail=True)
        self.cli("quick", "--input", "a.json", "--out", "x.html", fail=True)
        self.assertFalse((self.root / "x.html").exists())

    def test_quick(self):
        self.save("a.txt", "2026-01-01 hello")
        self.cli("quick", "--year", "2026", "--input", "a.txt", "--lang", "en", "--out", "x.html")
        doc = payload((self.root / "x.html").read_text(encoding="utf-8"))
        self.assertEqual(doc["lang"], "en")
        self.assertEqual(doc["tracks"][0]["body"], "hello")
        self.assertTrue(doc["raw"])

    def test_golden_demo(self):
        d = self.collect("--input", str(BASE / "examples/notes.txt"))
        self.assertEqual(d["stats"]["echoes"][0], ["就行", 8])
        self.cli("render", "--evidence", "picks.json", "--story", str(BASE / "examples/story.json"), "--out", "d.html", "--demo")
        self.assertEqual((self.root / "d.html").read_text(encoding="utf-8"), (BASE / "examples/replay.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
