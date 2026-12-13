"""Fetch English subtitles from YouTube, TED or another yt-dlp site into a study transcript.

Usage:
  python scripts/fetch_subtitles.py URL [--start 3:10] [--end 15:00]
  python scripts/fetch_subtitles.py --file talk.vtt --url URL --title "Talk title"

Writes .local/subtitles/<slug>.json (metadata, cues, paragraphs) and <slug>.md
(timestamped paragraphs for reading). Requires `pip install -r requirements-video.txt`
only for URL mode; --file mode uses the standard library.
"""
from pathlib import Path
from html import unescape
from urllib.parse import urljoin
import argparse
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
FORMAT_ORDER = ('json3', 'vtt', 'srt')
SOUND_TAG = re.compile(r'\[[^\]]*\]|\((?:applause|laughter|music|cheers|audience[^)]*|video[^)]*|sound[^)]*)\)', re.I)


def seconds(value):
    if value is None:
        return None
    parts = [float(p) for p in str(value).replace(',', '.').split(':')]
    total = 0.0
    for part in parts:
        total = total * 60 + part
    return total


def clock(value):
    value = int(value)
    h, rest = divmod(value, 3600)
    m, s = divmod(rest, 60)
    return f'{h}:{m:02d}:{s:02d}' if h else f'{m:02d}:{s:02d}'


def clean(text):
    text = unescape(re.sub(r'<[^>]+>', '', text))
    text = SOUND_TAG.sub(' ', text)
    return re.sub(r'\s+', ' ', text).strip()


def parse_json3(raw):
    cues = []
    for event in json.loads(raw).get('events', []):
        text = clean(''.join(seg.get('utf8', '') for seg in event.get('segs') or []))
        if text:
            cues.append({'start': event.get('tStartMs', 0) / 1000, 'text': text})
    return cues


def parse_timed_text(raw):
    """Parse WebVTT or SRT; drop the rolling duplicate lines of auto captions."""
    cues, previous = [], []
    for block in re.split(r'\n\s*\n', raw.replace('\r\n', '\n')):
        lines = block.strip().split('\n')
        timing = next((i for i, line in enumerate(lines) if '-->' in line), None)
        if timing is None:
            continue
        start = seconds(lines[timing].split('-->')[0].strip())
        texts = [clean(line) for line in lines[timing + 1:]]
        texts = [t for t in texts if t]
        fresh = [t for t in texts if t not in previous]
        if texts:
            previous = texts
        if fresh:
            cues.append({'start': start, 'text': ' '.join(fresh)})
    return cues


def parse(raw, ext):
    return parse_json3(raw) if ext == 'json3' else parse_timed_text(raw)


def pick_track(info, lang):
    """Prefer human captions; among auto captions prefer the original-language track."""
    for kind, tracks in (('manual', info.get('subtitles') or {}), ('auto', info.get('automatic_captions') or {})):
        keys = [k for k in tracks if k == lang or k.startswith(lang + '-')]
        keys.sort(key=lambda k: (k != f'{lang}-orig', k != lang, k))
        for key in keys:
            formats = {f.get('ext'): f for f in tracks[key] if f.get('url')}
            for ext in FORMAT_ORDER:
                if ext in formats and 'tlang=' not in formats[ext]['url']:
                    return kind, key, ext, formats[ext]['url']
    return None


def from_url(url, lang, browser=None):
    try:
        import yt_dlp
    except ImportError:
        sys.exit('yt-dlp is not installed. Run: pip install -r requirements-video.txt')
    options = {'quiet': True, 'no_warnings': True, 'skip_download': True}
    if browser:
        options['cookiesfrombrowser'] = (browser,)
    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(url, download=False)
        track = pick_track(info, lang)
        if not track:
            available = sorted({*(info.get('subtitles') or {}), *(info.get('automatic_captions') or {})})
            sys.exit(f'No {lang} subtitles found. Available: {", ".join(available[:30]) or "none"}.\n'
                     'Download a .vtt/.srt manually and rerun with --file.')
        kind, key, ext, track_url = track
        raw = ydl.urlopen(track_url).read().decode('utf-8')
        if raw.lstrip().startswith('#EXTM3U'):
            # TED serves captions as an HLS playlist of VTT chunks with absolute timestamps.
            chunks = [urljoin(track_url, line.strip()) for line in raw.splitlines() if line.strip() and not line.startswith('#')]
            cues = [c for chunk in chunks for c in parse(ydl.urlopen(chunk).read().decode('utf-8'), ext)]
            unique = {(round(c['start'], 2), c['text']): c for c in cues}
            cues = sorted(unique.values(), key=lambda c: c['start'])
        else:
            cues = parse(raw, ext)
    source = {
        'platform': {'youtube': 'youtube', 'tedtalk': 'ted', 'ted': 'ted'}.get(info.get('extractor_key', '').lower(), 'other'),
        'url': info.get('webpage_url') or url,
        'id': info.get('id'),
        'title': info.get('title'),
        'speaker': info.get('creator') or info.get('artist') or info.get('uploader') or info.get('channel'),
        'channel': info.get('channel') or info.get('uploader'),
        'upload_date': info.get('upload_date'),
        'duration': clock(info['duration']) if info.get('duration') else None,
        'captions': kind,
        'caption_lang': key,
    }
    return source, cues


