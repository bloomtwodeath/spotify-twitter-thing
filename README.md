# Spotify Skip Notifier

Detects when you skip a song within the first N seconds and tweets at the artist. You're a nobody and they won't see it, but it'd be funny if they did anyway.

## What it does

- Runs a Spotify Web Playback SDK device in your browser
- Watches for track changes that happen suspiciously early
- Looks up the artist's Twitter handle via Wikidata
- Composes and posts a tweet on your behalf, in whatever tone you choose
- Logs everything so you can admire your work across sessions
- Lets other users see your skips if you opt in, which is either community or chaos

## Setup

Copy `.env.example` to `.env` and fill in your credentials. You need a Spotify app (with the Web Playback SDK enabled) and an X/Twitter app (with read+write permissions).

Generate a secret key:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Put the output as `FLASK_SECRET_KEY` in your `.env`.

Install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

Run locally:

```bash
flask run
```

Open `http://localhost:5000`, connect Spotify, connect X, click Arm, select **Skip Notifier** as your Spotify device, and start skipping things.

## Deploying

The app runs on any platform that supports Python. A `Procfile` is included for Railway, Render, Heroku, etc.

Set these environment variables on your host:

| Variable | Description |
|---|---|
| `FLASK_SECRET_KEY` | Long random string. Required. Will not start without it. |
| `SPOTIFY_CLIENT_ID` | From Spotify developer dashboard |
| `SPOTIFY_CLIENT_SECRET` | From Spotify developer dashboard |
| `SPOTIFY_REDIRECT_URI` | Must match exactly what's registered. e.g. `https://yourdomain.com/callback` |
| `TWITTER_API_KEY` | From Twitter developer portal |
| `TWITTER_API_SECRET` | From Twitter developer portal |
| `TWITTER_CALLBACK_URI` | Must match exactly. e.g. `https://yourdomain.com/twitter/callback` |
| `DB_PATH` | Absolute path for the SQLite file. Defaults to next to `app.py`. |
| `FLASK_DEBUG` | Set to `true` locally only. Never in production. |

## Features

- Configurable skip window (5 / 10 / 15 / 30 seconds)
- Four tweet tones: formal, apologetic, passive-aggressive, haiku
- Preview and edit the tweet before it sends, with a 5-second auto-send countdown
- Per-artist cooldown so you can't spam the same person hourly
- Mute list for artists you feel bad about skipping
- Streak counter with escalating formality at higher streaks ("Your Excellency")
- Skip history persisted to SQLite across sessions
- Opt-in public feed showing skips from all users
- Stats: total skips, most-skipped artist

## Notes

- Spotify Premium required. The free tier does not grant you the right to formally notify anyone.
- Wikidata handle lookups are cached in memory per process restart. Sometimes the handle is wrong. Sometimes there is no handle. The tweet still goes out, just without the @mention.
- Also sometimes you @ the wrong artist. I skipped a Dream song and accidentally insulted a group of women.
