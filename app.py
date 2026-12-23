from flask import Flask, jsonify, request, render_template
import hmac, json, os, time
import chat, pet

app = Flask(__name__)

CONFIG_PATH = os.environ.get('CHOREBOARD_CONFIG', '/data/config.json')
PET_PATH = os.path.join(os.path.dirname(CONFIG_PATH), 'pet.json')

DEFAULT_CONFIG = {
    "child_name": "LittleNugget",
    "countdowns": [{"label": "Christmas", "date": "12-25", "emoji": "🎄"}],
    "daily": {
        "reward": "🍦 Ice Cream!",
        "chores": [
            {"emoji": "🛏️", "name": "Make bed"},
            {"emoji": "🦷", "name": "Brush teeth"},
            {"emoji": "🧺", "name": "Tidy toys"},
            {"emoji": "🍽️", "name": "Clear dishes"},
            {"emoji": "🐾", "name": "Feed pet"},
            {"emoji": "👗", "name": "Get dressed"}
        ]
    },
    "weekly": {
        "reward": "🎬 Movie Night!",
        "chores": [
            {"emoji": "🧹", "name": "Vacuum room"},
            {"emoji": "🪟", "name": "Wipe surfaces"},
            {"emoji": "🗑️", "name": "Empty bins"},
            {"emoji": "🧴", "name": "Tidy bathroom"},
            {"emoji": "👟", "name": "Sort shoes"},
            {"emoji": "📚", "name": "Tidy bookshelf"}
        ]
    }
}

def read_config():
    if not os.path.exists(CONFIG_PATH):
        write_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG
    with open(CONFIG_PATH, 'r') as f:
        return json.load(f)

def write_config(data):
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    tmp = CONFIG_PATH + '.tmp'  # write then rename, so a crash mid-save cannot leave a half-written config
    with open(tmp, 'w') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, CONFIG_PATH)

def config_ok(data):
    """The board and the pet routes need daily and weekly chore lists; refuse a save that would break them."""
    if not isinstance(data, dict):
        return False
    for k in ('daily', 'weekly'):
        part = data.get(k)
        if not isinstance(part, dict) or not isinstance(part.get('chores'), list) or not part['chores']:
            return False
        if not all(isinstance(c, dict) for c in part['chores']):
            return False
    return True

@app.route('/')
def index():
    response = app.make_response(render_template('chart.html', ts=int(time.time())))
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '-1'
    return response

@app.route('/chat')
def chat_page():  # the child's laptop: the same chat as the iPad, as its own page
    response = app.make_response(render_template('chat.html'))
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
    return response

@app.route('/chat.webmanifest')
def chat_manifest():  # lets a browser install /chat as an app
    return jsonify({
        'name': 'Messages', 'short_name': 'Messages', 'start_url': '/chat', 'scope': '/', 'display': 'standalone',
        'background_color': '#dff1fb', 'theme_color': '#dff1fb',
        'icons': [{'src': '/static/icon-%d.png' % n, 'sizes': '%dx%d' % (n, n), 'type': 'image/png', 'purpose': 'any'} for n in (192, 512)]
                 + [{'src': '/static/choreboard_icon.png', 'sizes': '256x256', 'type': 'image/png', 'purpose': 'any'}],
    })

@app.route('/admin')
def admin():
    return render_template('admin.html')

@app.route('/api/config', methods=['GET'])
def get_config():
    return jsonify(read_config())

@app.route('/api/config', methods=['POST'])
def set_config():
    data = request.get_json(silent=True)
    if not config_ok(data):
        return jsonify({'error': 'config needs daily and weekly chore lists'}), 400
    write_config(data)
    return jsonify({'ok': True})

# ---- pet: the server is the referee; the page only reports counts ----

def pet_call(fn, day=None):
    """Run a pet change. Bad input is a 400; an unreadable pet.json is a 500 and is left untouched."""
    try:
        gained, state = pet.update(PET_PATH, fn, day=day)
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except pet.PetCorrupt:
        return jsonify({'error': 'pet file unreadable'}), 500
    state['gained'] = gained
    return jsonify(state)

def body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}

