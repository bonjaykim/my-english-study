---
name: video-to-lesson
description: Turn English subtitles from a YouTube, TED or other online video into a bilingual study lesson (cleaned English transcript, full Korean translation, key expressions) with an English/Korean title, topic and CEFR level, saved as data/video/<id>.json for the My English Study site. Use when the user shares a video URL or subtitle file and asks for 영상 자막 학습, 영어 학습 자료, 유튜브/TED로 영어 공부, or similar.
---

# Video subtitles → English lesson (GPT: Codex / ChatGPT)

Create one lesson from a real video's English subtitles. The learner is a Korean
system software engineer (B2–C1) who studies with English text, a faithful Korean
translation, and reusable expressions.

## Inputs

- Required: a video URL (YouTube, TED, or another site yt-dlp supports), a subtitle
  file (`.vtt`, `.srt`, `.json3`), or a transcript pasted by the user.
- Optional: time range, level, topic, publish date (default: today in Asia/Seoul).

## Workflow

Copy this checklist and tick items as you go:

```
- [ ] 1. Extract subtitles
- [ ] 2. Choose range (≤ ~3,500 words)
- [ ] 3. Clean English text
- [ ] 4. Classify (topic, level, tags) and title
- [ ] 5. Segment + full Korean translation
- [ ] 6. Key expressions
- [ ] 7. Write JSON and validate until OK
- [ ] 8. Report (and preview if asked)
```

### 1. Extract subtitles

Run from the repository root:

```bash
python scripts/fetch_subtitles.py "<URL>"                       # whole video
python scripts/fetch_subtitles.py "<URL>" --start 3:10 --end 15:00
python scripts/fetch_subtitles.py --file talk.vtt --url "<URL>" --title "<Video title>"
```

- If `yt_dlp` is missing: `pip install -r requirements-video.txt`.
- Output: `.local/subtitles/<platform>-<slug>.md` (timestamped paragraphs; read this)
  and `.json` (metadata and raw cues). The first lines list title, speaker, duration,
  `captions: manual|auto`, and word count.
- On failure (no English captions, HTTP 403/429, bot check, private video): first try
  `pip install -U yt-dlp`. If YouTube asks to sign in, ask the user before rerunning
  with `--cookies-from-browser chrome` (or `edge`, `firefox`). Otherwise ask the user for a subtitle file or pasted transcript
  and use `--file`. **Never write a transcript from memory or invent missing parts.**

### 2. Choose the range

Target 600–3,500 English words. If the transcript is longer (roughly > 25 minutes),
do not silently abridge: propose the most useful 12–20 minute part with timestamps
and ask the user, then rerun with `--start/--end`.

### 3. Clean the English

- Auto captions (`captions: auto`) have no punctuation: restore sentence boundaries,
  punctuation, capitalization and obvious recognition errors from context.
- Remove stutters and fillers ("uh", "um", "that that"). Keep the speaker's wording;
  never paraphrase, summarize or add content.
- Use straight ASCII quotes and apostrophes (`'`, `"`) consistently.

### 4. Classify and title

| topic | 분류 | Use for |
| --- | --- | --- |
| `tech` | 기술·AI | software, AI, gadgets, future tech |
| `science` | 과학·자연 | research, space, environment, nature |
| `business` | 비즈니스·경제 | startups, management, economics, money |
| `career` | 커리어·리더십 | work, leadership, teamwork, communication |
| `psychology` | 심리·자기계발 | habits, motivation, emotions, self-growth |
| `health` | 건강·라이프 | body, mind, sleep, food, lifestyle |
| `society` | 사회·문화 | social issues, history, culture, art |
| `education` | 교육·학습 | learning, language, teaching |

- `level`: `B1`, `B2`, `C1` or `C2` from speech rate, vocabulary and sentence complexity.
- `tags`: 3–6 short lowercase English keywords (speaker or event name allowed).
- `subject`: English learning title in Title Case, ≤ 100 chars, matching
  `[A-Za-z0-9][A-Za-z0-9 ,()&'?!.:-]*`. Usually the talk title without channel
  suffixes such as `| TED`; no `|`, `"`, `/` or emoji.
- `title_ko`: natural Korean title (not a stiff literal translation).
- `summary_ko`: 1–3 sentences on what the speaker argues and what the learner practices.

### 5. Segment and translate

