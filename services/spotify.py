import os
from flask import session
from spotipy.oauth2 import SpotifyOAuth
from spotipy.cache_handler import FlaskSessionCacheHandler

SPOTIFY_SCOPE = "streaming user-read-email user-read-private"


def getSpotifyOAuth():
    return SpotifyOAuth(
        client_id=os.getenv("SPOTIFY_CLIENT_ID"),
        client_secret=os.getenv("SPOTIFY_CLIENT_SECRET"),
        redirect_uri=os.getenv("SPOTIFY_REDIRECT_URI", "http://localhost:5000/callback"),
        scope=SPOTIFY_SCOPE,
        cache_handler=FlaskSessionCacheHandler(session),
        show_dialog=False,
    )
