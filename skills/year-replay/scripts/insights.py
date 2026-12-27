"""Private local statistics. Never serialize session keys, paths or assistant text to HTML."""
import re
from collections import Counter
from datetime import date, datetime
from readers import clean

PHRASES = (
    "就行", "先别", "还是", "能不能", "再改", "帮我", "有点", "算了", "终于", "不要", "要不",
    "继续", "重来", "我觉得", "我想要", "不行", "不够", "搞一下", "试一下", "再看看", "优化",
    "打磨", "完成", "有没有", "下一章", "再来", "可以", "好像", "不太", "你先", "要不然",
    "actually", "one more", "can we", "wait", "just", "please", "finally", "try again",
    "revert", "instead", "keep going", "could you", "let's", "fix", "looks good", "thanks",
)

# A final answer, successful tool call, or normal end-of-turn alone is not
# evidence of delivery. Negative/partial statements take precedence.
OPEN = re.compile(
    r"(?<!包括)未能(?=完成|通过|运行|部署|提交|写入|连接|执行|验证|解决|生成|打开|创建|成功|安装|修复)|尚未(?=确认|上线|部署|通过|完成|测试|生成|解决|验证|发布|执行|运行|提交|修复)|未生成|未做完|未实现|未部署|未发布|未测试|未运行|没有(?!生成\s*(?:git diff|差异))(?:完成|解决|通过(?=测试|检查|审核|验证|编译|验收|校验|[，。！\s]|$)|跑通|修好|做完|生成|验证|测试|执行|发布|部署)|还没(?:有)?(?:完成|解决|通过|跑通|修好|做好)|没能|未完成|无法(?:继续|完成|执行|验证|运行|读取|访问|直接|连接|生成|安装|打开)|"
    r"未通过|未解决|未验证|还不能|还需要你|暂未|还没做完|还没跑|还没测|没跑测试|未实际|仍(?:然)?(?:无法|失败|有问题)|(?:目前|还|仍然|现在|我|任务|步骤)卡在|被阻塞|未跑|还差|只完成了|暂时不能|需要你(?:先|确认|提供|手动)|"
    r"\b(?:unable to|not (?:yet )?(?:completed?|done|finished|verified|tested|implemented|fixed|deployed|shipped|pushed|updated|saved|created)|"
    r"couldn.t|didn.t (?:run|finish|verify|complete|deploy)|did not (?:run|finish|verify|complete|deploy)|no tests? (?:were )?run|can.t (?:finish|complete|access|run)|still (?:failing|blocked)|blocked by|incomplete|tests? failed|remaining work)\b", re.I)
DONE = re.compile(
    r"已(?:经)?(?:继续|全面|重新|帮你|续写|强制)?(?:加上|替换|写完|写进|优化|改成|建好|完善|落盘|移除|删除|准备完成|改回|做完|增加|新增|补充|重做|检查完|重启成功)|"
    r"(?:写好|改好|剪好|做好|修好|写完|修|改|重做|做|改回)了(?:一版|。|，|：|$)|(?:已把|已经把).{1,24}(?:改成|写入|放在|移到|对齐|落好)|"
    r"(?:已经?|现已)(?:经|为你|成功|全部|按[^\n。]{1,18}?)?(?:完成|修复|修好|做好|改好|解决|交付|更新|实现|生成|写入|整理|保存|创建|部署|发布|推送|提交|导出|补齐|添加|接入|上线|落地|打包|调整|安装|重写|改完|处理|配置|跑通)|"
    r"(?:修复|完成|实现|更新|交付|保存|生成|部署|修好|改好|做好|写完|做完|改完|处理完|上传|推送|提交|整理好|解决|搞定)了|"
    r"(?:修改|发布|准备|制作|整理|配置|安装|部署|任务|导出|全部|测试|验证)(?:已)?(?:完成|通过)|"
    r"(?:^|[\n。])(?:已完成|搞定|完成)[。！!，\n]|"
    r"\b(?:implemented|shipped|delivered|exported|deployed|pushed|saved|updated|created|fixed|committed|"
    r"completed|tests? pass(?:ed)?|done(?=[.!]|$))\b", re.I)
QUESTION = re.compile(r"(?:为什么|是什么|吗[？?。]?$|怎么样|什么意思|怎么理解|怎么用|讨论下|讨论一下|先探讨|"
                      r"有什么|你觉得|聊聊|解释一下|^(?:why|what|how|explain|who|where)\b)", re.I)
ASK = re.compile(r"帮我|修改|修复|生成|完成|实现|开发|写一|做一|部署|安装|创建|更新|提交|执行|\b(?:fix|write|implement|build|create|make|install)\b", re.I)


def plain_reply(text):
    text = re.sub(r"\x60{3}.*?(?:\x60{3}|$)", "", text, flags=re.S)
    text = re.sub(r"\]\([^)]*\)", "]", text)
    # Hypothetical troubleshooting steps in a delivered draft describe
    # possible future problems, not necessarily the state of the task.
    text = re.sub(r"(?:如果|假如|若是|\bif\b)[^，。,.!\n]{1,80}[，,]", "", text, flags=re.I)
    return text.replace("**", "").strip()


