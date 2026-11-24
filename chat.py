"""Family chat for the board: the child sends from the iPad, a parent's reply or a Home Assistant push arrives
through the inbox. Messages live in one small JSON file (last 50). Plain functions so test_chat.py can run them."""
import json
import os
import threading

MAX_TEXT = 200      # characters per message
MAX_KEEP = 50       # messages kept on disk
COOLDOWN = 10       # seconds between two messages from the child
CHILD = 'child'     # the sender name for the iPad; anything else is a parent or Home Assistant

_lock = threading.Lock()


class TooSoon(Exception):
    pass


def _clean(text, limit):
    text = ' '.join(str(text or '').split())  # one line, no runs of spaces
    if not text:
        raise ValueError('empty message')
    return text[:limit]


def _load(path):
    try:
        with open(path) as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []  # missing or unreadable: start a fresh list, never crash the board


def _save(path, msgs):
    tmp = path + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(msgs, f, ensure_ascii=False)
    os.replace(tmp, path)


def add(path, sender, text, now):
    """Store one message and return it. The child is rate-limited; ids only go up."""
    text = _clean(text, MAX_TEXT)
    sender = _clean(sender, 20) if sender != CHILD else CHILD
    with _lock:
        msgs = _load(path)
        if sender == CHILD:
            last = [m for m in msgs if m['from'] == CHILD]
            if last and now - last[-1]['ts'] < COOLDOWN:
                raise TooSoon()
        msg = {'id': (msgs[-1]['id'] + 1) if msgs else 1, 'ts': int(now), 'from': sender, 'text': text}
        _save(path, (msgs + [msg])[-MAX_KEEP:])
        return msg


def clear(path):
    """Delete every message. Ids start again from 1; pages and Home Assistant cope with that (see last_id)."""
    with _lock:
        _save(path, [])


def read(path, after=0):
    with _lock:
        return [m for m in _load(path) if m['id'] > after]


def last_id(path):
    """Newest id on disk (0 when empty), so a page can notice the file was reset under it."""
    with _lock:
        msgs = _load(path)
    return msgs[-1]['id'] if msgs else 0


def latest_from_child(path):
    """What Home Assistant polls: the newest message the child sent (id 0 when there is none)."""
    with _lock:
        mine = [m for m in _load(path) if m['from'] == CHILD]
    return mine[-1] if mine else {'id': 0, 'ts': 0, 'from': CHILD, 'text': ''}
