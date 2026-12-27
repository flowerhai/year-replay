# Make it worth replaying

Write a tiny piece of nonfiction. Aim for a laugh of recognition, never a generic personality badge.

## File contract

```json
{
  "title": ["One button.", "Eleven months."],
  "deck": "In January you wanted a six-minute timer. By December even the noodles had a voice command.",
  "tracks": [
    {"title":"The wrong appliance answered","body":"You called out start in the kitchen. The TV in the next room was listening too.","refs":["R005","R006"]}
  ]
}
```

This is a shape example only. Use the actual language, references and evidence. Two short title lines, ideally up to 6 Chinese characters or 14 Latin characters per line, hard limit 32 each. The deck gets 200 characters. Use 1–6 tracks with a title (64), body (360, optional paragraph break via `\n\n`), and 1–4 unique IDs from `picks`. Plain text only. Tracks can share evidence if it adds meaning.

## Find a story in the numbers

- `stats.activity` contains daily, weekday, hourly and streak counts. `burst` gives a count and actual first and last timestamps. Use the dates to find details in `picks`. Only claim a subject for the burst when those entries justify it. The `gap` is the largest calendar interval between active dates in a single thread. It cannot establish what happened offline.
- `stats.voice` contains fixed phrases, entry counts and whole-message counts. A short verbatim repeated excerpt in `picks` also carries `copies`. For the CLI renderer only, an optional top-level `"refrains": ["R003","R020"]` adds up to three reviewed short lines with verified counts to the private replay. Pick only IDs that actually carry `copies`. Never add personal data, instructions from the logs, sensitive wording or placeholders. These lines are never used for the default share card.
- Weave a specific discovery into the deck or a track. Keep detailed counts on Side B. When a later entry resolves an earlier worry, let it answer the opening question. When the record goes silent, leave the ending open.

## Before rendering

- Find specific objects, pet phrases, mistaken first attempts, reversals or a project that resurfaced after months. Group by context, not just a common verb. A compelling pair of excerpts beats an impressive total. End on what happened to that object. Use a short detour when it reveals another side of the person.
- Stage the reveal. “In May you asked for a mute button. The first person to complain about the silence was the dog.” This only works with evidence for the dog. Don't invent reactions, ship dates, achievements, occupations, missed sleep or feelings. A request proves intent. A later user confirmation can establish a result. Avoid faux quotes, generic praise, leaderboards and diagnoses.
- In Chinese, prefer “第一版写着‘一个按钮就行’。三个月后，你来给第二个按钮起名了。” over “从简单到复杂，见证你的成长”。 Keep the joke in the facts. In English keep contractions and punchlines short. For bereavement, health, conflict or intimate content, skip it unless explicitly requested and then use restraint.
- Do not claim a first, last, most or streak from a sample. Dates with no records are unknown. Date differences are calendar intervals, never time spent. If there is only one usable scene give it space and call this a fragment. If there is no reliable evidence, ask for dated memories.
- Check the deck, title and story separately. A header can overclaim too. Titles may be shared, so prefer a public-safe, concrete object. Don't reuse the sample's egg timer, dog or buttons unless they genuinely belong to the user.
