# Choreboard

A self-hosted chore reward chart for one kid, built to collect as little as possible.

Flask + Docker, served from a home server, displayed on a wall-mounted tablet. No account,
no cloud, no third party.

## What it looks like

Shown on an iPad mini in landscape. Each chore is a sticker that presses in and gets a heart stamp when
it is done. A small pixel pet in a handheld frame mirrors the day's progress: asleep at zero chores,
awake after the first, bouncing from halfway, dancing when everything is done. A rainbow behind it gains
a stripe as the jobs get done, and small pixel effects mark each one. The pet is an original
drawing, not a licensed character.

The pet also grows. It starts as an egg in a colour the child picks, hatches after the first full day,
and evolves through baby, kid, teen and grown-up over roughly ten weeks, with a level bar between
evolutions. A Pet tab shows its room, where the child can give it a snack, play, and clean up after it
for small capped XP, dress it in accessories unlocked by finishing a whole week, and browse a book of
its forms. XP only ever goes up: it cannot get sick or die, and time away earns a welcome-back gift
instead of a penalty.

| Nothing done yet | Halfway | All done |
| --- | --- | --- |
| ![Chart with the pet asleep](docs/screenshots/chart-asleep.png) | ![Chart halfway](docs/screenshots/chart-halfway.png) | ![All done screen](docs/screenshots/chart-done.png) |

The moon button turns the screen into a dark sleep screen: the pet tucked up in bed under a dim
digital clock, with a Wake button to come back.

![Sleep screen](docs/screenshots/chart-sleep.png)

A new pet starts by asking which colour egg the child likes. Finishing the first full day hatches
it, with a short cracking animation:

| Pick an egg | It hatched! |
| --- | --- |
| ![Egg picker](docs/screenshots/pet-egg-picker.png) | ![Hatch ceremony](docs/screenshots/pet-hatched.png) |

The Pet tab is the pet's room. Snack, Play and cleaning up the poop each earn a little capped XP,
Forms opens the book of evolutions, and Dress opens the wardrobe. Locked items show a question mark
until a whole week is finished.

| Pet tab | Dress sheet |
| --- | --- |
| ![Pet tab](docs/screenshots/pet-tab.png) | ![Dress sheet](docs/screenshots/pet-dress.png) |

The parent-facing admin page sets the name, rewards and chores:

![Admin page](docs/screenshots/admin.png)

The screenshots use the default config and the public handle LittleNugget. The pet in them is a scratch one called Pip, seeded for the shots.

## The design constraint

The server stores the chore **list** and the pet's progress. It never stores which chores are
done. Which chores are ticked lives entirely in the browser's local storage on the device. The page
reports only a count ("4 of 6 today") and the server keeps that day's highest count so XP can only
go up. The pet file holds XP, stage, name, colour, unlocked items, a best-streak number and a few
timestamps.

That is a deliberate trade. Ticks do not sync across devices, and clearing browser data resets the
day, but the pet survives because it lives on the server.

The family chat is the exception. The server keeps the last 50 messages in `/data/chat.json`, so a
compromise of the server reveals those as well as the list of chores and a rough activity level. It still
reveals nothing about which specific chores a child did. The board itself sends messages nowhere. If you
connect it to something like Home Assistant to get messages on a phone, they also pass through that
app's push service.

The full reasoning, including what went wrong along the way, is in [WRITEUP.md](WRITEUP.md).

## Running it

```bash
git clone https://github.com/Moistnutmeg/choreboard.git
cd choreboard
./rebuild.sh
```

Then open `http://<host>:8090`.

`rebuild.sh` builds the image and runs the container with `/data` bind-mounted so config
survives rebuilds. Override the data location with `CHOREBOARD_DATA`:

```bash
CHOREBOARD_DATA=/srv/choreboard ./rebuild.sh
```

## Configuring

The parent-facing admin page is at `/admin`. It sets the child's display name, the daily and
weekly chore lists, and the reward text for each. Config is written to `/data/config.json`
and seeded with defaults on first run. The pet is stored in `/data/pet.json`. The admin page can also give the pet bonus XP.

There is no authentication on `/admin`. It is designed for a single trusted household on a
LAN, not for the public internet. Do not expose this to the internet as-is. The write-up is
explicit about what would have to change first.

## Layout

| Path | Purpose |
| --- | --- |
| `app.py` | Flask app, config read/write, JSON API, pet routes |
| `pet.py` | Pet rules: XP, stages, care caps, streak, atomic JSON store (pure functions) |
| `chat.py` | Family chat: message store, rate limit, ids that survive a clear (pure functions) |
| `test_pet.py`, `test_chat.py`, `test_app.py` | Plain-assert tests, run each with `python3`. `test_app.py` needs Flask |
| `templates/chart.html` | The kid-facing chart, completion state in localStorage |
| `templates/admin.html` | Parent-facing config editor and chat tab |
| `templates/chat.html` | The chat as its own page, `/chat` |
| `static/` | Favicon, the bundled JetBrains Mono fonts, `pet-art.js` (all pixel art), `board-fx.js` (the pixel effects) and `kit/` (the admin page's built theme files) |
| `kit/` | Source of the admin page's theme menu and logo. `build.sh` needs my separate theme kit; the built files are committed, so the board runs without it |
| `docs/screenshots/` | Screenshots used in this README |
| `Dockerfile` | python:3.11-slim, Flask, port 8090, `/data` volume, copies `app.py`, `pet.py`, `chat.py`, `templates/` and `static/` |
| `rebuild.sh` | Build, then restart the container. Reads an optional `chat.env` for the inbox token |

## Licence

No licence specified for the code. Ask before reuse.

The bundled JetBrains Mono fonts in `static/fonts/` are under the SIL Open Font License 1.1 (see
`static/fonts/OFL.txt`).
