"""Rebuild the no-install entry point using the same template as the skill."""
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "skills/year-replay/scripts"))
from replay import template, PHRASES  # noqa: E402


def inert(value):
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


data = {
    "template": template(),
    "phrases": PHRASES,
    "notes": (root / "examples/notes.txt").read_text(encoding="utf-8"),
    "story": json.loads((root / "examples/story.json").read_text(encoding="utf-8"))
}
page = (root / "tools/maker.html").read_text(encoding="utf-8")
(root / "make.html").write_text(page.replace("__BUNDLE__", inert(data)), encoding="utf-8")
