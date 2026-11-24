"""Plain-assert tests for pet.py. Run: python3 test_pet.py"""
import calendar
import json
import os
import tempfile

import pet

# 2026-11-21 12:00 UTC. Keys use the page's unpadded Y-M-D format.
T0 = calendar.timegm((2026, 11, 21, 12, 0, 0))
DAY = 86400


def fresh():
    return pet.new_state(T0)


def raises(fn, *a, **kw):
    try:
        fn(*a, **kw)
    except ValueError:
        return True
    return False


def progress(s, dn, wn=0, day='2026-11-21', week='2026-11-20', now=T0):
    return pet.apply_progress(s, day, dn, week, wn, 6, 6, now)


# --- stage table ---
assert pet.stage_info(0)['stage'] == 'egg'
assert pet.stage_info(79)['stage'] == 'egg'
assert pet.stage_info(80)['stage'] == 'baby' and pet.stage_info(80)['level'] == 1
assert pet.stage_info(220)['level'] == 2
assert pet.stage_info(780)['stage'] == 'kid'
assert pet.stage_info(2180)['stage'] == 'teen'
assert pet.stage_info(4280)['stage'] == 'adult'
top = pet.stage_info(pet.MAX_XP)
assert top['maxed'] and top['frac'] == 1.0 and top['xp_to_next'] == 0 and top['level'] == 5
assert pet.stage_info(10 ** 6)['maxed']
assert sum(s[2] * s[3] for s in pet.STAGES[1:]) + pet.HATCH_XP == pet.MAX_XP

# --- progress: high-water mark, no re-award ---
s = fresh()
assert progress(s, 3) == 30
assert progress(s, 1) == 0            # untick: nothing lost, nothing gained
assert s['xp'] == 30
assert progress(s, 3) == 0            # retick: no second award
assert progress(s, 6) == 30 + pet.XP_DAY_BONUS
assert progress(s, 6) == 0            # day bonus paid once
assert s['xp'] == 80
assert progress(s, 99) == 0           # clamped to N, nothing extra
assert pet.stage_info(s['xp'])['stage'] == 'baby'

# weekly: 10 per chore, +50 once, and one present
s = fresh()
assert progress(s, 0, 6) == 60 + pet.XP_WEEK_BONUS
assert progress(s, 0, 6) == 0
assert s['unlocked'] == ['hat']

# new day starts a fresh record
s = fresh()
progress(s, 6)
assert progress(s, 2, day='2026-11-22', now=T0 + DAY) == 20

# --- keys: real dates, never strings ---
assert pet.parse_key('2026-11-9') < pet.parse_key('2026-11-10')   # '9' > '1' as strings
assert raises(pet.parse_key, '2026-13-1')
assert raises(pet.parse_key, 'yesterday')
assert raises(pet.parse_key, 5)
s = fresh()
progress(s, 1, day='2026-11-22', now=T0 + DAY)
assert raises(progress, s, 5, day='2026-11-21', now=T0 + DAY)      # older than stored
assert raises(progress, fresh(), 1, day='2026-11-30')              # far future
assert raises(progress, fresh(), 1, day='2026-11-1')               # far past
s = fresh()
progress(s, 1, day='2026-11-9', now=calendar.timegm((2026, 11, 9, 12, 0, 0)), week='2026-11-6')
assert s['daily']['key'] == '2026-11-9'
progress(s, 1, day='2026-11-10', now=calendar.timegm((2026, 11, 10, 12, 0, 0)), week='2026-11-6')
assert s['streak'] == 2               # 9 -> 10 is consecutive even though '9' > '10' as text

# bad numbers
assert raises(progress, fresh(), True)
assert raises(progress, fresh(), -1)
assert raises(progress, fresh(), '3')

# --- streak: best only ever rises ---
s = fresh()
progress(s, 1)
progress(s, 1, day='2026-11-22', now=T0 + DAY)
progress(s, 1, day='2026-11-23', now=T0 + 2 * DAY)
assert s['best_streak'] == 3
progress(s, 1, day='2026-11-26', now=T0 + 5 * DAY, week='2026-11-20')
assert s['streak'] == 1 and s['best_streak'] == 3

# --- care ---
s = fresh()
assert raises(pet.apply_care, s, 'feed', '2026-11-21', T0)          # still an egg
pet.add_xp(s, 80, T0)
assert pet.poop_count(s, T0) == 0                                    # poop starts at hatching
assert pet.poop_count(s, T0 + 5 * 3600) == 1
assert pet.poop_count(s, T0 + 40 * 3600) == 3                        # capped
assert raises(pet.apply_care, s, 'clean', '2026-11-21', T0)          # nothing to clean
t = T0 + 11 * 3600                                                    # 2 poops waiting
assert pet.poop_count(s, t) == 2
assert pet.apply_care(s, 'clean', '2026-11-21', t) == 5               # one poop per tap
assert pet.poop_count(s, t) == 1
assert pet.apply_care(s, 'clean', '2026-11-21', t) == 5
assert pet.poop_count(s, t) == 0
t2 = t + 20 * 3600                                                    # 3 poops (capped)
day2 = '2026-11-22'
assert pet.poop_count(s, t2) == 3
assert pet.apply_care(s, 'clean', day2, t2) == 5                      # new day, cap reset
assert pet.poop_count(s, t2) == 2                                     # the capped pile really shrinks
assert pet.apply_care(s, 'clean', day2, t2) == 5
assert pet.apply_care(s, 'clean', day2, t2) == 0                      # daily clean cap (10) used, poop still goes
assert pet.poop_count(s, t2) == 0
assert pet.apply_care(s, 'feed', day2, t2) == 5
assert pet.apply_care(s, 'feed', day2, t2) == 0                       # once a day
assert pet.apply_care(s, 'play', day2, t2) == 5
assert pet.apply_care(s, 'play', day2, t2) == 0
assert raises(pet.apply_care, s, 'dance', day2, t2)

