"""Route checks for app.py: config saves are validated and written whole, and a parent post can never pose as the child.
Run with: python3 test_app.py"""
import json, os, tempfile

tmp = tempfile.mkdtemp()
os.environ['CHOREBOARD_CONFIG'] = os.path.join(tmp, 'config.json')
os.environ['CHORE_INBOX_TOKEN'] = 'test-token'
import app as board  # noqa: E402  (env must be set first)

c = board.app.test_client()
good = c.get('/api/config').get_json()

# a save that would break the board is refused and the old config stays
for bad in [None, [], {'daily': {}}, {'daily': {'chores': []}, 'weekly': {'chores': [{}]}}, {**good, 'weekly': {'chores': 'x'}}]:
    r = c.post('/api/config', data=json.dumps(bad), content_type='application/json')
    assert r.status_code == 400, bad
assert c.get('/api/config').get_json() == good

# a good save lands, with no temp file left behind
good['child_name'] = 'Tester'
assert c.post('/api/config', json=good).status_code == 200
assert c.get('/api/config').get_json()['child_name'] == 'Tester'
assert not os.path.exists(board.CONFIG_PATH + '.tmp')

# parent posts: ' child ', 'Child' and a blank sender never become the child
for sender, shown in [(' child ', 'Home'), ('Child', 'Home'), ('   ', 'Home'), ('Mum', 'Mum')]:
    m = c.post('/api/chat/parent', json={'from': sender, 'text': 'hi'}).get_json()
    assert m['from'] == shown, (sender, m)
assert c.get('/api/chat/latest').get_json()['id'] == 0  # nothing from the child, so Home Assistant pushes nothing

# the inbox still needs its token
assert c.post('/api/chat/inbox', json={'from': 'Dad', 'text': 'x'}).status_code == 403
assert c.post('/api/chat/inbox', json={'from': 'Dad', 'text': 'x'}, headers={'X-Chore-Token': 'test-token'}).status_code == 200
assert c.post('/api/chat/inbox', json={'text': 'x'}, headers={'X-Chore-Token': 'caf\u00e9'}).status_code == 403
assert c.get('/api/chat?after=\u00b2').status_code == 200  # a superscript digit is not a number

# another website can make a browser post a form here; only JSON may clear the chat
assert c.post('/api/chat/clear', data={'a': '1'}).status_code == 415 and c.get('/api/chat').get_json()['messages']
assert c.post('/api/chat/clear', json={}).status_code == 200 and not c.get('/api/chat').get_json()['messages']
print('test_app.py: all passed')