def paragraphs(cues, span):
    """Group cues into ~span-second paragraphs, preferring sentence boundaries."""
    result, current = [], None
    for cue in cues:
        if current:
            elapsed = cue['start'] - current['start']
            ends_sentence = re.search(r'[.!?]["”’)]?$', current['text'])
            if elapsed >= span * 2 or (elapsed >= span and ends_sentence):
                result.append(current)
                current = None
        if current is None:
            current = {'start': cue['start'], 'text': cue['text']}
        else:
            current['text'] += ' ' + cue['text']
    if current:
        result.append(current)
    return result


def slugify(text):
    return re.sub(r'[^a-z0-9]+', '-', (text or 'subtitle').lower()).strip('-')[:60] or 'subtitle'


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('url', nargs='?', help='YouTube, TED or other yt-dlp supported video URL')
    parser.add_argument('--file', help='local .vtt, .srt or .json3 subtitle file instead of downloading')
    parser.add_argument('--url', dest='source_url', help='original video URL when using --file')
    parser.add_argument('--title', help='video title when using --file')
    parser.add_argument('--lang', default='en')
    parser.add_argument('--start', help='keep cues from this time (seconds, mm:ss or h:mm:ss)')
    parser.add_argument('--end', help='keep cues before this time')
    parser.add_argument('--cookies-from-browser', metavar='BROWSER', help='use login cookies (chrome, edge, firefox) when YouTube asks to sign in')
    parser.add_argument('--paragraph-seconds', type=float, default=30)
    parser.add_argument('--out-dir', default=str(ROOT / '.local/subtitles'))
    args = parser.parse_args()
    if bool(args.url) == bool(args.file):
        parser.error('give either a URL or --file')

    if args.file:
        path = Path(args.file)
        ext = 'json3' if path.suffix.lower() in ('.json', '.json3') else path.suffix.lower().lstrip('.')
        source = {'platform': 'ted' if 'ted.com' in (args.source_url or '') else 'youtube' if 'youtu' in (args.source_url or '') else 'other',
                  'url': args.source_url, 'id': path.stem, 'title': args.title or path.stem, 'captions': 'file'}
        cues = parse(path.read_text(encoding='utf-8-sig'), ext)
    else:
        source, cues = from_url(args.url, args.lang, args.cookies_from_browser)

    start, end = seconds(args.start), seconds(args.end)
    cues = [c for c in cues if (start is None or c['start'] >= start) and (end is None or c['start'] < end)]
    if not cues:
        sys.exit('No subtitle text in the selected range.')
    blocks = paragraphs(cues, args.paragraph_seconds)
    words = sum(len(re.findall(r"\b\w+(?:['’-]\w+)*\b", c['text'])) for c in cues)
    source.update({'range': [clock(cues[0]['start']), clock(cues[-1]['start'])], 'words': words})

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    slug = f"{source['platform']}-{slugify(source.get('title'))}"
    data = {'source': source, 'paragraphs': [{'start': clock(p['start']), 'text': p['text']} for p in blocks], 'cues': cues}
    (out / f'{slug}.json').write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    header = [f"# {source.get('title')}", '', *(f'- {k}: {v}' for k, v in source.items() if v and k != 'title'), '']
    body = [f"[{clock(p['start'])}] {p['text']}\n" for p in blocks]
    (out / f'{slug}.md').write_text('\n'.join(header + body), encoding='utf-8')
    auto = ' (auto captions: fix punctuation and recognition errors)' if source.get('captions') == 'auto' else ''
    print(f'{words} words, {len(blocks)} paragraphs, {source["range"][0]}-{source["range"][1]}{auto}')
    print(f'Transcript: {out / (slug + ".md")}')
    print(f'Data:       {out / (slug + ".json")}')


if __name__ == '__main__':
    main()
