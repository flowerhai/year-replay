# Year Replay ⏩

**你今年说过几回「一个按钮就行」？**

一月，只想写个六分半的煮蛋计时器。八月，嫌天天喊口令太傻，把语音删了。十月，爸爸对着锅喊了三遍「白煮蛋」。你又想把语音加回来。

Year Replay 把这一年和 AI 的对话做成一盘能翻面的磁带。点开一段故事，可以翻回当时写下的几句话。完整回放是一个离线 HTML，想发给朋友时，单独导出一张 PNG。

[▶ 在线玩一遍](https://flowerhai.github.io/year-replay/) · [免安装制作器](https://flowerhai.github.io/year-replay/make.html) · [English](#english)

[![虚构示例，煮个蛋，改了一年。Year Replay 交互回放首页](docs/cover.jpg)](https://flowerhai.github.io/year-replay/)

## 先猜，再翻到 B 面

- 你最爱几点找 AI？哪一句话原封不动发了好几次？回放会拿你的记录出几道题。只有一个答案领先时才出题。
- 日历可以切换发言、对话和有记录的 Codex 用量。点进某一天，能跳到当天入选的故事。再看一眼发言最密的十分钟、最长连击、隔了多久才又聊起同一段对话。
- 有原生会话时，会按最后一轮回复粗分交付、部分交付、受阻、中断、问答和结果不明。一个项目可以聊很多次，次数不能当成验收过的项目数。
- 分享时能自己挑主题。完整故事和逐字复读的私人原话留在本地回放，卡片只从统计和固定词表里挑内容。私人标题由你勾选加入。

## 装进你的 AI 工具

在项目目录运行下面的命令，选择要使用的工具。安装器需要可用的 Node.js 和 npx。脚本需要 Python 3.9+。如果历史里有 `.zst`，还需要下面列出的一种解压方式。

```sh
npx skills add flowerhai/year-replay --skill year-replay
```

也可以[下载 ZIP](https://github.com/flowerhai/year-replay/archive/refs/heads/main.zip)，把整个 [skills/year-replay](skills/year-replay) 目录放进工具的技能目录。重新打开会话，告诉它你愿意用哪些记录。例如在 Codex 里输入这句话。

> 用 $year-replay 看看我今年在 Codex 里干了哪些有意思的事。找一件我反复改过的小东西，翻翻它后来怎么样了。可以读脱敏摘录。给我一份中文 HTML。

Claude Code 可试 `/year-replay`。其他支持 Agent Skills 的工具可以直接点名技能。没有技能入口但能读文件、执行命令的助手，可以让它跟随 [SKILL.md](skills/year-replay/SKILL.md)。

**只想体验一下？** 打开 [make.html](https://flowerhai.github.io/year-replay/make.html)，在浏览器中打开，点「填入虚构样例」，再下载回放。重新打开制作器，贴自己的几条回忆就能做一盘。每行用 `YYYY-MM-DD` 开头，也可以写 `2026-02-10 07:03 今天又把蛋煮老了。` 只有日期的行只参与按天统计。制作器不会读取磁盘历史。可以只用原文，也可以用页面内的提示让你惯用的 AI 写故事。

## 它能读到什么

能安装技能和能读到历史，是两件事。你可以在一个工具里回顾另外几个工具的记录。版本、权限和本地保留设置都会影响覆盖范围。

| 数据来自 | 可用入口 |
| --- | --- |
| Codex、Claude Code | 本地会话 JSONL，含 Codex 归档 |
| Cursor | 带时间的 agent transcripts。部分版本缺日期，可改用带日期的笔记 |
| Gemini CLI、Copilot CLI、OpenClaw、Pi | 对应用户目录里可识别的带日期会话 |
| OpenCode、ChatGPT | 指定兼容的会话 JSON 导出，ChatGPT 读取当前分支 |
| 其他助手、个人笔记 | 日期加文字、JSON 或 JSONL，或使用免安装制作器 |

[格式、路径和限制](skills/year-replay/references/inputs.md) · [故事写作和引用规则](skills/year-replay/references/story.md) · [Agent Skills 规范](https://agentskills.io/specification) · [安装器](https://github.com/vercel-labs/skills)

### 别漏了压缩记录

七个本地读取器和文件导入都识别 `.zst`、`.zstd`、`.gz`、`.gzip`、`.xz`、`.bz2`。支持带重置、备份和数字后缀的 JSONL。已删除的 OpenClaw 存档默认排除。ZIP 请先取出需要的会话文件。

运行下方 `discover` 检查 Zstandard 支持。可用自带 `compression.zstd` 的 Python 3.14+、装有 `backports.zstd` 的 Python 环境，或 PATH 上的 `zstd` 命令。缺少解压支持、文件损坏或超过大小上限时，默认停止并给出提示。确实只想看能读的部分，再加 `--allow-partial`。回放底部会显示文件数、压缩数、命中数和跳过项。

## 哪些内容会离开电脑

- 本地脚本不发网络请求，生成的 HTML 不需要服务器。故事模式会把筛选后的摘录交给你正在使用的模型，该模型可能在云端运行。正则遮盖不能保证去掉人名、密钥或机密。请仅选择允许使用的材料。
- 不希望模型读到对话时，在本地终端运行下方 `quick`。它按日期挑选最多五段原文，不调用模型。原文未经人工检查。
- 回放 HTML 和工作目录里的 JSON 都属于私人文件。分享卡默认只用统计、预设短语和项目地址。只有勾选后才会带上你的标题，分享前请看预览。没有自动发布。
- 只统计给定年份内可辨认的用户记录。相同来源、时间和处理后的摘录合并。日期缺失会跳过。空白月份不代表当时没用 AI。记录条数不能换算成使用时长。故事采样默认最多 96 条，可用 `--focus` 追一条线索。

## English

Turn your AI conversations into a private, offline HTML mixtape. Side A plays back specific stories with dated excerpts. Side B quizzes you, then reveals your most active hours, days, bursts and repeated phrases. Native threads also get tentative outcome counts. Codex counters include cached input and do not estimate billing or work time. Export a separate 1600 × 1000 PNG to share. The example above is fictional.

Install with `npx skills add flowerhai/year-replay --skill year-replay`, then try this request.

> Use year-replay to make an English recap of this year's Claude Code and Codex chats. Look for a tiny request that kept getting bigger. You may read masked excerpts. Give me the HTML file.

Requires Python 3.9+ for the skill runner. No extra API key is needed. All seven native readers and imports support gzip, bzip2, xz and Zstandard. For `.zst` or `.zstd`, use Python 3.14+ with `compression.zstd`, `backports.zstd` or the `zstd` CLI. Unreadable archives stop collection unless you explicitly request a marked partial report with `--allow-partial`. [Open the portable maker](https://flowerhai.github.io/year-replay/make.html) for any browser with JavaScript, including setups without Python. Select English, add dated lines and download the HTML. For an offline copy of the maker, use the download button in the [demo](https://flowerhai.github.io/year-replay/) or open make.html in the repository ZIP. For an authored story, the optional section accepts JSON from your preferred AI.

Installation does not guarantee access to chat history. See [supported formats and limits](skills/year-replay/references/inputs.md). Story mode uses your current agent, which may process excerpts remotely. Redaction is best effort. Keep the HTML and working files private. The default card uses aggregate data and a fixed phrase list. Always check the preview.

### Local CLI

From this repository, choose a new output path. Windows users can substitute `py -3` for `python3`.

```sh
python3 skills/year-replay/scripts/replay.py discover
python3 skills/year-replay/scripts/replay.py quick --source codex --source claude --lang en --out ~/my-replay.html
```

Use `--input /path/to/notes.txt` instead of a source, `--year 2026` for a specific year, `--tz +08:00` for a fixed time zone, or `--lang zh` for Chinese. To reproduce the fictional demo using the supplied story, run both commands.

```sh
python3 skills/year-replay/scripts/replay.py collect --year 2026 --tz UTC --input examples/notes.txt --out .replay/demo.json
python3 skills/year-replay/scripts/replay.py render --evidence .replay/demo.json --story examples/story.json --lang zh --demo --out .replay/demo.html
```

### Checks

```sh
python3 -m unittest discover -s tests -v
python3 tools/build_portable.py
python3 tools/build_pages.py
# Optional browser checks require Playwright and Chrome.
node tests/browser.cjs examples/replay.html .replay/check
node tests/portable.cjs .replay/portable
```

Tests use synthetic fixtures, including compressed and damaged archives, counter resets, repeated phrases, outcome signals, missing dates, mixed sources, duplicate Codex records, year boundaries, malicious markup and offline downloads. They do not exercise every client version or read your history. Please use fictional or redacted fixtures in bug reports.
