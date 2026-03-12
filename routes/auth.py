import os
from flask import Blueprint, redirect, request, session
from requests_oauthlib import OAuth1Session
from services.spotify import getSpotifyOAuth

authRoutes = Blueprint("auth", __name__)


@authRoutes.route("/login")
def login():
    return redirect(getSpotifyOAuth().get_authorize_url())


@authRoutes.route("/callback")
def callback():
    sp = getSpotifyOAuth()
    sp.get_access_token(request.args.get("code"))
    return redirect("/twitter/login")


@authRoutes.route("/twitter/login")
def twitterLogin():
    oauth = OAuth1Session(
        os.getenv("TWITTER_API_KEY"),
        client_secret=os.getenv("TWITTER_API_SECRET"),
        callback_uri=os.getenv("TWITTER_CALLBACK_URI", "http://127.0.0.1:5000/twitter/callback"),
    )
    tok = oauth.fetch_request_token("https://api.twitter.com/oauth/request_token")
    session["twitterRequestToken"] = tok["oauth_token"]
    session["twitterRequestTokenSecret"] = tok["oauth_token_secret"]
    return redirect(oauth.authorization_url("https://api.twitter.com/oauth/authorize"))


@authRoutes.route("/twitter/callback")
def twitterCallback():
    oauth = OAuth1Session(
        os.getenv("TWITTER_API_KEY"),
        client_secret=os.getenv("TWITTER_API_SECRET"),
        resource_owner_key=session.get("twitterRequestToken"),
        resource_owner_secret=session.get("twitterRequestTokenSecret"),
        verifier=request.args.get("oauth_verifier"),
    )
    tok = oauth.fetch_access_token("https://api.twitter.com/oauth/access_token")
    session["twitterAccessToken"] = tok["oauth_token"]
    session["twitterAccessTokenSecret"] = tok["oauth_token_secret"]
    return redirect("/dashboard")


@authRoutes.route("/logout")
def logout():
    session.clear()
    return redirect("/")
