"""Pet rules for Choreboard. Pure functions plus a small locked JSON store.

The pet can only ever gain XP. The server never sees chore names, only counts.
"""
import datetime
import json
import os
import re
import shutil
import threading
import time

# (name, XP where the stage starts, levels, XP per level). Egg hatches at 80 XP.
STAGES = [
    ('egg', 0, 1, 80),
    ('baby', 80, 5, 140),
    ('kid', 780, 5, 280),
    ('teen', 2180, 5, 420),
    ('adult', 4280, 5, 560),
]
MAX_XP = 7080
HATCH_XP = 80

XP_CHORE = 10
XP_DAY_BONUS = 20
XP_WEEK_BONUS = 50
XP_GIFT = 20
CARE_CAPS = {'clean': 10, 'feed': 5, 'play': 5}  # per day
CLEAN_PER_POOP = 5
MAX_POOPS = 3
POOP_EVERY = 5 * 3600
AWAY_FOR = 48 * 3600
EGG_COLORS = ['sky', 'pink', 'mint', 'lemon', 'lilac', 'peach']
# One present per fully done week: accessories and decor, interleaved.
PRESENTS = ['hat', 'plant', 'glasses', 'rug', 'scarf', 'lamp', 'crown', 'poster']
# Christmas event: a Santa hat for a fully done day in December, antlers for a fully done week in December.
SEASONAL = ['santa', 'antlers']
ACCESSORIES = ['hat', 'glasses', 'scarf', 'crown'] + SEASONAL  # the rest of PRESENTS is room decor

KEY_RE = re.compile(r'^\d{4}-\d{1,2}-\d{1,2}$')
LOCK = threading.Lock()


class PetCorrupt(Exception):
    pass


def new_state(now):
    return {
        'name': '', 'egg_color': 'sky', 'xp': 0,
        'daily': {'key': None, 'n_max': 0, 'bonus_paid': False, 'feed': False, 'play': False, 'clean_xp': 0},
        'weekly': {'key': None, 'n_max': 0, 'bonus_paid': False},
        'streak': 0, 'best_streak': 0, 'last_day_key': None,
        'unlocked': [], 'worn': '', 'last_seen': None, 'last_clean_ts': now, 'gift_pending': False,
    }


def parse_key(key):
    """'2026-11-9' -> date. Keys are unpadded, so never compare them as strings."""
    if not isinstance(key, str) or not KEY_RE.match(key):
        raise ValueError('bad date key')
    y, m, d = (int(p) for p in key.split('-'))
    return datetime.date(y, m, d)


def _int(v, lo, hi):
    if isinstance(v, bool) or not isinstance(v, int) or v < lo or v > hi:
        raise ValueError('bad number')
    return v