@app.route('/api/pet', methods=['GET'])
def get_pet():
    try:
        return jsonify(pet.read(PET_PATH, day=request.args.get('day')))
    except pet.PetCorrupt:
        return jsonify({'error': 'pet file unreadable'}), 500

@app.route('/api/pet/progress', methods=['POST'])
def pet_progress():
    d = body()
    cfg = read_config()
    nd, nw = len(cfg['daily']['chores']), len(cfg['weekly']['chores'])
    return pet_call(lambda s: pet.apply_progress(s, d.get('day'), d.get('daily_n'), d.get('week'), d.get('weekly_n'), nd, nw, time.time()), day=d.get('day'))

@app.route('/api/pet/care', methods=['POST'])
def pet_care():
    d = body()
    return pet_call(lambda s: pet.apply_care(s, d.get('action'), d.get('day'), time.time()), day=d.get('day'))

@app.route('/api/pet/claim', methods=['POST'])
def pet_claim():
    return pet_call(lambda s: pet.apply_claim(s, time.time()))

@app.route('/api/pet/setup', methods=['POST'])
def pet_setup():
    d = body()
    return pet_call(lambda s: pet.apply_setup(s, d.get('name'), d.get('egg_color')) or 0)

@app.route('/api/pet/wear', methods=['POST'])
def pet_wear():
    d = body()
    return pet_call(lambda s: pet.apply_wear(s, d.get('item')) or 0)

@app.route('/api/pet/bonus', methods=['POST'])
def pet_bonus():
    d = body()
    return pet_call(lambda s: pet.apply_bonus(s, d.get('xp'), time.time()))

# ---- chat: the child sends from the iPad; a parent's reply or a Home Assistant push comes in through the inbox ----

CHAT_PATH = os.path.join(os.path.dirname(CONFIG_PATH), 'chat.json')
INBOX_TOKEN = os.environ.get('CHORE_INBOX_TOKEN', '')

@app.route('/api/chat', methods=['GET'])
def chat_list():
    after = request.args.get('after', '0')
    return jsonify({'messages': chat.read(CHAT_PATH, int(after) if after.isdecimal() else 0), 'last': chat.last_id(CHAT_PATH),
                    'reset': chat.reset_count(CHAT_PATH)})  # 'reset' changes on every clear: pages drop what they show

@app.route('/api/chat/send', methods=['POST'])
def chat_send():
    try:
        return jsonify(chat.add(CHAT_PATH, chat.CHILD, body().get('text'), time.time()))
    except ValueError:
        return jsonify({'error': 'empty message'}), 400
    except chat.TooSoon:
        return jsonify({'error': 'too soon'}), 429

@app.route('/api/chat/latest', methods=['GET'])
def chat_latest():  # Home Assistant polls this to notice a new message from the child
    return jsonify(chat.latest_from_child(CHAT_PATH))

def post_from_parent():
    d = body()
    sender = ' '.join(str(d.get('from') or '').split()) or 'Home'  # same tidy-up chat.add does, so ' child ' is caught too
    if sender.lower() == chat.CHILD:
        sender = 'Home'  # a push can never pose as the child
    try:
        return jsonify(chat.add(CHAT_PATH, sender, d.get('text'), time.time()))
    except ValueError:
        return jsonify({'error': 'empty message'}), 400

@app.route('/api/chat/inbox', methods=['POST'])
def chat_inbox():
    sent = request.headers.get('X-Chore-Token', '')
    if not INBOX_TOKEN or not hmac.compare_digest(sent.encode(), INBOX_TOKEN.encode()):
        return jsonify({'error': 'forbidden'}), 403
    return post_from_parent()

@app.route('/api/chat/clear', methods=['POST'])
def chat_clear():  # admin page only (no button on the child's page); like /admin it has no password
    if not request.is_json:  # a form on some other website can post here from a home browser, but it cannot send JSON
        return jsonify({'error': 'json only'}), 415
    chat.clear(CHAT_PATH)
    return jsonify({'ok': True})

@app.route('/api/chat/parent', methods=['POST'])
def chat_parent():  # the admin page's Chat tab; like the rest of /admin it has no password (home network and tailnet)
    return post_from_parent()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8090, debug=False)