- 3–12 segments split by meaning, typically 1–3 minutes / 150–450 words each,
  covering the chosen range without gaps.
- `start`: `mm:ss` (or `h:mm:ss`) of the paragraph where the segment begins.
- `title_en` / `title_ko`: short headings.
- `en`: the cleaned transcript text of that part.
- `ko`: full, faithful, natural Korean translation of every sentence — never a summary.
  Proper nouns may stay in English.

### 6. Key expressions (8–20, aim for 12–15)

Pick reusable phrasal verbs, collocations, idioms, discourse markers and sentence
frames useful for B2–C1 speaking; skip rare jargon.

- `phrase`: appears verbatim (case-insensitive) in some segment `en`.
- `meaning_ko`: Korean meaning. `usage_ko`: when to use it and its nuance.
- `example`: one sentence copied character-for-character from a segment `en`
  that contains the phrase.
- `example_ko`: Korean translation of the example.
- `practice`: a new English sentence for the learner's work or daily life.

### 7. Write and validate

Save `data/video/<YYYY-MM-DD>-<slug>.json`; `slug` is 2–6 lowercase hyphenated words
from `subject`; `id` equals the filename stem. Never overwrite an existing file.

```bash
python scripts/check_lessons.py data/video/<id>.json
```

Fix every `FAIL` and rerun until `OK`. Typical causes: the example is not an exact
copy (quote style, trimmed words), or the phrase changed inflection.

### 8. Report

Tell the user the title (EN/KO), topic, level, word count, expression count and file
path. Preview when asked: `python scripts/build.py` then `python -m http.server 8000`
and open `http://localhost:8000/video/<id>.html`.
Do not commit or push unless asked: a push to `main` publishes the site publicly.
When publishing a full transcript, remind the user once that subtitles and
translations remain the creator's copyright (TED: CC BY-NC-ND); the page always
links the source, and a shorter range lowers the risk.

## JSON schema

```json
{
  "id": "2026-12-13-inside-the-mind-of-a-master-procrastinator",
  "date": "2026-12-13",
  "category": "video",
  "topic": "psychology",
  "level": "B2",
  "subject": "Inside the Mind of a Master Procrastinator",
  "title_ko": "미루기 달인의 머릿속",
  "summary_ko": "Tim Urban이 자신의 경험으로 미루는 습관의 원리를 설명합니다.",
  "tags": ["procrastination", "habits", "ted"],
  "source": {
    "platform": "youtube",
    "url": "https://www.youtube.com/watch?v=arj7oStGLkU",
    "title": "Inside the mind of a master procrastinator | Tim Urban | TED",
    "speaker": "Tim Urban",
    "duration": "14:03",
    "captions": "manual"
  },
  "segments": [
    {"start": "00:12", "title_en": "Writing Papers in College", "title_ko": "대학 시절의 논문 쓰기",
     "en": "So in college, I was a government major, ...", "ko": "대학에서 저는 정치학 전공이었고, ..."}
  ],
  "expressions": [
    {"phrase": "spread the work out", "meaning_ko": "일을 나눠서 하다", "usage_ko": "일정을 분산할 때",
     "example": "Now, when a normal student writes a paper, they might spread the work out a little like this.",
     "example_ko": "보통 학생은 작업을 이렇게 나눠서 할 겁니다.",
     "practice": "Let's spread the work out over the next two sprints."}
  ]
}
```

`source.platform` is `youtube`, `ted` or `other`; copy `title`, `speaker`, `duration`
and `captions` from the extracted transcript header.

## GPT-specific notes

- **Completeness first**: the `ko` field must translate every sentence. If the output
  would be too long for one response, write the JSON in several steps (for example,
  segments 1–4, then 5–8) instead of shortening the translation or transcript.
- **Codex (CLI / IDE)**: run the commands in the repository shell. The default sandbox
  may block network access, so `fetch_subtitles.py` can fail with a connection error;
  approve the command with network access when prompted, or ask the user to run it
  and continue from the `.md` file in `.local/subtitles/`.
- **ChatGPT (web, projects, scheduled tasks)**: the Python sandbox cannot download
  video subtitles. Ask the user for the `.md` from `fetch_subtitles.py`, a `.vtt/.srt`
  file, or a pasted transcript. Return the finished JSON as a file. Commit it to
  `data/video/<id>.json` through the GitHub connector only when the user explicitly
  asks, and say that a push to `main` publishes it.
