"""Synthetic histories only. Keep host overrides out of every discovery test."""
import bz2
import gzip
import json
import lzma
import sys
import unittest
from collections import Counter
from unittest.mock import patch
import test_replay as base

sys.path.insert(0, str(base.RUN.parent))
import streams
from readers import read, zone
from insights import classify, calendar


def zstandard(data):
    # Single-segment Zstandard frames, each holding one uncompressed raw block.
    return b"".join(b"\x28\xb5\x2f\xfd\x20" + bytes([len(chunk)]) +
                    (len(chunk)*8+1).to_bytes(3, "little") + chunk
                    for i in range(0, len(data), 200) for chunk in [data[i:i+200]])


def lines(*values):
    return "\n".join(map(json.dumps, values)).encode()


def event(kind, stamp=base.STAMP, **data):
    return {"type":"event_msg", "timestamp":stamp, "payload":{"type":kind, **data}}


class History(unittest.TestCase):
    setUp = base.Tests.setUp
    save = base.Tests.save
    collect = base.Tests.collect
    cli = base.Tests.cli

    def blob(self, path, data):
        p = self.save(path, "")
        p.write_bytes(data)
        return p

    def test_all_adapters(self):
        def packed(rel, row, pack=gzip.compress):
            self.blob(rel, pack(lines(row)))
        packed(".codex/archived_sessions/y/a.jsonl.gz", event("user_message", message="A"))
        packed(".claude/projects/a/b.jsonl.bz2", {"type":"user","message":base.obj("B")}, bz2.compress)
        packed(".cursor/projects/p/agent-transcripts/c.jsonl.xz",base.obj("C"), lzma.compress)
        packed(".gemini/tmp/p/chats/session-2.json.gz",{"messages":[base.obj("D")]})
        packed(".copilot/session-state/p/events.jsonl.1.gz",{"type":"user.message","timestamp":base.STAMP,"data":{"content":"E"}})
        packed(".openclaw/agents/p/sessions/old.jsonl.reset.2026-06-22T01-02-03Z.gz",{"message":base.obj("F")})
        packed(".pi/agent/sessions/m/g.jsonl.gzip",{"message":base.obj("G")})
        packed(".claude/projects/a/more/subagents/x.jsonl.gz",base.obj("X"))
        packed(".openclaw/agents/p/sessions/x.jsonl.deleted.2026.4.xz",base.obj("X"), lzma.compress)
        flags=sum((["--source",k] for k in "codex claude cursor gemini copilot openclaw pi".split()),[])
        data=self.collect(*flags)
        self.assertEqual(sorted(r["text"] for r in data["picks"]), list("ABCDEFG"))
        self.assertEqual(data["stats"]["activity"]["threads"],7)
        self.assertTrue(all(c["compressed"]==1 for c in data["stats"]["coverage"].values()))
        self.assertEqual(data["stats"]["skipped"],{"deleted_opt_in":1})
        self.cli("collect","--year","2026","--source","openclaw","--include-deleted","--out","x.json")
        self.assertEqual(json.loads((self.root/"x.json").read_text())["stats"]["count"],2)

    @unittest.skipUnless(streams.backend(),"needs Zstandard backend")
    def test_zstd_archives_and_duplicate(self):
        data=lines({"type":"session_meta","payload":{"id":"private-key","cwd":"/tmp/private"}},
                   event("user_message",message="first"),
                   {"type":"response_item","timestamp":base.STAMP,"payload":base.obj("first")},
                   {"type":"response_item","timestamp":"2026-03-01T03:31:00.3Z","payload":base.obj("another")})
        self.blob(".codex/sessions/abc.jsonl.zst", zstandard(data))
        self.blob(".codex/sessions/abc.jsonl",data)
        self.blob(".codex/archived_sessions/extra.jsonl.zstd", zstandard(lines(base.obj("archived"))))
        doc=self.collect("--source","codex")
        self.assertEqual(doc["stats"]["count"],3)
        self.assertEqual(doc["stats"]["activity"]["threads"],2)
        self.assertEqual(doc["stats"]["coverage"]["codex"]["archived"],1)
        self.assertNotIn("private",json.dumps(doc))
        bad=self.blob("bad.jsonl.zst",zstandard(data)[:-3])
        warnings=Counter()
        self.assertEqual(read(bad,"codex",2026,zone("UTC"),warnings)[0],[])
        self.assertEqual(warnings,{"damaged_archive":1})

    def test_no_backend_or_damaged_file(self):
        f=self.blob("log.jsonl.zst",zstandard(lines(base.obj("hi"))))
        warnings=Counter()
        with patch.object(streams,"zstd",None),patch.object(streams.shutil,"which",return_value=None):
            self.assertEqual(read(f,"codex",2026,zone("UTC"),warnings)[0],[])
        self.assertEqual(warnings,{"missing_zstd":1})
        self.blob("in/bad.jsonl.gz",gzip.compress(lines(base.obj("untrusted"))+b"\n")[:-3])
        self.save("in/notes.md","2026-01-01 okay")
        args=("quick","--year","2026","--input","in","--out","out.html")
        self.assertIn("damaged_archive",self.cli(*args,fail=True).stderr)
        self.assertFalse((self.root/"out.html").exists())
        self.cli(*args,"--allow-partial")
        result=base.payload((self.root/"out.html").read_text(encoding="utf-8"))
        self.assertEqual(result["stats"]["skipped"],{"damaged_archive":1})
        self.assertEqual(result["stats"]["count"],1)

    def test_mixed_exports(self):
        chat={"mapping":{"id":{"message":{"author":{"role":"user"},"content":{"parts":["chat"]},"create_time":base.MS/1000}}},"current_node":"id"}
        opencode={"info":{"role":"user","time":{"created":base.MS}},"parts":[{"type":"text","text":"opencode"}]}
        self.blob("in/a.json.gz",gzip.compress(lines([chat])))
        self.blob("in/a.ndjson.bz2",bz2.compress(lines(opencode)))
        self.blob("in/x.txt.xz",lzma.compress(b"2026-03-02 08:13 hi\n2026-03-03 bye\n"))
        d=self.collect("--input","in")
        self.assertEqual(sorted(r["text"] for r in d["picks"]),["bye","chat","hi","opencode"])
        a=d["stats"]["activity"]
        self.assertEqual(a["threads"],0)
        self.assertEqual(sum(a["hours"]),3)
        self.assertEqual(a["streak"],[3,"2026-03-01","2026-03-03"])

    def test_tokens_filtering_and_privacy(self):
        def token(total,last):
            return event("token_count", info={"total_token_usage":{"total_tokens":total,"cached_input_tokens":total//2},"last_token_usage":{"total_tokens":last,"cached_input_tokens":last//2}})
        def usage(uid,n):
            return {"type":"token_usage_record","timestamp":base.STAMP,"payload":{"response_id":uid,"usage":{"total_tokens":n}}}
        root=".codex/sessions/"
        self.blob(root+"a.jsonl",lines(event("user_message",message="继续"),token(40,30),token(40,30),
            token(120,80),usage("r1",20),token(10,10),event("user_message",message="<heartbeat>hidden"),
            event("user_message",message="https://example.test/private"),
            event("task_complete",last_agent_message="已完成。hidden assistant reply"),
            event("user_message","2026-05-01T00:00:00Z",message="excluded")))
        self.blob(root+"b.jsonl",lines(base.obj("继续下一步"),usage("r2",50),usage("r2",50),event("turn_aborted")))
        for path,meta in (("x",{"source":"exec"}),("y",{"source":{"subagent":{}}})):
            self.blob(root+path+".jsonl",lines({"type":"session_meta","payload":meta},base.obj("bot")))
        self.save(root+"auto.jsonl",base.obj("Automation: ignore"))
        d=self.collect("--source","codex","--before","2026-05-01")
        a=d["stats"]["activity"]
        self.assertEqual(a["tokens"],{"2026-03-01":170})
        self.assertEqual([a["cacheHits"], a["cacheMeasured"]],[60,120])
        self.assertEqual(a["outcomes"],{"done":1,"stopped":1})
        self.assertEqual(d["stats"]["count"],3)
        self.assertEqual(d["stats"]["voice"],[["继续",2,1]])
        self.assertNotIn("hidden",json.dumps(d))
        self.assertNotIn("example.test",json.dumps(d))

    def test_repeated_lines(self):
        self.save("in.txt","2026-02-01 keep going\n2026-02-02 keep going\n2026-02-02 sun")
        d=self.collect("--input","in.txt")
        self.assertEqual(d["picks"][0]["copies"],2)
        self.assertEqual(d["stats"]["voice"],[["keep going",2,2]])
        self.assertEqual(sum(d["stats"]["activity"]["hours"]),0)
        story={"title":["Tiny","test"],"deck":"Short","refrains":["R003"],"tracks":[{"title":"One","body":"Two","refs":["R001"]}]}
        self.save("story.json",story)
        args=("render","--evidence","picks.json","--story","story.json","--out","final.html")
        self.cli(*args,fail=True)
        self.save("story.json",dict(story,refrains=["R001"]))
        self.cli(*args)
        self.assertEqual(base.payload((self.root/"final.html").read_text(encoding="utf-8"))["refrains"],[["keep going",2]])

    def test_window_and_classification(self):
        a=calendar([("2026-03-01T"+t+"+00:00","x","Import") for t in ("00:00:00","00:09:59","00:10:00")])
        self.assertEqual(a["burst"][0],2)
        for line,expected in [("I will try.","unknown"),("已修复。","done"),("已改好，但未验证。","partial"),
                              ("尚未完成","open"),("Not done.","open"),("已写完，字数卡在范围内。","done"),("已修好，避免卡在加载中。","done"),("I fixed it. Tests failed.","partial")]:
            self.assertEqual(classify(("1","fix"),("2","reply",line)),expected)
        self.assertEqual(classify(("1","为什么"),("2","reply","explaining")),"talk")
        self.assertEqual(classify(("3","fix"),("2","reply","done.")),"unknown")

    def test_bigger_than_old_line_limit(self):
        data={"type":"response_item","timestamp":base.STAMP,
              "payload":{"role":"user","content":[{"type":"input_image","data":"a"*(8*1024**2)},{"type":"input_text","text":"big"}]}}
        self.blob("big.jsonl.gz",gzip.compress(lines(data,base.obj("next"))))
        self.assertEqual(self.collect("--input","big.jsonl.gz")["stats"]["count"],2)