def classify(last, end):
    if not end or end[0] < last[0]:
        return "unknown"
    if end[1] == "stopped":
        return "stopped"
    answer = plain_reply(end[2])
    if QUESTION.search(last[1]) and not ASK.search(last[1]):
        return "talk"
    if OPEN.search(answer):
        return "partial" if DONE.search(OPEN.sub(" ", answer)) else "open"
    if DONE.search(answer):
        return "done"
    return "unknown"


def phrase_counts(rows):
    texts = [r[1].casefold() for r in rows]
    counts = {}
    for phrase in PHRASES:
        matcher = re.compile(r"\b" + re.escape(phrase) + r"\b").search if phrase.isascii() else None
        hits = [s for s in texts if (matcher(s) if matcher else phrase in s)]
        if len(hits) > 1:
            exact = sum(s.strip() == phrase for s in hits)
            counts[phrase] = [len(hits), exact]
    return sorted([[k, *v] for k, v in counts.items()], key=lambda x: -x[1])


def calendar(rows):
    daily, hours, weekdays = Counter(), [0]*24, [0]*7
    times = []
    for stamp, _, _ in rows:
        day = stamp[:10]
        daily[day] += 1
        weekdays[date.fromisoformat(day).weekday()] += 1
        if len(stamp) > 10:
            dt = datetime.fromisoformat(stamp)
            hours[dt.hour] += 1
            times.append(dt)
    streak, longest, previous = [], [], None
    for d in sorted(daily):
        ordinal = date.fromisoformat(d).toordinal()
        if ordinal-1 != previous:
            streak = []
        streak.append(d)
        if len(streak) > len(longest):
            longest = streak[:]
        previous = ordinal
    # Half-open sliding window, based on elapsed time even across DST.
    times.sort(key=lambda d: d.timestamp())
    left, burst = 0, None
    for right, dt in enumerate(times):
        while dt.timestamp() - times[left].timestamp() >= 600:
            left += 1
        if not burst or right-left+1 > burst[0]:
            burst = [right-left+1, times[left].isoformat(), dt.isoformat()]
    return {"daily": dict(sorted(daily.items())), "hours": hours, "week": weekdays,
            "streak": [len(longest), longest[0], longest[-1]], "burst": burst}


class Sessions:
    def __init__(self):
        self.items = {}

    def add(self, info, messages):
        if not messages or info["origin"] == "export":
            return
        item = self.items.setdefault(info["sid"], {"rows": set(), "reply": None, "usage": {},
                                                    "folder": info.get("folder")})
        item["rows"].update(messages)
        item["usage"].update(info["usage"])
        if info["reply"] and (not item["reply"] or info["reply"][0] >= item["reply"][0]):
            item["reply"] = info["reply"]

    def summary(self, review=None):
        counts, by_date, tokens = Counter(), Counter(), Counter()
        starts = Counter()
        cached, known = 0, 0
        folders, longest, gap, metered = set(), 0, None, 0
        threads = sorted(self.items.values(), key=lambda x: min(x["rows"]))
        for i, item in enumerate(threads, 1):
            rows = sorted(item["rows"])
            dates = sorted(set(row[0][:10] for row in rows))
            by_date.update(dates)
            starts[dates[0]] += 1
            if item["folder"]:
                folders.add(item["folder"])
            if item["usage"]:
                metered += 1
            for (ts, _), (n, hits) in item["usage"].items():
                tokens[ts[:10]] += n
                if isinstance(hits, int) and 0 <= hits <= n:
                    cached += hits
                    known += n
            for start, end in zip(dates, dates[1:]):
                dist = (date.fromisoformat(end)-date.fromisoformat(start)).days
                if not gap or dist > gap[0]:
                    gap = [dist, start, end]
            longest = max(longest, len(rows))
            result = classify(rows[-1], item["reply"])
            counts[result] += 1
            if review is not None:
                answer = item["reply"]
                issue = ""
                if result in ("partial", "open"):
                    text = plain_reply(answer[2])
                    mark = OPEN.search(text)
                    issue = clean(text[max(0,mark.start()-20):mark.end()+25])
                review.append({"flag": issue, "id": i, "start": rows[0][0], "end": rows[-1][0],
                               "turns": len(rows), "result": result,
                               "request": rows[-1][1][:85],
                               "last_reply": clean(answer[2])[:140] if answer and answer[0]>=rows[-1][0] else ""})
        return {"threads": len(threads), "outcomes": dict(counts), "sessionsByDate": dict(sorted(by_date.items())),
                "starts": dict(sorted(starts.items())), "folders": len(folders), "longest": longest,
                "gap": gap, "tokens": dict(sorted(tokens.items())), "metered": metered,
                "cacheHits": cached, "cacheMeasured": known}
