# SPDX-License-Identifier: GPL-3.0-only
"""Local audio playlists in M3U/M3U8 format."""
from pathlib import Path
import os

FORMATS = {'.mp3', '.wav', '.flac', '.ogg'}


def save_playlist(destination, paths):
    destination = Path(destination)
    lines = ['#EXTM3U']
    for path in paths:
        path = Path(path).absolute()
        try:
            entry = os.path.relpath(path, destination.absolute().parent)
        except ValueError:  # Different Windows drive.
            entry = str(path)
        if entry.startswith('#'):
            entry = './' + entry
        if '\n' in entry or '\r' in entry:
            raise ValueError('Playlist paths cannot contain line breaks')
        lines.append(entry)
    destination.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def load_playlist(source):
    source = Path(source).absolute()
    try:
        content = source.read_text(encoding='utf-8-sig')
    except UnicodeDecodeError:
        if source.suffix.lower() != '.m3u':
            raise
        content = source.read_text(encoding='cp1252')
    paths, skipped, seen = [], [], set()
    for line in content.splitlines():
        entry = line.strip()
        if not entry or entry.startswith('#'):
            continue
        if '://' in entry:
            skipped.append(entry)
            continue
        path = (source.parent / entry).resolve()
        if path.suffix.lower() not in FORMATS or not path.is_file():
            skipped.append(entry)
        elif path not in seen:
            seen.add(path)
            paths.append(path)
    return paths, skipped


def load_playlists(sources):
    paths, skipped, seen = [], [], set()
    for source in sources:
        entries, missing = load_playlist(source)
        skipped.extend(missing)
        for path in entries:
            if path not in seen:
                seen.add(path)
                paths.append(path)
    return paths, skipped


def matches_filter(fields, query):
    text = ' '.join(fields).casefold()
    return all(word in text for word in query.casefold().split())


def sort_key(text, column, duration=None):
    text = text.removeprefix('▶ ').strip()
    if column == 3:
        return (duration is None, duration or 0)
    if column in (0, 5, 7):
        import re
        match = re.match(r'\d+', text)
        return (match is None, int(match.group()) if match else 0)
    return (not bool(text), text.casefold())


def move_rows(count, selected, target):
    selected = sorted(set(selected))
    remaining = [i for i in range(count) if i not in selected]
    target = max(0, min(count, target)) - sum(i < target for i in selected)
    return remaining[:target] + selected + remaining[target:]


def total_duration(seconds):
    seconds = max(0, int(seconds))
    return f'{seconds//3600:02}:{seconds//60%60:02}:{seconds%60:02}'


DUPLICATE_PREFERENCES = {
    'Keep first occurrence': (),
    'Prefer FLAC': ('FLAC',),
    'Prefer WAV': ('WAV',),
    'Prefer MP3': ('MP3',),
    'Prefer lossless (FLAC / WAV)': ('FLAC', 'WAV'),
}


def duplicate_rows(entries, playing=-1, preference=()):
    """Metadata matches, optionally with a fifth field for audio format.
    Playing row wins; otherwise keep first preferred format, or first row.
    """
    groups, formats = {}, {}
    for i, entry in enumerate(entries):
        title, artist, album, duration = entry[:4]
        formats[i] = entry[4].upper() if len(entry) > 4 else ''
        if not all(str(v).strip() for v in (title, artist, album)) or duration is None or duration <= 0:
            continue
        key = tuple(str(v).strip().casefold() for v in (title, artist, album)) + (round(duration),)
        groups.setdefault(key, []).append(i)
    removed = []
    for rows in groups.values():
        keep = playing if playing in rows else next((i for i in rows if formats[i] in preference), rows[0])
        removed.extend(i for i in rows if i != keep)
    return sorted(removed)


def playlist_statistics(entries):
    """Entries are (artist, album, format, duration)."""
    from collections import Counter
    entries = list(entries)
    artists = {a.strip().casefold() for a, _, _, _ in entries if a.strip()}
    albums = {(a.strip().casefold(), b.strip().casefold()) for a, b, _, _ in entries if b.strip()}
    return dict(tracks=len(entries), artists=len(artists), albums=len(albums),
                formats=dict(Counter(f for _, _, f, _ in entries)),
                duration=sum(d or 0 for _, _, _, d in entries),
                unknown=sum(d is None for _, _, _, d in entries))


def describe_statistics(title, entries):
    s = playlist_statistics(entries)
    formats = ', '.join(f'{k}: {v}' for k, v in sorted(s['formats'].items())) or 'None'
    lines = [title, f"Tracks: {s['tracks']}", f"Artists: {s['artists']}",
             f"Albums: {s['albums']}", f"Duration: {total_duration(s['duration'])}"]
    if s['unknown']:
        lines.append(f"Unknown durations: {s['unknown']}")
    lines.append(f'Formats: {formats}')
    return '\n'.join(lines)
