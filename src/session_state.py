# SPDX-License-Identifier: GPL-3.0-only
import json
import math
from pathlib import Path


def decode_session(raw):
    try:
        data = json.loads(raw)
        if not isinstance(data, dict): return [], None, 0
        entries = data.get('paths', [])
        if not isinstance(entries, list): entries = []
        paths = list(dict.fromkeys(Path(p) for p in entries if isinstance(p, str) and p))
        selected = data.get('selected')
        selected = Path(selected) if isinstance(selected, str) and selected else None
        offset = float(data.get('offset', 0))
        return paths, selected, max(0, offset) if math.isfinite(offset) else 0
    except (ValueError, TypeError, OverflowError):
        return [], None, 0


def encode_session(paths, selected, offset):
    return json.dumps({'paths': [str(p) for p in paths], 'selected': str(selected) if selected else None, 'offset': offset}, ensure_ascii=False)
