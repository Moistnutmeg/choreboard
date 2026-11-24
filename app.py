from flask import Flask, jsonify, request, send_from_directory, render_template
import json, os, time
import pet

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
    with open(CONFIG_PATH, 'w') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

@app.route('/')
def index():
    response = app.make_response(render_template('chart.html', ts=int(time.time())))
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '-1'
    return response

@app.route('/admin')
def admin():
    return render_template('admin.html')

@app.route('/api/config', methods=['GET'])
def get_config():
    return jsonify(read_config())

@app.route('/api/config', methods=['POST'])
def set_config():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'no data'}), 400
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

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8090, debug=False)
