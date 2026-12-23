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


def _load_all(path):
    """The whole file: {'next': next id, 'reset': times cleared, 'messages': [...]}.
    The old format was a bare list of messages; it is read as is and converted on the next save."""
    try:
        with open(path) as f:
            data = json.load(f)
    except FileNotFoundError:
        data = []
    except (OSError, ValueError):
        data = []  # unreadable: start fresh, never crash the board, but keep the old file for a person to look at
        try:
            os.replace(path, path + '.bad')
        except OSError:
            pass
    if isinstance(data, list):
        data = {'messages': data}
    if not isinstance(data, dict) or not isinstance(data.get('messages'), list):
        data = {'messages': []}
    msgs = data['messages']
    top = msgs[-1]['id'] if msgs else 0
    return {'next': max(int(data.get('next') or 1), top + 1), 'reset': int(data.get('reset') or 0), 'messages': msgs}


def _load(path):
    return _load_all(path)['messages']


def _save(path, data):
    tmp = path + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, path)


def add(path, sender, text, now):
    """Store one message and return it. The child is rate-limited; ids only go up, even across a clear."""
    text = _clean(text, MAX_TEXT)
    sender = _clean(sender, 20) if sender != CHILD else CHILD
    with _lock:
        data = _load_all(path)
        msgs = data['messages']
        if sender == CHILD:
            last = [m for m in msgs if m['from'] == CHILD]
            if last and now - last[-1]['ts'] < COOLDOWN:
                raise TooSoon()
        msg = {'id': data['next'], 'ts': int(now), 'from': sender, 'text': text}
        data['next'] += 1
        data['messages'] = (msgs + [msg])[-MAX_KEEP:]
        _save(path, data)
        return msg


def clear(path):
    """Delete every message. Ids keep counting up, so a poll can never mistake new messages for old ones;
    'reset' goes up by one so pages know to drop what they are showing."""
    with _lock:
        data = _load_all(path)
        _save(path, {'next': data['next'], 'reset': data['reset'] + 1, 'messages': []})


def reset_count(path):
    with _lock:
        return _load_all(path)['reset']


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