# --- wearing accessories ---
s = fresh()
assert raises(pet.apply_wear, s, 'hat')                               # not unlocked yet
progress(s, 0, 6)                                                     # full week unlocks 'hat'
pet.apply_wear(s, 'hat')
assert s['worn'] == 'hat'
assert raises(pet.apply_wear, s, 'plant')                             # decor is not wearable
pet.apply_wear(s, '')
assert s['worn'] == ''

# --- welcome-back gift ---
s = fresh()
progress(s, 1)
assert not pet.gift_available(s, T0 + DAY)
assert pet.gift_available(s, T0 + 3 * DAY)
assert raises(pet.apply_claim, fresh(), T0)                          # nothing waiting
gap = T0 + 3 * DAY
xp = s['xp']
assert pet.apply_claim(s, gap) == pet.XP_GIFT
assert raises(pet.apply_claim, s, gap)                               # once per return
assert not pet.gift_available(s, gap)
# gift survives the progress call that arrives before the claim
s = fresh()
progress(s, 1)
progress(s, 2, day='2026-11-24', now=T0 + 3 * DAY, week='2026-11-20')
assert pet.gift_available(s, T0 + 3 * DAY)
assert pet.apply_claim(s, T0 + 3 * DAY) == pet.XP_GIFT

# --- XP only ever goes up and clamps ---
s = fresh()
pet.add_xp(s, 10 ** 6, T0)
assert s['xp'] == pet.MAX_XP
assert pet.add_xp(s, 10, T0) == 0

# --- setup and bonus ---
s = fresh()
pet.apply_setup(s, egg_color='pink')
assert s['egg_color'] == 'pink'
assert raises(pet.apply_setup, s, egg_color='blue')
assert raises(pet.apply_setup, s, name='')
assert raises(pet.apply_setup, s, name='x' * 13)
assert raises(pet.apply_setup, s)
pet.apply_setup(s, name='  Mochi ')
assert s['name'] == 'Mochi'
pet.add_xp(s, 80, T0)
assert raises(pet.apply_setup, s, egg_color='mint')                  # colour only while an egg
assert pet.apply_bonus(s, 25, T0) == 25
assert raises(pet.apply_bonus, s, 0, T0)
assert raises(pet.apply_bonus, s, 501, T0)
assert raises(pet.apply_bonus, s, True, T0)

# --- derived state ---
s = fresh()
pet.add_xp(s, 100, T0)
s['daily'].update({'key': '2026-11-21', 'feed': True})
d = pet.derived(s, T0, '2026-11-21')
assert d['fed'] and not d['played']
assert not pet.derived(s, T0, '2026-11-22')['fed']                   # a new day resets the care flags
assert pet.derived(s, T0)['stage'] == 'baby'

# --- storage: atomic, locked, corrupt file never overwritten ---
with tempfile.TemporaryDirectory() as tmp:
    path = os.path.join(tmp, 'pet.json')
    assert pet.read(path, now=T0)['stage'] == 'egg'
    assert not os.path.exists(path)                                  # a read never creates the file
    gained, out = pet.update(path, lambda st: progress(st, 4), day='2026-11-21', now=T0)
    assert gained == 40 and out['xp'] == 40
    assert pet.read(path, now=T0)['xp'] == 40
    assert not os.path.exists(path + '.tmp')
    with open(path, 'w') as f:
        f.write('{not json')
    try:
        pet.update(path, lambda st: progress(st, 4), now=T0)
        assert False, 'should have refused'
    except pet.PetCorrupt:
        pass
    with open(path) as f:
        assert f.read() == '{not json'                               # left untouched
    assert any(n.startswith('pet.json.corrupt-') for n in os.listdir(tmp))
    # a hand-edited file with missing fields still loads
    with open(path, 'w') as f:
        json.dump({'xp': 500, 'daily': {'key': '2026-11-21'}}, f)
    assert pet.read(path, now=T0)['stage'] == 'baby'

# --- Christmas event: December only ---
TD = calendar.timegm((2026, 12, 3, 12, 0, 0))
s = fresh()
progress(s, 6, 0, day='2026-11-21', week='2026-11-20')                # full day in November
assert 'santa' not in s['unlocked']
s = fresh()
pet.apply_progress(s, '2026-12-3', 5, '2026-11-27', 0, 6, 6, TD)
assert 'santa' not in s['unlocked']                                    # 5 of 6 is not a full day
pet.apply_progress(s, '2026-12-3', 6, '2026-11-27', 0, 6, 6, TD)
assert s['unlocked'] == ['santa']
pet.apply_progress(s, '2026-12-3', 6, '2026-11-27', 6, 6, 6, TD)       # full week: antlers and the next weekly present
assert s['unlocked'] == ['santa', 'antlers', 'hat']
pet.apply_wear(s, 'antlers')
assert s['worn'] == 'antlers'
s2 = fresh()
pet.apply_progress(s2, '2026-11-28', 6, '2026-11-27', 6, 6, 6, T0 + 7 * DAY)  # full week in November: no antlers
assert s2['unlocked'] == ['hat']
assert raises(pet.apply_wear, fresh(), 'santa')                        # locked until earned

print('ok')