def stage_info(xp):
    xp = max(0, min(MAX_XP, xp))
    idx = 0
    for i, st in enumerate(STAGES):
        if xp >= st[1]:
            idx = i
    name, start, levels, per = STAGES[idx]
    into = xp - start
    level = min(levels, into // per + 1)
    level_start = start + (level - 1) * per
    maxed = xp >= MAX_XP
    frac = 1.0 if maxed else (xp - level_start) / float(per)
    to_next = 0 if maxed else level_start + per - xp
    return {'stage': name, 'stage_index': idx, 'level': level, 'levels': levels,
            'frac': round(frac, 4), 'xp_to_next': to_next, 'maxed': maxed}


def add_xp(state, n, now):
    before = state['xp']
    state['xp'] = max(0, min(MAX_XP, before + n))
    if before < HATCH_XP <= state['xp']:
        state['last_clean_ts'] = now  # poop starts counting from hatching
    return state['xp'] - before


def poop_count(state, now):
    if state['xp'] < HATCH_XP or state['last_clean_ts'] is None:
        return 0
    return max(0, min(MAX_POOPS, int((now - state['last_clean_ts']) // POOP_EVERY)))


def touch(state, now):
    """Call at the start of every change. A 48h gap leaves a welcome-back gift waiting."""
    if state['last_seen'] is not None and now - state['last_seen'] >= AWAY_FOR:
        state['gift_pending'] = True
    state['last_seen'] = now


def gift_available(state, now):
    away = state['last_seen'] is not None and now - state['last_seen'] >= AWAY_FOR
    return bool(state['gift_pending'] or away)


def _check_key(key, now, spread):
    d = parse_key(key)
    today = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).date()
    if abs((d - today).days) > spread:
        raise ValueError('date key too far from today')
    return d


def _roll_daily(state, day, now):
    d = _check_key(day, now, 1)  # local days run up to one ahead of UTC; more is a wrong clock, and would block today
    cur = state['daily']
    if cur['key'] is None or parse_key(cur['key']) < d:
        state['daily'] = {'key': day, 'n_max': 0, 'bonus_paid': False, 'feed': False, 'play': False, 'clean_xp': 0}
    elif parse_key(cur['key']) > d:
        raise ValueError('stale day')
    return d


def _bump_streak(state, d, day):
    last = state['last_day_key']
    if last is not None and (d - parse_key(last)).days == 1:
        state['streak'] += 1
    else:
        state['streak'] = 1
    state['last_day_key'] = day
    state['best_streak'] = max(state['best_streak'], state['streak'])


def apply_progress(state, day, daily_n, week, weekly_n, daily_total, weekly_total, now):
    """Award only the increase over each period's high-water mark. Returns XP gained."""
    daily_total, weekly_total = max(1, daily_total), max(1, weekly_total)
    daily_n = _int(daily_n, 0, 1000)
    weekly_n = _int(weekly_n, 0, 1000)
    d = _roll_daily(state, day, now)
    w = _check_key(week, now, 8)
    wk = state['weekly']
    if wk['key'] is None or parse_key(wk['key']) < w:
        state['weekly'] = wk = {'key': week, 'n_max': 0, 'bonus_paid': False}
    elif parse_key(wk['key']) > w:
        raise ValueError('stale week')
    touch(state, now)
    gained = 0
    rec = state['daily']
    n = min(daily_n, daily_total)
    if n > rec['n_max']:
        if rec['n_max'] == 0:
            _bump_streak(state, d, day)
        gained += add_xp(state, (n - rec['n_max']) * XP_CHORE, now)
        rec['n_max'] = n
    if n >= daily_total and not rec['bonus_paid']:
        rec['bonus_paid'] = True
        gained += add_xp(state, XP_DAY_BONUS, now)
        if d.month == 12 and 'santa' not in state['unlocked']:
            state['unlocked'].append('santa')
    n = min(weekly_n, weekly_total)
    if n > wk['n_max']:
        gained += add_xp(state, (n - wk['n_max']) * XP_CHORE, now)
        wk['n_max'] = n
    if n >= weekly_total and not wk['bonus_paid']:
        wk['bonus_paid'] = True
        gained += add_xp(state, XP_WEEK_BONUS, now)
        if d.month == 12 and 'antlers' not in state['unlocked']:
            state['unlocked'].append('antlers')
        for p in PRESENTS:
            if p not in state['unlocked']:
                state['unlocked'].append(p)
                break
    return gained


def apply_care(state, action, day, now):
    """feed/play once a day; clean removes one poop per call. Returns XP gained (may be 0)."""
    if action not in CARE_CAPS:
        raise ValueError('bad action')
    if state['xp'] < HATCH_XP:
        raise ValueError('still an egg')
    _roll_daily(state, day, now)
    touch(state, now)
    rec = state['daily']
    if action == 'clean':
        poops = poop_count(state, now)
        if poops < 1:
            raise ValueError('nothing to clean')
        # one poop per tap; poops past the cap of 3 were never kept, so start counting from there
        base = max(state['last_clean_ts'], now - MAX_POOPS * POOP_EVERY)
        state['last_clean_ts'] = base + POOP_EVERY
        gain = max(0, min(CLEAN_PER_POOP, CARE_CAPS['clean'] - rec['clean_xp']))
        rec['clean_xp'] += gain
        return add_xp(state, gain, now)
    if rec[action]:
        return 0
    rec[action] = True
    return add_xp(state, CARE_CAPS[action], now)


def apply_wear(state, item):
    """Wear one unlocked accessory, or '' to take it off."""
    if item != '' and (item not in ACCESSORIES or item not in state['unlocked']):
        raise ValueError('not unlocked')
    state['worn'] = item


def apply_claim(state, now):
    touch(state, now)
    if not state['gift_pending']:
        raise ValueError('no gift waiting')
    state['gift_pending'] = False
    return add_xp(state, XP_GIFT, now)


def apply_setup(state, name=None, egg_color=None):
    if name is None and egg_color is None:
        raise ValueError('nothing to set')
    if egg_color is not None:
        if egg_color not in EGG_COLORS or state['xp'] >= HATCH_XP:
            raise ValueError('bad colour')
        state['egg_color'] = egg_color
    if name is not None:
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 12:
            raise ValueError('bad name')
        state['name'] = name.strip()


def apply_bonus(state, xp, now):
    return add_xp(state, _int(xp, 1, 500), now)


def derived(state, now, day=None):
    out = stage_info(state['xp'])
    today = state['daily'] if day is not None and state['daily']['key'] == day else None
    out.update({
        'name': state['name'], 'egg_color': state['egg_color'], 'xp': state['xp'],
        'poops': poop_count(state, now),
        'fed': bool(today and today['feed']), 'played': bool(today and today['play']),
        'gift_available': gift_available(state, now),
        'best_streak': state['best_streak'], 'unlocked': list(state['unlocked']), 'worn': state['worn'],
    })
    return out


# ---- storage ----

def _load(path, now):
    if not os.path.exists(path):
        return new_state(now)
    try:
        with open(path, 'r') as f:
            loaded = json.load(f)
        if not isinstance(loaded, dict):
            raise ValueError('not an object')
    except (ValueError, OSError):
        # Never overwrite a file we cannot read: keep it aside and fail loudly.
        try:
            shutil.copy(path, '%s.corrupt-%d' % (path, int(now)))
        except OSError:
            pass
        raise PetCorrupt(path)
    state = new_state(now)
    for k, v in loaded.items():
        if isinstance(v, dict) and isinstance(state.get(k), dict):
            state[k].update(v)
        else:
            state[k] = v
    return state


def _save(path, state):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(state, f, indent=2)
    os.replace(tmp, path)


def read(path, day=None, now=None):
    now = time.time() if now is None else now
    with LOCK:
        return derived(_load(path, now), now, day)


def update(path, fn, day=None, now=None):
    """Run fn(state) under the lock, save, and return (fn's result, derived state)."""
    now = time.time() if now is None else now
    with LOCK:
        state = _load(path, now)
        result = fn(state)
        _save(path, state)
        return result, derived(state, now, day)
