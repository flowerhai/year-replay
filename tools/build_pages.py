"""Publish only static, fictional demo assets in docs/."""
from pathlib import Path
from shutil import copyfile
import json
import re

root = Path(__file__).resolve().parents[1]
docs = root / "docs"
html = (root / "examples/replay.html").read_text(encoding="utf-8")
data = json.loads(re.search('<script type="application/json" id="data">(.*?)</script>', html).group(1))
assert data["demo"] and data["title"] == ["煮个蛋，", "改了一年。"]
assert all(q["text"] in (root / "examples/notes.txt").read_text(encoding="utf-8")
           for track in data["tracks"] for q in track["quotes"])

html = html.replace('<title>Year Replay</title>', '''<title>煮个蛋，改了一年。 · Year Replay</title>
<meta name="description" content="从 AI 对话里，找回你这一年做过的趣事。点开这盘虚构样带，试试你的年度回放。">
<meta property="og:type" content="website">
<meta property="og:title" content="煮个蛋，改了一年。 · Year Replay">
<meta property="og:description" content="一月，一个按钮就行。十二月，连煮面都得先喊白煮蛋。翻翻这盘 AI 年度样带。">
<meta property="og:image" content="https://flowerhai.github.io/year-replay/cover.jpg">
<meta name="twitter:card" content="summary_large_image">''')
html = html.replace('</style>', '''
.bar{gap:15px}.bar a{font-size:15px;font-weight:bold}#join{padding:12px 20px}
#startHere{line-height:1.7}#startHere p{margin:10px 0 16px}
#startHere code{display:block;padding:14px;background:white;border-radius:9px;overflow-wrap:anywhere;font-size:14px;user-select:all}
#startHere a{font-weight:700;text-decoration:underline;text-underline-offset:4px;color:#183cb5}
#startHere h4{margin:24px 0 10px}#startHere hr{border:0;border-top:1px solid #c3c1b8;margin:22px 0}
.makeNow{background:#d33a12}
@media(max-width:580px){.bar>a{display:none}#join{font-size:13px;padding:10px 14px}.bar{gap:0}}
</style>''')
html = html.replace('<div class="bar">','''<div class="bar"><a href="https://github.com/flowerhai/year-replay">GitHub ↗</a>
<button class="ink makeNow" id="join">做我的回放 ↗</button>''')
html = html.replace('<button class="ink" id="share">', '<button class="ink" id="share" style="display:none">')
html = html.replace('<span id="stamp" class="mono">','<span id="stamp" hidden class="mono">')
html = html.replace('</main>', '''<button class="ink makeNow" id="endJoin">做我的回放 ↗</button>
</main>
<dialog id="startHere" aria-labelledby="installTitle">
 <div class="heading"><h3 id="installTitle">做一盘自己的磁带</h3><button id="done" aria-label="关闭">×</button></div>
 <h4>把 Skill 装进常用的 AI 工具</h4>
 <code>npx skills add flowerhai/year-replay --skill year-replay</code>
 <p>在项目目录运行，安装后告诉它「用 year-replay 翻翻我今年的 Codex 记录，找一件反复改过的小事，做成中文 HTML。」把 Codex 换成你选的来源。</p>
 <p>需要 Python 3.9+。读取 .zst 需要 zstd 支持。故事模式会把摘录交给当前模型。<a href="https://github.com/flowerhai/year-replay">支持的来源与隐私说明 ↗</a></p>
 <hr>
 <h4>只想用几条回忆试试？</h4>
 <p>制作器只处理你粘贴的内容。每行用日期开头，生成后下载 HTML，就能在本机回放或保存卡片。</p>
 <a href="./make.html">打开免安装制作器 ↗</a>　<a href="./make.html" download="year-replay-maker.html">下载离线版 ↓</a>
</dialog>
<script>
const startHere=document.getElementById('startHere');
for(const id of ['join','endJoin'])document.getElementById(id).onclick=()=>startHere.showModal();
document.getElementById('done').onclick=()=>startHere.close()
</script>''')
(docs / "index.html").write_text(html, encoding="utf-8")
copyfile(root / "make.html", docs / "make.html")
