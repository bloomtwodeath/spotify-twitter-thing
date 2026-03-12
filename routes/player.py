import time
import uuid
import logging
from flask import Blueprint, redirect, request, jsonify, render_template, session, Response
from requests.exceptions import RequestException
from services.spotify import getSpotifyOAuth
from services.wikidata import getTwitterHandle
from services.twitter import composeTweet, postTweet, deleteTweet
from extensions import limiter
import db

log = logging.getLogger(__name__)

playerRoutes = Blueprint("player", __name__)

_VALID_TONES = {"formal", "apologetic", "passive", "haiku"}
_VALID_THRESHOLDS = {5000, 10000, 15000, 30000}
_DEFAULTS = {"threshold": 10000, "tone": "formal", "public": False, "muted": []}


def _sid():
    if "sid" not in session:
        session["sid"] = str(uuid.uuid4())
    return session["sid"]


def _update_streak():
    now = time.time()
    streak = (session.get("streak", 0) + 1) if now - session.get("last_skip_time", 0) < 300 else 1
    session["streak"] = streak
    session["last_skip_time"] = now
    return streak


def _require_twitter():
    if not session.get("twitterAccessToken") or not session.get("twitterAccessTokenSecret"):
        return jsonify({"error": "twitter not authenticated"}), 401


@playerRoutes.route("/")
def home():
    return render_template("home.html")


@playerRoutes.route("/dashboard")
def dashboard():
    sp = getSpotifyOAuth()
    if not sp.get_cached_token():
        return redirect("/login")
    if not session.get("twitterAccessToken"):
        return redirect("/twitter/login")
    return render_template("dashboard.html")


@playerRoutes.route("/token")
def token():
    sp = getSpotifyOAuth()
    info = sp.get_cached_token()
    if not info:
        return jsonify({"error": "not authenticated"}), 401
    if sp.is_token_expired(info):
        info = sp.refresh_access_token(info["refresh_token"])
    return jsonify({"token": info["access_token"]})


@playerRoutes.route("/compose", methods=["POST"])
@limiter.limit("60 per hour")
def compose():
    err = _require_twitter()
    if err: return err

    data = request.get_json()
    artist = (data.get("artist_name") or "").strip()
    song = (data.get("song_name") or "").strip()
    if not artist or not song:
        return jsonify({"error": "missing fields"}), 400

    handle = getTwitterHandle(artist)
    return jsonify({
        "tweet": composeTweet(handle, artist, song, session.get("tone", "formal"), session.get("streak", 0) + 1),
        "handle_found": handle is not None,
    })


@playerRoutes.route("/skip", methods=["POST"])
@limiter.limit("30 per hour")
def skip():
    err = _require_twitter()
    if err: return err

    data = request.get_json()
    artist = (data.get("artist_name") or "").strip()
    song = (data.get("song_name") or "").strip()
    if not artist or not song:
        return jsonify({"error": "missing fields"}), 400

    if artist.lower() in {m.lower() for m in session.get("muted", [])}:
        return jsonify({"status": "muted"})

    sid = _sid()
    if db.skip_on_cooldown(sid, artist, song):
        return jsonify({"status": "cooled_down"})

    streak = _update_streak()
    tone = session.get("tone", "formal")

    handle = getTwitterHandle(artist)
    override = (data.get("tweet") or "").strip()
    tweet = override[:280] if override else composeTweet(handle, artist, song, tone, streak)

    try:
        tweetId = postTweet(tweet, session["twitterAccessToken"], session["twitterAccessTokenSecret"])
    except RequestException as e:
        log.error("tweet failed %s/%s: %s", artist, song, e)
        return jsonify({"error": "failed to send tweet"}), 500

    skipId = db.insert_skip(sid, artist, song, tweet, tweetId, handle, tone, streak, session.get("public", False))
    return jsonify({"status": "tweeted", "tweet": tweet, "handle_found": handle is not None, "streak": streak, "tone": tone, "id": skipId})


@playerRoutes.route("/delete/<int:skip_id>", methods=["DELETE"])
def delete_skip(skip_id):
    err = _require_twitter()
    if err: return err

    skip = db.get_skip(skip_id, _sid())
    if not skip:
        return jsonify({"error": "not found"}), 404

    if skip.get("tweet_id"):
        try:
            deleteTweet(skip["tweet_id"], session["twitterAccessToken"], session["twitterAccessTokenSecret"])
        except RequestException as e:
            log.error("delete tweet failed %s: %s", skip_id, e)

    db.delete_skip(skip_id, _sid())
    return jsonify({"ok": True})


@playerRoutes.route("/export")
def export():
    resp = jsonify(db.get_history(_sid()))
    resp.headers["Content-Disposition"] = "attachment;filename=skips.json"
    return resp


@playerRoutes.route("/settings", methods=["GET"])
def get_settings():
    return jsonify({k: session.get(k, v) for k, v in _DEFAULTS.items()})


@playerRoutes.route("/settings", methods=["POST"])
def update_settings():
    data = request.get_json()
    if "threshold" in data and int(data["threshold"]) in _VALID_THRESHOLDS:
        session["threshold"] = int(data["threshold"])
    if "tone" in data and data["tone"] in _VALID_TONES:
        session["tone"] = data["tone"]
    if "public" in data:
        session["public"] = bool(data["public"])
    return jsonify({"ok": True})


@playerRoutes.route("/mute", methods=["POST"])
def mute():
    artist = (request.get_json().get("artist") or "").strip()
    if not artist:
        return jsonify({"error": "missing artist"}), 400
    muted = session.get("muted", [])
    if artist not in muted:
        muted.append(artist)
        session["muted"] = muted
    return jsonify({"muted": muted})


@playerRoutes.route("/unmute", methods=["POST"])
def unmute():
    artist = (request.get_json().get("artist") or "").strip()
    session["muted"] = [m for m in session.get("muted", []) if m.lower() != artist.lower()]
    return jsonify({"muted": session["muted"]})


@playerRoutes.route("/history")
def history():
    return jsonify(db.get_history(_sid()))


@playerRoutes.route("/stats")
def stats():
    return jsonify(db.get_stats(_sid()))


@playerRoutes.route("/feed")
def feed():
    return jsonify(db.get_public_feed())
