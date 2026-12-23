"""Plain-assert tests for chat.py. Run: python3 test_chat.py"""
import os
import tempfile

import chat

P = os.path.join(tempfile.mkdtemp(), 'chat.json')


def raises(exc, fn, *a):
    try:
        fn(*a)
    except exc:
        return True
    return False


m1 = chat.add(P, chat.CHILD, '  hi   mum  ', 100)
assert m1['id'] == 1 and m1['text'] == 'hi mum'
assert raises(chat.TooSoon, chat.add, P, chat.CHILD, 'again', 105)         # child inside the cooldown
assert chat.add(P, 'Mum', 'hello', 105)['id'] == 2                          # parents are never rate-limited
assert chat.add(P, chat.CHILD, 'ok', 111)['id'] == 3                        # cooldown over
assert raises(ValueError, chat.add, P, chat.CHILD, '   ', 200)              # empty is refused
assert len(chat.add(P, 'Dad', 'x' * 500, 300)['text']) == chat.MAX_TEXT     # long text is cut
assert [m['id'] for m in chat.read(P, after=2)] == [3, 4]
assert chat.latest_from_child(P)['id'] == 3
for i in range(60):
    chat.add(P, 'Home', 'n%d' % i, 400 + i)
msgs = chat.read(P)
assert len(msgs) == chat.MAX_KEEP and msgs[-1]['id'] == 64                  # ids keep rising after trimming
open(P, 'w').write('not json')
assert chat.read(P) == [] and chat.add(P, 'Mum', 'back', 900)['id'] == 1    # a corrupt file does not crash the board
assert open(P + '.bad').read() == 'not json'                                # and is kept aside, not overwritten
assert chat.latest_from_child(os.path.join(tempfile.mkdtemp(), 'none.json'))['id'] == 0
assert chat.last_id(P) == 1 and chat.last_id(os.path.join(tempfile.mkdtemp(), 'none.json')) == 0
assert chat.reset_count(P) == 0
chat.clear(P)
assert chat.read(P) == [] and chat.last_id(P) == 0 and chat.latest_from_child(P)['id'] == 0
assert chat.reset_count(P) == 1                                               # pages see the clear
assert chat.add(P, chat.CHILD, 'fresh', 1000)['id'] == 2                      # ids keep counting after a clear
chat.clear(P)
assert chat.add(P, 'Mum', 'again', 1100)['id'] == 3 and chat.reset_count(P) == 2
import json
json.dump([{'id': 7, 'ts': 1, 'from': 'Mum', 'text': 'old'}], open(P, 'w'))  # the old bare-list file
assert [m['id'] for m in chat.read(P)] == [7] and chat.add(P, 'Dad', 'new', 1200)['id'] == 8
assert isinstance(json.load(open(P)), dict)                                   # converted on save
print('ok')
