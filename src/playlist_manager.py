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
